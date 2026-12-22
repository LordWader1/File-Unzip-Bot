import json
import logging
import secrets
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse
import aiohttp
from pyrogram import Client
from pyrogram.types import Message
import config
import database
from keyboards.menus import verify_keyboard
from utils.helpers import format_duration

logger = logging.getLogger(__name__)


def build_shortener_api_url(shortener_site: str, api_key: str, target_url: str) -> str:
    raw = shortener_site.strip()
    if not raw.lower().startswith(("http://", "https://")):
        raw = f"https://{raw}"

    parsed = urlparse(raw)
    path = parsed.path.rstrip("/")
    if not path:
        path = "/api"

    query_params = dict(parse_qsl(parsed.query))
    query_params["api"] = api_key.strip()
    query_params["url"] = target_url

    new_parsed = parsed._replace(path=path, query=urlencode(query_params), fragment="")
    return urlunparse(new_parsed)


def _extract_short_url(data) -> str | None:
    if isinstance(data, dict):
        for key in ("shortenedUrl", "shortened_url", "shorturl", "short_url", "link", "url"):
            val = data.get(key)
            if isinstance(val, str):
                candidate = val.strip()
                if _is_valid_http_url(candidate):
                    return candidate
        nested = data.get("data")
        if isinstance(nested, dict):
            return _extract_short_url(nested)
    return None


def _is_valid_http_url(url: str | None) -> bool:
    if not url or any(ch.isspace() for ch in url):
        return False
    try:
        parsed = urlparse(url)
    except ValueError:
        return False
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


async def get_shortlink(shortener_site: str, api_key: str, target_url: str) -> tuple[bool, str]:
    timeout = aiohttp.ClientTimeout(total=15)
    try:
        api_url = build_shortener_api_url(shortener_site, api_key, target_url)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(api_url) as resp:
                raw_text = (await resp.text()).strip()
                try:
                    data = json.loads(raw_text)
                except Exception:
                    data = None

                if data is not None:
                    if isinstance(data, dict):
                        api_status = str(data.get("status", "")).strip().lower()
                        is_api_error = api_status in ("error", "fail", "failed", "false") or data.get("success") is False
                        if resp.status < 400 and not is_api_error:
                            short_url = _extract_short_url(data)
                            if short_url:
                                return True, short_url
                        err_msg = data.get("message") or data.get("error") or str(data)
                        return False, f"Shortener API error: {err_msg}"
                    return False, f"Shortener API error: {str(data)[:200]}"

                if resp.status < 400 and raw_text:
                    first_line = raw_text.splitlines()[0].strip()
                    if _is_valid_http_url(first_line):
                        return True, first_line

                return False, f"Shortener HTTP {resp.status}: {raw_text[:200]}"
    except Exception as e:
        logger.error("Shortener request failed: %s", e)
        return False, f"Request failed: {e}"


async def needs_verification(user_id: int) -> tuple[bool, dict]:
    """Return (True, settings) if user must complete shortener verification first."""
    if user_id in config.ADMIN_IDS:
        return False, {}

    settings = await database.get_settings()
    if not settings.get("shortener_enabled"):
        return False, {}

    if not settings.get("shortener_url") or not settings.get("shortener_api"):
        logger.warning("Shortener is enabled, but shortener_url or shortener_api is missing.")
        return False, {}

    user = await database.get_user(user_id)
    if user.get("is_premium"):
        return False, {}

    verified, _ = await database.is_user_verified(user_id)
    if verified:
        return False, {}

    return True, settings


async def create_verification_link(
    client: Client,
    user_id: int,
    settings: dict,
    force_new: bool = False,
) -> tuple[bool, str]:
    if not force_new:
        cached = await database.get_active_pending_shortlink(user_id, shortener_site=settings.get("shortener_url"))
        if cached:
            return True, cached

    me = getattr(client, "me", None) or await client.get_me()
    bot_username = me.username
    if not bot_username:
        return False, "Bot username could not be resolved."

    token = secrets.token_urlsafe(12)
    deep_link = f"https://t.me/{bot_username}?start=verify_{token}"
    ok, result = await get_shortlink(settings["shortener_url"], settings["shortener_api"], deep_link)
    if ok:
        await database.create_verify_token(
            user_id,
            token,
            short_url=result,
            shortener_site=settings.get("shortener_url"),
        )
    return ok, result


async def send_verification_prompt(
    client: Client,
    message: Message,
    settings: dict,
    user_id: int | None = None,
    force_new: bool = False,
):
    if user_id is not None:
        target_user_id = user_id
    elif message.from_user:
        target_user_id = message.from_user.id
    else:
        return
    duration = format_duration(settings.get("verify_duration_seconds", 43200))
    ok, result = await create_verification_link(client, target_user_id, settings, force_new=force_new)
    if not ok or not _is_valid_http_url(result):
        logger.error("Failed to create verification link for user %s: %s", target_user_id, result)
        owner_label = config.OWNER_USERNAME or "the bot owner"
        return await message.reply(
            "⚠️ Could not generate a verification link right now. Please try again shortly or contact "
            f"{owner_label}."
        )

    tutorial_url = settings.get("verify_tutorial_url")
    if not _is_valid_http_url(tutorial_url):
        tutorial_url = None

    text = (
        "🔐 **Access Token Verification Required**\n\n"
        f"Your access token is missing or expired. Verify once using the shortlink below to unlock the bot for **{duration}**!\n\n"
        "1️⃣ Tap **🔗 Verify Now** below\n"
        "2️⃣ Complete the shortener step\n"
        "3️⃣ You'll be redirected back to the bot with full access\n\n"
        f"💎 Or contact {config.OWNER_USERNAME or 'the bot owner'} for Premium to skip verification ads."
    )
    try:
        await message.reply(
            text,
            reply_markup=verify_keyboard(result, tutorial_url),
        )
    except Exception as e:
        if tutorial_url:
            logger.warning("Retrying verification prompt without tutorial button: %s", e)
            await message.reply(text, reply_markup=verify_keyboard(result, None))
        else:
            raise


async def send_bypass_warning_with_new_link(client: Client, message: Message, settings: dict, user_id: int):
    duration = format_duration(settings.get("verify_duration_seconds", 43200))
    ok, result = await create_verification_link(client, user_id, settings, force_new=True)
    if not ok or not _is_valid_http_url(result):
        logger.error("Failed to regenerate verification link after bypass warn for %s: %s", user_id, result)
        return await message.reply(
            "⚠️ **Bypass Detected!**\n\n"
            "Please do not use bypass bots or tools. Try again shortly or contact "
            f"{config.OWNER_USERNAME or 'the bot owner'}."
        )

    tutorial_url = settings.get("verify_tutorial_url")
    if not _is_valid_http_url(tutorial_url):
        tutorial_url = None

    text = (
        "⚠️ **Bypass Detected — Verification Rejected!**\n\n"
        "Please open the shortlink normally and complete the verification steps without using any bypass bots or tools.\n\n"
        f"A **new verification link** has been generated below for **{duration}** access:"
    )
    try:
        await message.reply(
            text,
            reply_markup=verify_keyboard(result, tutorial_url),
        )
    except Exception as e:
        if tutorial_url:
            logger.warning("Retrying bypass warning without tutorial button: %s", e)
            await message.reply(text, reply_markup=verify_keyboard(result, None))
        else:
            raise


async def notify_admins_of_ban(client: Client, banned_user_id: int, username: str | None = None):
    user_label = f"`{banned_user_id}` (@{username})" if username else f"`{banned_user_id}`"
    alert_text = (
        "🚨 **Auto-Ban Alert (Bypass Protection)**\n\n"
        f"**User:** {user_label}\n"
        "**Reason:** Repeated shortener bypass attempts\n\n"
        f"Use `/unban {banned_user_id}` if you want to restore access."
    )
    for admin_id in config.ADMIN_IDS:
        try:
            await client.send_message(admin_id, alert_text)
        except Exception:
            pass
