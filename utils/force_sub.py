import logging
import re
from urllib.parse import urlparse
from pyrogram import Client
from pyrogram.enums import ChatMemberStatus
from pyrogram.errors import (
    ChannelPrivate,
    ChatAdminRequired,
    PeerIdInvalid,
    UserNotParticipant,
    UsernameInvalid,
    UsernameNotOccupied,
)
import config
import database
from keyboards.menus import force_sub_keyboard

logger = logging.getLogger(__name__)


def parse_channel_identifier(raw: str | int) -> str | int:
    if isinstance(raw, int):
        return raw
    text = raw.strip()
    lower = text.lower()
    for prefix in ("https://t.me/", "http://t.me/", "t.me/", "https://telegram.me/", "http://telegram.me/", "telegram.me/"):
        if lower.startswith(prefix):
            slug = text[len(prefix):].split("?", 1)[0].strip("/")
            if slug.startswith("c/"):
                parts = slug.split("/")
                if len(parts) >= 2 and parts[1].isascii() and parts[1].isdigit():
                    return int(f"-100{parts[1]}")
            elif slug.startswith("s/"):
                parts = slug.split("/")
                if len(parts) >= 2 and parts[1]:
                    return f"@{parts[1]}"
            elif slug.startswith("+") or slug.startswith("joinchat/"):
                return text
            elif slug:
                return f"@{slug.split('/')[0]}"
            return text
    if re.fullmatch(r"-?\d+", text) and text.lstrip("-").isascii():
        return int(text)
    if not text.startswith("@"):
        return f"@{text}"
    return text


async def resolve_invite_link(client: Client, channel: str | int, existing_link: str | None = None) -> str | None:
    if existing_link:
        return existing_link
    try:
        chat = await client.get_chat(channel)
        if chat.username:
            return f"https://t.me/{chat.username}"
        if chat.invite_link:
            return chat.invite_link
        return await client.export_chat_invite_link(chat.id)
    except Exception as e:
        logger.warning("Could not resolve invite link for %s: %s", channel, e)
        if isinstance(channel, str) and channel.startswith("@"):
            return f"https://t.me/{channel.lstrip('@')}"
        return None


def _safe_inline(val) -> str:
    return str(val).replace("`", "'").replace("**", "").replace("__", "")


async def verify_channel_setup(client: Client, channel_input: str | int) -> tuple[bool, str, str | int | None, str | None]:
    """Validate that the bot can access the channel and check membership."""
    channel = parse_channel_identifier(channel_input)
    if isinstance(channel, str) and ("/+" in channel or "/joinchat/" in channel):
        return (
            False,
            "❌ Please send the channel's `@username`, `-100...` ID, or **forward a message** from the channel "
            "(invite links cannot be resolved by bots).",
            None,
            None,
        )
    try:
        chat = await client.get_chat(channel)
    except Exception as e:
        return False, f"❌ Could not access channel `{_safe_inline(channel)}`:\n`{_safe_inline(e)}`", None, None

    safe_title = _safe_inline(chat.title)
    try:
        me_id = client.me.id if getattr(client, "me", None) else "me"
        bot_member = await client.get_chat_member(chat.id, me_id)
        if bot_member.status not in (ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER):
            return (
                False,
                f"⚠️ I found **{safe_title}**, but I am not an **Administrator** there.\n"
                "Please promote me to Admin in that channel/group so I can verify subscribers, then try again.",
                None,
                None,
            )
    except Exception as e:
        return (
            False,
            f"⚠️ Could not verify my admin permissions in **{safe_title}**:\n`{_safe_inline(e)}`\n\n"
            "Make sure I am added as an Administrator in the channel.",
            None,
            None,
        )

    invite_link = await resolve_invite_link(client, chat.id)
    normalized = f"@{chat.username}" if chat.username else chat.id
    return True, f"✅ Channel **{safe_title}** (`{normalized}`) verified!", normalized, invite_link


async def check_force_sub(client: Client, user_id: int) -> tuple[bool, str | None]:
    """Return (is_allowed, invite_link_if_blocked)."""
    if user_id in config.ADMIN_IDS:
        return True, None

    settings = await database.get_settings()
    if not settings.get("force_sub_enabled"):
        return True, None

    channel = settings.get("force_sub_channel")
    if not channel:
        return True, None

    channel = parse_channel_identifier(channel)
    invite_link = settings.get("force_sub_invite_link")

    try:
        member = await client.get_chat_member(channel, user_id)
        if member.status in (ChatMemberStatus.LEFT, ChatMemberStatus.BANNED) or (
            member.status == ChatMemberStatus.RESTRICTED and getattr(member, "is_member", True) is False
        ):
            invite_link = await resolve_invite_link(client, channel, invite_link)
            if invite_link and invite_link != settings.get("force_sub_invite_link"):
                await database.update_settings(force_sub_invite_link=invite_link)
            return False, invite_link
        return True, None
    except UserNotParticipant:
        invite_link = await resolve_invite_link(client, channel, invite_link)
        if invite_link and invite_link != settings.get("force_sub_invite_link"):
            await database.update_settings(force_sub_invite_link=invite_link)
        return False, invite_link
    except (ChatAdminRequired, ChannelPrivate, UsernameInvalid, UsernameNotOccupied, PeerIdInvalid) as e:
        logger.error("Force Subscribe check failed for channel %s: %s", channel, e)
        return True, None
    except Exception as e:
        logger.error("Unexpected Force Subscribe error: %s", e)
        return True, None


def _is_valid_http_url(url: str | None) -> bool:
    if not url or any(ch.isspace() for ch in url):
        return False
    try:
        parsed = urlparse(url)
    except ValueError:
        return False
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


async def send_force_sub_prompt(message, invite_link: str | None):
    text = (
        "📢 **Subscription Required!**\n\n"
        "You must join our official channel before using this bot.\n"
        "Please join using the button below, then tap **✅ I Joined / Try Again**."
    )
    if _is_valid_http_url(invite_link):
        await message.reply(text, reply_markup=force_sub_keyboard(invite_link))
    else:
        await message.reply(
            "📢 **Subscription Required!**\n\n"
            "Please join our channel to use this bot (contact admin if the invite link is missing)."
        )
