import math
from datetime import datetime, timedelta
import motor.motor_asyncio
from pymongo import ReturnDocument
import pytz
import config

client = motor.motor_asyncio.AsyncIOMotorClient(config.MONGO_URI)
db = client[config.DATABASE_NAME]
users_col = db["users"]
settings_col = db["settings"]
pending_deletes_col = db["pending_deletes"]

tz = pytz.timezone(config.TIMEZONE)


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return pytz.UTC.localize(dt)
    return dt.astimezone(pytz.UTC)


def get_today_str() -> str:
    return datetime.now(tz).strftime("%Y-%m-%d")


def get_default_settings() -> dict:
    return {
        "_id": "bot_settings",
        "free_daily_limit": config.FREE_DAILY_LIMIT,  # -1 = Unlimited, 0 = Disabled, >0 = Daily limit
        "free_max_file_size_mb": config.MAX_FILE_SIZE_MB,  # 0 = Unlimited (Telegram max)
        "free_cooldown_seconds": config.FREE_COOLDOWN_SECONDS,  # 0 = No cooldown
        "prem_daily_limit": config.PREMIUM_DAILY_LIMIT,  # <= 0 = Unlimited, >0 = Daily limit
        "prem_max_file_size_mb": config.MAX_FILE_SIZE_MB,  # 0 = Unlimited (Telegram max)
        "split_enabled": config.SPLIT_ENABLED,
        "split_free_daily_limit": config.SPLIT_FREE_DAILY_LIMIT,  # -1 = Unlimited, 0 = Disabled, >0 = Daily cap
        "split_prem_daily_limit": config.SPLIT_PREMIUM_DAILY_LIMIT,  # <= 0 = Unlimited, >0 = Daily cap
        "split_free_max_total_mb": config.SPLIT_FREE_MAX_TOTAL_MB,  # 0 = Unlimited
        "split_prem_max_total_mb": config.SPLIT_PREMIUM_MAX_TOTAL_MB,  # 0 = Unlimited
        "split_max_parts": config.SPLIT_MAX_PARTS,  # 0 = Unlimited
        "split_queue_timeout_seconds": config.SPLIT_QUEUE_TIMEOUT_SECONDS,  # 0 = Never expire
        "max_concurrent_tasks": config.MAX_CONCURRENT_TASKS,  # 0 = Unlimited
        "auto_split_enabled": config.AUTO_SPLIT_ENABLED,
        "auto_split_chunk_mb": config.AUTO_SPLIT_CHUNK_MB,  # 10..2000 MB
        "force_sub_enabled": config.FORCE_SUB_ENABLED,
        "force_sub_channel": config.FORCE_SUB_CHANNEL,
        "force_sub_invite_link": config.FORCE_SUB_INVITE_LINK,
        "auto_delete_enabled": config.AUTO_DELETE_ENABLED,
        "auto_delete_time": config.AUTO_DELETE_TIME,  # seconds (extracted result files)
        "user_auto_delete_enabled": config.USER_AUTO_DELETE_ENABLED,
        "user_auto_delete_time": config.USER_AUTO_DELETE_TIME,  # seconds (user input files)
        "premium_default_days": config.PREMIUM_DEFAULT_DAYS,
        "shortener_enabled": config.SHORTENER_ENABLED,
        "shortener_url": config.SHORTENER_URL,
        "shortener_api": config.SHORTENER_API,
        "verify_duration_seconds": config.VERIFY_DURATION_SECONDS,
        "verify_tutorial_url": config.VERIFY_TUTORIAL_URL,
        "anti_bypass_enabled": config.ANTI_BYPASS_ENABLED,
        "min_verify_seconds": config.MIN_VERIFY_SECONDS,
        "max_bypass_strikes": config.MAX_BYPASS_STRIKES,
    }


async def get_settings() -> dict:
    defaults = get_default_settings()
    doc = await settings_col.find_one({"_id": "bot_settings"})
    if not doc:
        await settings_col.update_one(
            {"_id": "bot_settings"},
            {"$setOnInsert": defaults},
            upsert=True,
        )
        return await settings_col.find_one({"_id": "bot_settings"}) or defaults

    # Backfill any newly introduced setting keys
    missing = {k: v for k, v in defaults.items() if k not in doc}
    if missing:
        await settings_col.update_one({"_id": "bot_settings"}, {"$set": missing})
        doc.update(missing)
    return doc


async def update_settings(**kwargs) -> dict:
    await get_settings()
    await settings_col.update_one(
        {"_id": "bot_settings"},
        {"$set": kwargs},
        upsert=True,
    )
    return await get_settings()


async def get_user(user_id: int) -> dict:
    user = await users_col.find_one({"_id": user_id})
    today = get_today_str()
    if not user:
        new_user = {
            "_id": user_id,
            "registered_at": datetime.now(pytz.UTC),
            "is_premium": False,
            "premium_expiry": None,
            "daily_count": 0,
            "split_daily_count": 0,
            "last_reset": today,
            "last_zip_at": None,
            "total_zips_processed": 0,
            "total_splits_processed": 0,
            "verify_token": None,
            "verify_short_url": None,
            "verify_short_site": None,
            "verify_token_created_at": None,
            "verify_expiry": None,
            "bypass_strikes": 0,
            "is_banned": False,
            "banned_at": None,
            "ban_reason": None,
            "terms_accepted": False,
            "terms_accepted_at": None,
        }
        await users_col.update_one(
            {"_id": user_id},
            {"$setOnInsert": new_user},
            upsert=True,
        )
        return await users_col.find_one({"_id": user_id}) or new_user

    if user.get("last_reset") != today:
        res = await users_col.update_one(
            {"_id": user_id, "last_reset": {"$ne": today}},
            {"$set": {"daily_count": 0, "split_daily_count": 0, "last_reset": today}},
        )
        if res.modified_count:
            user["daily_count"] = 0
            user["split_daily_count"] = 0
            user["last_reset"] = today
        else:
            user = await users_col.find_one({"_id": user_id}) or user

    missing_user_fields = {}
    if "split_daily_count" not in user:
        missing_user_fields["split_daily_count"] = 0
    if "total_splits_processed" not in user:
        missing_user_fields["total_splits_processed"] = 0
    if missing_user_fields:
        await users_col.update_one(
            {"_id": user_id, "$or": [{"split_daily_count": {"$exists": False}}, {"total_splits_processed": {"$exists": False}}]},
            {"$set": missing_user_fields},
        )
        user.update(missing_user_fields)

    if user.get("is_premium") and user.get("premium_expiry"):
        now_utc = datetime.now(pytz.UTC)
        if now_utc > _as_utc(user["premium_expiry"]):
            res = await users_col.update_one(
                {
                    "_id": user_id,
                    "is_premium": True,
                    "premium_expiry": {"$lte": now_utc},
                },
                {"$set": {"is_premium": False, "premium_expiry": None}},
            )
            if res.modified_count:
                user["is_premium"] = False
                user["premium_expiry"] = None
            else:
                user = await users_col.find_one({"_id": user_id}) or user

    return user


async def check_user_access(user_id: int, is_split: bool = False) -> tuple[bool, str | None, dict]:
    """Atomically check if user can process a ZIP or split archive right now and consume quota if allowed."""
    settings = await get_settings()
    if is_split and not settings.get("split_enabled", True):
        return False, "split_disabled", {}

    inc_fields = {"daily_count": 1, "total_zips_processed": 1}
    if is_split:
        inc_fields["split_daily_count"] = 1
        inc_fields["total_splits_processed"] = 1

    for _ in range(2):
        user = await get_user(user_id)
        today = get_today_str()
        now_utc = datetime.now(pytz.UTC)

        if user.get("is_premium"):
            prem_limit = settings.get("prem_daily_limit", config.PREMIUM_DAILY_LIMIT)
            split_prem_limit = settings.get("split_prem_daily_limit", config.SPLIT_PREMIUM_DAILY_LIMIT)
            prem_and: list[dict] = [
                {"_id": user_id},
                {"is_premium": True},
                {
                    "$or": [
                        {"premium_expiry": None},
                        {"premium_expiry": {"$gt": now_utc}},
                    ]
                },
            ]
            if prem_limit > 0 or (is_split and split_prem_limit > 0):
                prem_and.append({"last_reset": today})
            if prem_limit > 0:
                prem_and.append({"daily_count": {"$lt": prem_limit}})
            if is_split and split_prem_limit > 0:
                prem_and.append({
                    "$or": [
                        {"split_daily_count": None},
                        {"split_daily_count": {"$lt": split_prem_limit}},
                    ]
                })

            before = await users_col.find_one_and_update(
                {"$and": prem_and},
                {
                    "$inc": inc_fields,
                    "$set": {"last_zip_at": now_utc},
                },
                return_document=ReturnDocument.BEFORE,
            )
            if before:
                updated = dict(before)
                for k, delta in inc_fields.items():
                    updated[k] = (updated.get(k) or 0) + delta
                updated["last_zip_at"] = now_utc
                return True, None, {
                    "user": updated,
                    "settings": settings,
                    "is_split": is_split,
                    "prev_last_zip_at": before.get("last_zip_at"),
                    "consumed_last_zip_at": now_utc,
                    "consumed_day": before.get("last_reset", today),
                }

            fresh = await get_user(user_id)
            if fresh.get("is_premium") and fresh.get("last_reset") == today:
                if prem_limit > 0 and fresh.get("daily_count", 0) >= prem_limit:
                    return False, "premium_limit", {"limit": prem_limit}
                if is_split and split_prem_limit > 0 and fresh.get("split_daily_count", 0) >= split_prem_limit:
                    return False, "split_premium_limit", {"limit": split_prem_limit}
            continue

        # Free user checks
        free_limit = settings.get("free_daily_limit", config.FREE_DAILY_LIMIT)
        if free_limit == 0:
            return False, "free_disabled", {"limit": 0}

        split_free_limit = settings.get("split_free_daily_limit", config.SPLIT_FREE_DAILY_LIMIT)
        if is_split and split_free_limit == 0:
            return False, "split_free_disabled", {"limit": 0}

        cooldown = max(0, settings.get("free_cooldown_seconds", 0))
        free_and: list[dict] = [
            {"_id": user_id},
            {"last_reset": today},
            {"is_premium": {"$ne": True}},
        ]
        if free_limit > 0:
            free_and.append({"daily_count": {"$lt": free_limit}})
        if is_split and split_free_limit > 0:
            free_and.append({
                "$or": [
                    {"split_daily_count": None},
                    {"split_daily_count": {"$lt": split_free_limit}},
                ]
            })
        if cooldown > 0:
            cutoff = now_utc - timedelta(seconds=cooldown)
            free_and.append({
                "$or": [
                    {"last_zip_at": None},
                    {"last_zip_at": {"$lte": cutoff}},
                ]
            })

        before = await users_col.find_one_and_update(
            {"$and": free_and},
            {
                "$inc": inc_fields,
                "$set": {"last_zip_at": now_utc},
            },
            return_document=ReturnDocument.BEFORE,
        )
        if before:
            updated = dict(before)
            for k, delta in inc_fields.items():
                updated[k] = (updated.get(k) or 0) + delta
            updated["last_zip_at"] = now_utc
            return True, None, {
                "user": updated,
                "settings": settings,
                "is_split": is_split,
                "prev_last_zip_at": before.get("last_zip_at"),
                "consumed_last_zip_at": now_utc,
                "consumed_day": before.get("last_reset", today),
            }

        fresh = await get_user(user_id)
        if fresh.get("is_premium") or fresh.get("last_reset") != today:
            continue
        if free_limit > 0 and fresh.get("daily_count", 0) >= free_limit:
            return False, "free_limit", {"limit": free_limit, "used": fresh.get("daily_count", 0)}
        if is_split and split_free_limit > 0 and fresh.get("split_daily_count", 0) >= split_free_limit:
            return False, "split_free_limit", {"limit": split_free_limit, "used": fresh.get("split_daily_count", 0)}
        last_zip_at = fresh.get("last_zip_at")
        if cooldown > 0 and last_zip_at:
            elapsed = (datetime.now(pytz.UTC) - _as_utc(last_zip_at)).total_seconds()
            if elapsed < cooldown:
                remaining = math.ceil(cooldown - elapsed)
                return False, "cooldown", {"remaining": remaining, "cooldown": cooldown}

    return False, "free_limit", {"limit": settings.get("free_daily_limit", config.FREE_DAILY_LIMIT), "used": 0}


async def refund_user_access(
    user_id: int,
    is_split: bool = False,
    prev_last_zip_at: datetime | None = None,
    consumed_last_zip_at: datetime | None = None,
    consumed_day: str | None = None,
):
    """Refund quota and cooldown for a job that failed before uploading any results."""
    await users_col.update_one(
        {"_id": user_id, "total_zips_processed": {"$gt": 0}},
        {"$inc": {"total_zips_processed": -1}},
    )
    if is_split:
        await users_col.update_one(
            {"_id": user_id, "total_splits_processed": {"$gt": 0}},
            {"$inc": {"total_splits_processed": -1}},
        )

    if consumed_day is not None:
        await users_col.update_one(
            {"_id": user_id, "last_reset": consumed_day, "daily_count": {"$gt": 0}},
            {"$inc": {"daily_count": -1}},
        )
        if is_split:
            await users_col.update_one(
                {"_id": user_id, "last_reset": consumed_day, "split_daily_count": {"$gt": 0}},
                {"$inc": {"split_daily_count": -1}},
            )

    if consumed_last_zip_at is not None:
        await users_col.update_one(
            {"_id": user_id, "last_zip_at": consumed_last_zip_at},
            {"$set": {"last_zip_at": prev_last_zip_at}},
        )


async def check_and_update_quota(user_id: int) -> bool:
    allowed, _, _ = await check_user_access(user_id)
    return allowed


async def make_premium(user_id: int, days: int):
    await get_user(user_id)
    expiry = datetime.now(pytz.UTC) + timedelta(days=days)
    await users_col.update_one(
        {"_id": user_id},
        {"$set": {"is_premium": True, "premium_expiry": expiry}},
        upsert=True,
    )


async def remove_premium(user_id: int):
    await users_col.update_one(
        {"_id": user_id},
        {"$set": {"is_premium": False, "premium_expiry": None}},
    )


async def reset_all_free_quotas() -> int:
    result = await users_col.update_many(
        {"is_premium": {"$ne": True}},
        {"$set": {"daily_count": 0, "split_daily_count": 0, "last_zip_at": None}},
    )
    return result.modified_count


async def get_stats() -> dict:
    now_utc = datetime.now(pytz.UTC)
    total_users = await users_col.count_documents({})
    banned_users = await users_col.count_documents({"is_banned": True})
    premium_users = await users_col.count_documents({
        "is_premium": True,
        "$or": [
            {"premium_expiry": None},
            {"premium_expiry": {"$gt": now_utc}},
        ],
    })
    agg = await users_col.aggregate([
        {
            "$group": {
                "_id": None,
                "total_zips": {"$sum": "$total_zips_processed"},
                "total_splits": {"$sum": "$total_splits_processed"},
            }
        }
    ]).to_list(length=1)
    total_zips = agg[0].get("total_zips", 0) if agg else 0
    total_splits = agg[0].get("total_splits", 0) if agg else 0
    return {
        "total_users": total_users,
        "premium_users": premium_users,
        "free_users": max(0, total_users - premium_users),
        "banned_users": banned_users,
        "total_zips": total_zips,
        "total_splits": total_splits,
    }


async def add_pending_delete(
    chat_id: int,
    message_ids: list[int],
    status_message_id: int | None,
    delete_at: datetime,
    delay_seconds: int,
):
    doc = {
        "chat_id": chat_id,
        "message_ids": message_ids,
        "status_message_id": status_message_id,
        "delete_at": delete_at,
        "delay_seconds": delay_seconds,
        "created_at": datetime.now(pytz.UTC),
    }
    res = await pending_deletes_col.insert_one(doc)
    return res.inserted_id


async def get_pending_deletes() -> list[dict]:
    return await pending_deletes_col.find({}).to_list(length=None)


async def remove_pending_delete(doc_id):
    await pending_deletes_col.delete_one({"_id": doc_id})


async def is_user_banned(user_id: int) -> tuple[bool, str | None]:
    if user_id in config.ADMIN_IDS:
        return False, None
    user = await get_user(user_id)
    if user.get("is_banned"):
        return True, user.get("ban_reason")
    return False, None


async def ban_user(user_id: int, reason: str = "Banned by administrator"):
    await get_user(user_id)
    await users_col.update_one(
        {"_id": user_id},
        {
            "$set": {
                "is_banned": True,
                "banned_at": datetime.now(pytz.UTC),
                "ban_reason": reason,
                "verify_token": None,
                "verify_short_url": None,
                "verify_short_site": None,
                "verify_token_created_at": None,
                "verify_expiry": None,
            }
        },
    )


async def unban_user(user_id: int):
    await get_user(user_id)
    await users_col.update_one(
        {"_id": user_id},
        {
            "$set": {
                "is_banned": False,
                "banned_at": None,
                "ban_reason": None,
                "bypass_strikes": 0,
            }
        },
    )


async def has_accepted_terms(user_id: int) -> bool:
    if user_id in config.ADMIN_IDS:
        return True
    user = await get_user(user_id)
    return bool(user.get("terms_accepted", False))


async def accept_terms(user_id: int):
    await get_user(user_id)
    await users_col.update_one(
        {"_id": user_id},
        {
            "$set": {
                "terms_accepted": True,
                "terms_accepted_at": datetime.now(pytz.UTC),
            }
        },
    )


async def is_user_verified(user_id: int) -> tuple[bool, datetime | None]:
    user = await get_user(user_id)
    expiry = user.get("verify_expiry")
    if not expiry:
        return False, None
    expiry_utc = _as_utc(expiry)
    if datetime.now(pytz.UTC) < expiry_utc:
        return True, expiry_utc
    return False, None


async def get_active_pending_shortlink(
    user_id: int,
    shortener_site: str | None = None,
    max_age_seconds: int = 1800,
) -> str | None:
    user = await get_user(user_id)
    if user.get("verify_token") and user.get("verify_short_url") and user.get("verify_token_created_at"):
        if shortener_site and user.get("verify_short_site") != shortener_site:
            return None
        elapsed = (datetime.now(pytz.UTC) - _as_utc(user["verify_token_created_at"])).total_seconds()
        if elapsed < max_age_seconds:
            return user["verify_short_url"]
    return None


async def create_verify_token(
    user_id: int,
    token: str,
    short_url: str | None = None,
    shortener_site: str | None = None,
):
    await get_user(user_id)
    await users_col.update_one(
        {"_id": user_id},
        {
            "$set": {
                "verify_token": token,
                "verify_short_url": short_url,
                "verify_short_site": shortener_site,
                "verify_token_created_at": datetime.now(pytz.UTC),
            }
        },
    )


async def verify_user_token(
    user_id: int,
    token: str,
    duration_seconds: int,
    anti_bypass_enabled: bool = True,
    min_verify_seconds: int = 25,
    max_bypass_strikes: int = 5,
) -> tuple[bool, str, datetime | None]:
    if not token:
        return False, "invalid", None

    await get_user(user_id)
    # Atomically claim the token so it cannot be consumed twice concurrently
    user = await users_col.find_one_and_update(
        {"_id": user_id, "verify_token": token},
        {
            "$set": {
                "verify_token": None,
                "verify_short_url": None,
                "verify_short_site": None,
                "verify_token_created_at": None,
            }
        },
        return_document=ReturnDocument.BEFORE,
    )
    if not user:
        return False, "invalid", None

    now_utc = datetime.now(pytz.UTC)
    created_at = user.get("verify_token_created_at")
    elapsed = (now_utc - _as_utc(created_at)).total_seconds() if created_at else None

    if elapsed is not None and elapsed > 3600:
        return False, "expired", None

    # Anti-bypass check: reject if resolved unrealistically fast
    if (
        anti_bypass_enabled
        and min_verify_seconds > 0
        and user_id not in config.ADMIN_IDS
        and elapsed is not None
        and elapsed < min_verify_seconds
    ):
        updated = await users_col.find_one_and_update(
            {"_id": user_id},
            {"$inc": {"bypass_strikes": 1}},
            return_document=ReturnDocument.AFTER,
        )
        new_strikes = int((updated or {}).get("bypass_strikes") or 1)
        if new_strikes >= max(1, max_bypass_strikes):
            await users_col.update_one(
                {"_id": user_id},
                {
                    "$set": {
                        "verify_expiry": None,
                        "is_banned": True,
                        "banned_at": now_utc,
                        "ban_reason": "Repeated shortener bypass attempts",
                    }
                },
            )
            return False, "bypass_banned", None

        return False, "bypass_warn", None

    expiry = now_utc + timedelta(seconds=duration_seconds)
    await users_col.update_one(
        {"_id": user_id},
        {"$set": {"verify_expiry": expiry}},
    )
    return True, "ok", expiry


async def clear_pending_verify_tokens() -> int:
    """Clear unverified pending shortlinks without revoking active verified access."""
    result = await users_col.update_many(
        {"verify_token": {"$ne": None}},
        {
            "$set": {
                "verify_token": None,
                "verify_short_url": None,
                "verify_short_site": None,
                "verify_token_created_at": None,
            }
        },
    )
    return result.modified_count


async def reset_all_verify_tokens() -> int:
    result = await users_col.update_many(
        {},
        {
            "$set": {
                "verify_token": None,
                "verify_short_url": None,
                "verify_short_site": None,
                "verify_token_created_at": None,
                "verify_expiry": None,
            }
        },
    )
    return result.modified_count
