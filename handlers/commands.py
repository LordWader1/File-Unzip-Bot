from pyrogram import Client, filters
from pyrogram.errors import MessageNotModified
from pyrogram.types import CallbackQuery, Message
import config
import database
from handlers.admin import ADMIN_STATES
from keyboards.menus import force_sub_keyboard, main_menu, terms_accept_keyboard
from utils.force_sub import check_force_sub, send_force_sub_prompt
from utils.helpers import format_duration, format_free_limit, format_prem_limit, format_size_limit_mb
from utils.shortener import (
    needs_verification,
    notify_admins_of_ban,
    send_bypass_warning_with_new_link,
    send_verification_prompt,
)
from utils.terms import get_terms_text, send_terms_prompt

def _owner_label() -> str:
    return config.OWNER_USERNAME or "the bot owner"


def _build_welcome_text() -> str:
    lines = [
        "👋 **Welcome to ZIP Extractor Bot!**\n",
        "Send me any `.zip` file or split archive parts (`.zip.001`, `.zip.002`, or `.z01` + `.zip`), "
        "and I will securely extract and upload all supported media files back to you.\n",
        "**Supported Media:** Videos, Audios, Images, and Documents.\n",
    ]
    social_lines = []
    if config.CHANNEL_USERNAME:
        social_lines.append(f"📢 **Updates Channel:** {config.CHANNEL_USERNAME}")
    if config.OWNER_USERNAME:
        social_lines.append(f"👨‍💻 **Owner:** {config.OWNER_USERNAME}")
    if social_lines:
        lines.append("\n".join(social_lines) + "\n")
    lines.append(
        "⚠️ __By using this bot, you agree to our /terms — you are solely responsible for all uploaded content.__"
    )
    return "\n".join(lines)


WELCOME_TEXT = _build_welcome_text()


async def _safe_edit(message: Message, text: str, reply_markup=None):
    try:
        await message.edit_text(text, reply_markup=reply_markup)
    except MessageNotModified:
        pass


def _banned_text() -> str:
    return (
        "🚫 **Access Blocked**\n\n"
        "You are banned from using this bot.\n"
        f"Contact {_owner_label()} if you believe this is a mistake."
    )


@Client.on_message(filters.command(["start", "help"]) & filters.private)
async def start_command(client: Client, message: Message):
    if not message.from_user:
        return
    user_id = message.from_user.id
    ADMIN_STATES.pop(user_id, None)
    await database.get_user(user_id)

    banned, _ = await database.is_user_banned(user_id)
    if banned:
        return await message.reply(_banned_text())

    ok, invite_link = await check_force_sub(client, user_id)
    if not ok:
        return await send_force_sub_prompt(message, invite_link)

    if len(message.command) > 1 and message.command[1].startswith("verify_"):
        token = message.command[1][len("verify_"):]
        settings = await database.get_settings()
        duration_sec = settings.get("verify_duration_seconds", config.VERIFY_DURATION_SECONDS)
        verified_ok, reason, expiry = await database.verify_user_token(
            user_id,
            token,
            duration_sec,
            anti_bypass_enabled=settings.get("anti_bypass_enabled", True),
            min_verify_seconds=settings.get("min_verify_seconds", config.MIN_VERIFY_SECONDS),
            max_bypass_strikes=settings.get("max_bypass_strikes", config.MAX_BYPASS_STRIKES),
        )
        if verified_ok and expiry:
            expiry_local = expiry.astimezone(database.tz).strftime("%Y-%m-%d %H:%M %Z")
            return await message.reply(
                "✅ **Verification Successful!**\n\n"
                f"You now have access to the bot for **{format_duration(duration_sec)}**.\n"
                f"⏳ **Expires:** {expiry_local}\n\n"
                "Send me a `.zip` file to get started!",
                reply_markup=main_menu(),
            )
        if reason == "bypass_warn":
            return await send_bypass_warning_with_new_link(client, message, settings, user_id)
        if reason == "bypass_banned":
            await notify_admins_of_ban(client, user_id, getattr(message.from_user, "username", None))
            return await message.reply(
                "🚫 **Access Blocked**\n\n"
                "Your account has been permanently blocked for repeated verification bypass attempts.\n"
                f"Contact {_owner_label()} if you believe this is a mistake."
            )
        already_ok, active_expiry = await database.is_user_verified(user_id)
        if already_ok and active_expiry:
            expiry_local = active_expiry.astimezone(database.tz).strftime("%Y-%m-%d %H:%M %Z")
            return await message.reply(
                f"✅ You are already verified!\n⏳ **Expires:** {expiry_local}\n\nSend me a `.zip` file to get started!",
                reply_markup=main_menu(),
            )
        return await message.reply(
            "❌ **Invalid or Expired Verification Link.**\n\n"
            "Please send a `.zip` file or run /verify to generate a fresh link.",
            reply_markup=main_menu(),
        )

    if not await database.has_accepted_terms(user_id):
        return await send_terms_prompt(message)

    await message.reply(WELCOME_TEXT, reply_markup=main_menu())


@Client.on_message(filters.command("terms") & filters.private)
async def terms_command(client: Client, message: Message):
    if not message.from_user:
        return
    user_id = message.from_user.id
    ADMIN_STATES.pop(user_id, None)
    await database.get_user(user_id)

    banned, _ = await database.is_user_banned(user_id)
    if banned:
        return await message.reply(_banned_text())

    if await database.has_accepted_terms(user_id):
        return await message.reply(
            get_terms_text() + "\n\n✅ __You have accepted these Terms of Use.__",
            reply_markup=main_menu(),
        )
    await send_terms_prompt(message)


@Client.on_message(filters.command("verify") & filters.private)
async def verify_command(client: Client, message: Message):
    if not message.from_user:
        return
    user_id = message.from_user.id
    ADMIN_STATES.pop(user_id, None)
    await database.get_user(user_id)

    banned, _ = await database.is_user_banned(user_id)
    if banned:
        return await message.reply(_banned_text())

    ok, invite_link = await check_force_sub(client, user_id)
    if not ok:
        return await send_force_sub_prompt(message, invite_link)

    if not await database.has_accepted_terms(user_id):
        return await send_terms_prompt(message)

    must_verify, settings = await needs_verification(user_id)
    if must_verify:
        return await send_verification_prompt(client, message, settings)

    verified, expiry = await database.is_user_verified(user_id)
    if verified and expiry:
        expiry_local = expiry.astimezone(database.tz).strftime("%Y-%m-%d %H:%M %Z")
        return await message.reply(
            f"✅ Your access token is already active!\n⏳ **Expires:** {expiry_local}",
            reply_markup=main_menu(),
        )
    await message.reply("✅ You already have full access to the bot!", reply_markup=main_menu())


@Client.on_callback_query(filters.regex(r"^check_fsub$"))
async def check_fsub_callback(client: Client, callback: CallbackQuery):
    user_id = callback.from_user.id
    await database.get_user(user_id)
    banned, _ = await database.is_user_banned(user_id)
    if banned:
        return await callback.answer("🚫 You are banned from using this bot.", show_alert=True)
    ok, invite_link = await check_force_sub(client, user_id)
    if not ok:
        if invite_link:
            try:
                await callback.message.edit_reply_markup(force_sub_keyboard(invite_link))
            except MessageNotModified:
                pass
            except Exception:
                pass
        return await callback.answer("❌ You haven't joined the channel yet! Please join first.", show_alert=True)

    if not await database.has_accepted_terms(user_id):
        await callback.answer("✅ Channel verified! Please accept Terms of Use.")
        return await _safe_edit(
            callback.message,
            get_terms_text() + "\n\n⚠️ Tap **✅ I Agree & Continue** below to accept these terms and start using the bot.",
            reply_markup=terms_accept_keyboard(),
        )

    await callback.answer("✅ Verified! Welcome.")
    await _safe_edit(callback.message, WELCOME_TEXT, reply_markup=main_menu())


@Client.on_callback_query(filters.regex(r"^accept_terms$"))
async def accept_terms_callback(client: Client, callback: CallbackQuery):
    user_id = callback.from_user.id
    banned, _ = await database.is_user_banned(user_id)
    if banned:
        return await callback.answer("🚫 You are banned from using this bot.", show_alert=True)
    await database.accept_terms(user_id)
    await callback.answer("✅ Terms of Use accepted!")
    await _safe_edit(callback.message, WELCOME_TEXT, reply_markup=main_menu())


@Client.on_callback_query(filters.regex(r"^decline_terms$"))
async def decline_terms_callback(client: Client, callback: CallbackQuery):
    await callback.answer("You declined the Terms of Use.", show_alert=True)
    await _safe_edit(
        callback.message,
        "❌ **Terms Declined**\n\n"
        "You must accept our Terms of Use (confirming full responsibility for all uploaded content) "
        "to use this bot.\n\nSend /start anytime if you decide to accept.",
    )


@Client.on_callback_query(filters.regex(r"^terms_info$"))
async def terms_info_callback(client: Client, callback: CallbackQuery):
    user_id = callback.from_user.id
    banned, _ = await database.is_user_banned(user_id)
    if banned:
        return await callback.answer("🚫 You are banned from using this bot.", show_alert=True)
    if await database.has_accepted_terms(user_id):
        await _safe_edit(
            callback.message,
            get_terms_text() + "\n\n✅ __You have accepted these Terms of Use.__",
            reply_markup=main_menu(),
        )
    else:
        await _safe_edit(
            callback.message,
            get_terms_text() + "\n\n⚠️ Tap **✅ I Agree & Continue** below to accept these terms and start using the bot.",
            reply_markup=terms_accept_keyboard(),
        )
    await callback.answer()


@Client.on_callback_query(filters.regex(r"^my_profile$"))
async def profile_callback(client: Client, callback: CallbackQuery):
    user_id = callback.from_user.id
    banned, _ = await database.is_user_banned(user_id)
    if banned:
        return await callback.answer("🚫 You are banned from using this bot.", show_alert=True)
    ok, invite_link = await check_force_sub(client, user_id)
    if not ok:
        await callback.answer("📢 Please join our channel first.", show_alert=True)
        return await send_force_sub_prompt(callback.message, invite_link)
    if not await database.has_accepted_terms(user_id):
        await callback.answer("📜 Please accept our Terms of Use first.", show_alert=True)
        return await send_terms_prompt(callback.message)

    user = await database.get_user(user_id)
    settings = await database.get_settings()
    is_prem = user.get("is_premium", False)
    plan = "💎 Premium (Ad-Free)" if is_prem else "🆓 Free"

    if is_prem:
        prem_daily = settings.get("prem_daily_limit", config.PREMIUM_DAILY_LIMIT)
        limit = format_prem_limit(prem_daily)
        prem_mb = settings.get("prem_max_file_size_mb", config.MAX_FILE_SIZE_MB)
        max_size = format_size_limit_mb(prem_mb, "Unlimited (Telegram max)")
        split_limit = format_prem_limit(settings.get("split_prem_daily_limit", config.SPLIT_PREMIUM_DAILY_LIMIT))
        split_total = format_size_limit_mb(settings.get("split_prem_max_total_mb", config.SPLIT_PREMIUM_MAX_TOTAL_MB))
        cooldown_line = ""
    else:
        limit = format_free_limit(settings.get("free_daily_limit", config.FREE_DAILY_LIMIT))
        free_mb = settings.get("free_max_file_size_mb", config.MAX_FILE_SIZE_MB)
        max_size = format_size_limit_mb(free_mb, "Unlimited (Telegram max)")
        split_limit = format_free_limit(settings.get("split_free_daily_limit", config.SPLIT_FREE_DAILY_LIMIT))
        split_total = format_size_limit_mb(settings.get("split_free_max_total_mb", config.SPLIT_FREE_MAX_TOTAL_MB))
        cd = settings.get("free_cooldown_seconds", 0)
        cooldown_line = f"**Cooldown:** {format_duration(cd)}\n" if cd > 0 else ""

    text = (
        f"👤 **Your Profile**\n\n"
        f"**ID:** `{user_id}`\n"
        f"**Plan:** {plan}\n"
        f"**Daily Limit:** {limit}\n"
        f"**Used Today:** {user.get('daily_count', 0)}\n"
        f"**Split Daily Limit:** {split_limit}\n"
        f"**Splits Today:** {user.get('split_daily_count', 0)}\n"
        f"**Max File Size:** {max_size}\n"
        f"**Split Total Max Size:** {split_total}\n"
        f"{cooldown_line}"
    )

    if is_prem and user.get("premium_expiry"):
        expiry_local = database._as_utc(user["premium_expiry"]).astimezone(database.tz)
        text += f"**Premium Expires:** {expiry_local.strftime('%Y-%m-%d %H:%M %Z')}\n"
    elif settings.get("shortener_enabled") and settings.get("shortener_url") and settings.get("shortener_api") and user_id not in config.ADMIN_IDS:
        verified, v_expiry = await database.is_user_verified(user_id)
        if verified and v_expiry:
            v_local = v_expiry.astimezone(database.tz).strftime("%Y-%m-%d %H:%M %Z")
            text += f"**Access Token:** ✅ Active (Expires: {v_local})\n"
        else:
            text += "**Access Token:** ❌ Not Verified (use /verify)\n"

    if settings.get("user_auto_delete_enabled", True) and settings.get("user_auto_delete_time", 300) > 0:
        text += f"\n🗑 **Input File Auto-Delete:** {format_duration(settings['user_auto_delete_time'])} after download.\n"
    if settings.get("auto_delete_enabled", True) and settings.get("auto_delete_time", 43200) > 0:
        text += f"⏳ **Result Files Auto-Delete:** {format_duration(settings['auto_delete_time'])} after completion.\n"

    await _safe_edit(callback.message, text, reply_markup=main_menu())
    await callback.answer()


@Client.on_callback_query(filters.regex(r"^premium_info$"))
async def premium_info_callback(client: Client, callback: CallbackQuery):
    user_id = callback.from_user.id
    banned, _ = await database.is_user_banned(user_id)
    if banned:
        return await callback.answer("🚫 You are banned from using this bot.", show_alert=True)
    ok, invite_link = await check_force_sub(client, user_id)
    if not ok:
        await callback.answer("📢 Please join our channel first.", show_alert=True)
        return await send_force_sub_prompt(callback.message, invite_link)
    if not await database.has_accepted_terms(user_id):
        await callback.answer("📜 Please accept our Terms of Use first.", show_alert=True)
        return await send_terms_prompt(callback.message)

    settings = await database.get_settings()
    prem_mb = settings.get("prem_max_file_size_mb", config.MAX_FILE_SIZE_MB)
    max_size_label = format_size_limit_mb(prem_mb, "2000 MB (Telegram max)")
    split_total_label = format_size_limit_mb(settings.get("split_prem_max_total_mb", config.SPLIT_PREMIUM_MAX_TOTAL_MB))
    contact_line = (
        f"👨‍💻 Contact Owner ({config.OWNER_USERNAME}) to upgrade your account."
        if config.OWNER_USERNAME
        else "👨‍💻 Contact the bot owner to upgrade your account."
    )
    footer_lines = [contact_line]
    if config.CHANNEL_USERNAME:
        footer_lines.append(f"📢 Official Channel: {config.CHANNEL_USERNAME}")
    text = (
        "💎 **Premium Membership**\n\n"
        "• 🚫 **Ad-Free Access:** Skip all shortener verification links\n"
        "• ♾ **Higher / Unlimited Limits:** Expanded daily & split quotas\n"
        f"• 📦 **Full Features:** Single `.zip` up to {max_size_label}, split archives up to {split_total_label}\n"
        "• 📅 **Flexible Plans:** 30 days, 60 days, 90+ days\n\n"
        + "\n".join(footer_lines)
    )
    await _safe_edit(callback.message, text, reply_markup=main_menu())
    await callback.answer()


@Client.on_callback_query(filters.regex(r"^help_menu$"))
async def help_callback(client: Client, callback: CallbackQuery):
    user_id = callback.from_user.id
    banned, _ = await database.is_user_banned(user_id)
    if banned:
        return await callback.answer("🚫 You are banned from using this bot.", show_alert=True)
    ok, invite_link = await check_force_sub(client, user_id)
    if not ok:
        await callback.answer("📢 Please join our channel first.", show_alert=True)
        return await send_force_sub_prompt(callback.message, invite_link)
    if not await database.has_accepted_terms(user_id):
        await callback.answer("📜 Please accept our Terms of Use first.", show_alert=True)
        return await send_terms_prompt(callback.message)

    await _safe_edit(callback.message, WELCOME_TEXT, reply_markup=main_menu())
    await callback.answer()
