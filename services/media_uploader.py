import asyncio
import math
import os
import time
import uuid
from pyrogram import Client
from pyrogram.enums import ParseMode
from pyrogram.errors import FloodWait
from pyrogram.types import Message
import config
import database
from services.zip_extractor import write_split_chunk
from utils.helpers import clean_up, format_bytes
from utils.progress import progress_for_pyrogram

SUPPORTED_MEDIA = {
    "video": [".mp4", ".mkv", ".avi", ".mov", ".webm"],
    "audio": [".mp3", ".m4a", ".aac", ".wav", ".flac", ".ogg"],
    "image": [".jpg", ".jpeg", ".png", ".webp", ".gif"],
    "document": [".pdf", ".epub", ".txt"],
}
_MAX_TELEGRAM_UPLOAD_BYTES = 2000 * 1024 * 1024  # 2000 MiB Telegram bot limit


def get_file_type(ext: str):
    ext = ext.lower()
    for f_type, extensions in SUPPORTED_MEDIA.items():
        if ext in extensions:
            return f_type
    return None


_PHOTO_FALLBACK_MARKERS = (
    "PHOTO_INVALID_DIMENSIONS",
    "PHOTO_EXT_INVALID",
    "IMAGE_PROCESS_FAILED",
    "PHOTO_SAVE_FILE_INVALID",
)
_MAX_PHOTO_BYTES = 10 * 1024 * 1024


async def _send_media(
    app: Client,
    chat_id: int,
    f_type: str,
    file_path: str,
    caption: str,
    status_msg: Message | None = None,
) -> Message:
    ext = os.path.splitext(file_path)[1].lower()
    safe_caption = caption[:1024]
    progress_kwargs = {}
    if status_msg is not None:
        progress_kwargs = {
            "progress": progress_for_pyrogram,
            "progress_args": (f"⬆️ Uploading {f_type}...", status_msg, time.time()),
        }
    if f_type == "video":
        return await app.send_video(
            chat_id,
            video=file_path,
            caption=safe_caption,
            supports_streaming=True,
            parse_mode=ParseMode.DISABLED,
            **progress_kwargs,
        )
    if f_type == "audio":
        return await app.send_audio(
            chat_id,
            audio=file_path,
            caption=safe_caption,
            parse_mode=ParseMode.DISABLED,
            **progress_kwargs,
        )
    if f_type == "image":
        if ext == ".gif":
            return await app.send_animation(
                chat_id,
                animation=file_path,
                caption=safe_caption,
                parse_mode=ParseMode.DISABLED,
                **progress_kwargs,
            )
        if ext == ".webp" or os.path.getsize(file_path) > _MAX_PHOTO_BYTES:
            return await app.send_document(
                chat_id,
                document=file_path,
                caption=safe_caption,
                parse_mode=ParseMode.DISABLED,
                **progress_kwargs,
            )
        try:
            return await app.send_photo(
                chat_id,
                photo=file_path,
                caption=safe_caption,
                parse_mode=ParseMode.DISABLED,
                **progress_kwargs,
            )
        except Exception as e:
            if any(marker in str(e) for marker in _PHOTO_FALLBACK_MARKERS):
                return await app.send_document(
                    chat_id,
                    document=file_path,
                    caption=safe_caption,
                    parse_mode=ParseMode.DISABLED,
                    **progress_kwargs,
                )
            raise
    return await app.send_document(
        chat_id,
        document=file_path,
        caption=safe_caption,
        parse_mode=ParseMode.DISABLED,
        **progress_kwargs,
    )


def _truncate_utf8(text: str, max_bytes: int) -> str:
    encoded = text.encode("utf-8")
    if len(encoded) <= max_bytes:
        return text
    return encoded[:max_bytes].decode("utf-8", errors="ignore")


def _make_split_part_name(file_name: str, part_idx: int, width: int, max_bytes: int = 250) -> str:
    """Build `<file_name>.<NNN>` guaranteed to fit within filesystem byte limits."""
    suffix = f".{part_idx:0{width}d}"
    suffix_bytes = len(suffix.encode("utf-8"))
    if len(file_name.encode("utf-8")) + suffix_bytes <= max_bytes:
        return f"{file_name}{suffix}"
    stem, ext = os.path.splitext(file_name)
    ext_bytes = len(ext.encode("utf-8"))
    avail_for_stem = max_bytes - suffix_bytes - ext_bytes
    if avail_for_stem > 0:
        return f"{_truncate_utf8(stem, avail_for_stem)}{ext}{suffix}"
    return f"{_truncate_utf8(file_name, max(1, max_bytes - suffix_bytes))}{suffix}"


async def _upload_auto_split_file(
    app: Client,
    chat_id: int,
    file_path: str,
    file_name: str,
    file_size: int,
    chunk_bytes: int,
    base_temp_dir: str,
) -> tuple[bool, list[int]]:
    total_parts = math.ceil(file_size / chunk_bytes)
    width = max(3, len(str(total_parts)))
    split_temp_dir = os.path.join(base_temp_dir, f".autosplit_{uuid.uuid4().hex}")
    os.makedirs(split_temp_dir, exist_ok=True)
    sent_ids: list[int] = []
    all_ok = True

    info_msg = None
    try:
        try:
            info_msg = await app.send_message(
                chat_id,
                (
                    f"✂️ **Auto-Splitting Large File**\n\n"
                    f"**File:** {file_name}\n"
                    f"**Size:** {format_bytes(file_size)}\n"
                    f"**Parts:** {total_parts} (up to {format_bytes(chunk_bytes)} each)"
                ),
                parse_mode=ParseMode.DISABLED,
            )
        except FloodWait as e:
            await asyncio.sleep(e.value)
        except Exception:
            pass

        for part_idx in range(1, total_parts + 1):
            offset = (part_idx - 1) * chunk_bytes
            length = min(chunk_bytes, file_size - offset)
            part_name = _make_split_part_name(file_name, part_idx, width)
            part_path = os.path.join(split_temp_dir, part_name)
            status_msg = None
            try:
                await write_split_chunk(file_path, part_path, offset, length)
                try:
                    status_msg = await app.send_message(
                        chat_id,
                        f"Uploading split part {part_idx}/{total_parts}: {part_name}...",
                        parse_mode=ParseMode.DISABLED,
                    )
                except FloodWait as e:
                    await asyncio.sleep(e.value)
                except Exception:
                    pass

                if part_idx == 1:
                    caption = (
                        f"{part_name} (Part {part_idx}/{total_parts} — "
                        "merge with 7-Zip, WinRAR, cat, or copy /b)"
                    )[:1024]
                else:
                    caption = f"{part_name} (Part {part_idx}/{total_parts})"[:1024]

                kwargs = {
                    "document": part_path,
                    "caption": caption,
                    "parse_mode": ParseMode.DISABLED,
                }
                if status_msg is not None:
                    kwargs["progress"] = progress_for_pyrogram
                    kwargs["progress_args"] = (
                        f"⬆️ Uploading part {part_idx}/{total_parts}...",
                        status_msg,
                        time.time(),
                    )

                try:
                    sent = await app.send_document(chat_id, **kwargs)
                except FloodWait as e:
                    await asyncio.sleep(e.value)
                    if status_msg is not None:
                        kwargs["progress_args"] = (
                            f"⬆️ Uploading part {part_idx}/{total_parts}...",
                            status_msg,
                            time.time(),
                        )
                    sent = await app.send_document(chat_id, **kwargs)

                if sent and sent.id:
                    sent_ids.append(sent.id)
            except Exception as e:
                all_ok = False
                try:
                    await app.send_message(
                        chat_id,
                        f"❌ Failed to upload split part {part_name}: {str(e)[:3000]}",
                        parse_mode=ParseMode.DISABLED,
                    )
                except Exception:
                    pass
            finally:
                clean_up(part_path)
                if status_msg:
                    try:
                        await status_msg.delete()
                    except Exception:
                        pass
    finally:
        clean_up(split_temp_dir)
        if info_msg:
            try:
                await info_msg.delete()
            except Exception:
                pass

    return all_ok, sent_ids


async def scan_and_upload(
    app: Client,
    message: Message,
    directory: str,
    settings: dict | None = None,
) -> tuple[int, int, list[int]]:
    if settings is None:
        settings = await database.get_settings()
    auto_split_enabled = settings.get("auto_split_enabled", config.AUTO_SPLIT_ENABLED)
    chunk_mb = int(settings.get("auto_split_chunk_mb", config.AUTO_SPLIT_CHUNK_MB) or config.AUTO_SPLIT_CHUNK_MB)
    chunk_mb = min(max(chunk_mb, 10), 2000)
    chunk_bytes = chunk_mb * 1024 * 1024
    parent_temp_dir = os.path.dirname(os.path.abspath(directory)) or "."

    uploaded = 0
    total_found = 0
    sent_message_ids: list[int] = []

    for root, dirs, files in os.walk(directory):
        dirs.sort()
        for file in sorted(files):
            ext = os.path.splitext(file)[1]
            f_type = get_file_type(ext)
            if not f_type:
                continue

            file_path = os.path.join(root, file)
            if os.path.islink(file_path):
                continue

            total_found += 1
            file_size = os.path.getsize(file_path)
            if file_size == 0:
                try:
                    await app.send_message(
                        message.chat.id,
                        f"⚠️ Skipped empty file (0 bytes): {file}",
                        parse_mode=ParseMode.DISABLED,
                    )
                except Exception:
                    pass
                continue

            if auto_split_enabled and file_size > chunk_bytes:
                ok, part_msg_ids = await _upload_auto_split_file(
                    app=app,
                    chat_id=message.chat.id,
                    file_path=file_path,
                    file_name=file,
                    file_size=file_size,
                    chunk_bytes=chunk_bytes,
                    base_temp_dir=parent_temp_dir,
                )
                sent_message_ids.extend(part_msg_ids)
                if ok:
                    uploaded += 1
                    clean_up(file_path)
                continue

            if file_size > _MAX_TELEGRAM_UPLOAD_BYTES:
                try:
                    await app.send_message(
                        message.chat.id,
                        f"❌ Skipped {file} ({format_bytes(file_size)}): exceeds Telegram's 2000 MB single-file upload limit "
                        "and Auto-Split is currently disabled.",
                        parse_mode=ParseMode.DISABLED,
                    )
                except Exception:
                    pass
                continue

            status_msg = None
            try:
                try:
                    status_msg = await app.send_message(
                        message.chat.id,
                        f"Uploading: {file}...",
                        parse_mode=ParseMode.DISABLED,
                    )
                except FloodWait as e:
                    await asyncio.sleep(e.value)
                except Exception:
                    pass
                try:
                    sent = await _send_media(app, message.chat.id, f_type, file_path, file, status_msg=status_msg)
                except FloodWait as e:
                    await asyncio.sleep(e.value)
                    sent = await _send_media(app, message.chat.id, f_type, file_path, file, status_msg=status_msg)

                if sent and sent.id:
                    sent_message_ids.append(sent.id)
                uploaded += 1

                if status_msg:
                    try:
                        await status_msg.delete()
                    except Exception:
                        pass
            except Exception as e:
                if status_msg:
                    try:
                        await status_msg.delete()
                    except Exception:
                        pass
                try:
                    await app.send_message(
                        message.chat.id,
                        f"❌ Failed to upload {file}: {str(e)[:3000]}",
                        parse_mode=ParseMode.DISABLED,
                    )
                except Exception:
                    pass

    return total_found, uploaded, sent_message_ids
