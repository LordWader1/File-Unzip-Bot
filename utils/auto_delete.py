import asyncio
import logging
from datetime import datetime, timedelta
import pytz
from pyrogram import Client
from pyrogram.errors import FloodWait
import database
from utils.helpers import format_duration

logger = logging.getLogger(__name__)
_active_tasks: dict = {}


async def _delete_messages_chunked(client: Client, chat_id: int, message_ids: list[int]):
    for i in range(0, len(message_ids), 100):
        chunk = message_ids[i : i + 100]
        try:
            await client.delete_messages(chat_id=chat_id, message_ids=chunk)
        except FloodWait as e:
            await asyncio.sleep(e.value)
            try:
                await client.delete_messages(chat_id=chat_id, message_ids=chunk)
            except Exception as inner_e:
                logger.warning("Failed to delete messages after FloodWait in %s: %s", chat_id, inner_e)
        except Exception as e:
            logger.warning("Failed to delete messages in %s: %s", chat_id, e)


async def _delete_after_delay(
    client: Client,
    doc_id,
    chat_id: int,
    message_ids: list[int],
    status_message_id: int | None,
    delay_seconds: float,
    configured_delay: int,
):
    try:
        if delay_seconds > 0:
            await asyncio.sleep(delay_seconds)
        if message_ids:
            await _delete_messages_chunked(client, chat_id, message_ids)
        if status_message_id:
            try:
                await client.edit_message_text(
                    chat_id=chat_id,
                    message_id=status_message_id,
                    text=(
                        f"🗑 **Auto-Deleted:** {len(message_ids)} uploaded file(s) "
                        f"were automatically deleted after **{format_duration(configured_delay)}**."
                    ),
                )
            except Exception:
                pass
        try:
            await database.remove_pending_delete(doc_id)
        except Exception as e:
            logger.warning("Failed to remove pending delete %s: %s", doc_id, e)
    finally:
        _active_tasks.pop(doc_id, None)


async def schedule_auto_delete(
    client: Client,
    chat_id: int,
    message_ids: list[int],
    delay_seconds: int,
    status_message_id: int | None = None,
):
    if not message_ids or delay_seconds <= 0:
        return

    delete_at = datetime.now(pytz.UTC) + timedelta(seconds=delay_seconds)
    doc_id = await database.add_pending_delete(
        chat_id=chat_id,
        message_ids=message_ids,
        status_message_id=status_message_id,
        delete_at=delete_at,
        delay_seconds=delay_seconds,
    )
    task = asyncio.create_task(
        _delete_after_delay(
            client=client,
            doc_id=doc_id,
            chat_id=chat_id,
            message_ids=message_ids,
            status_message_id=status_message_id,
            delay_seconds=delay_seconds,
            configured_delay=delay_seconds,
        )
    )
    _active_tasks[doc_id] = task


async def cancel_active_tasks():
    """Cancel in-memory auto-delete timers cleanly on shutdown while keeping them persisted in DB."""
    items = list(_active_tasks.items())
    tasks = [task for _, task in items]
    for task in tasks:
        task.cancel()
    if tasks:
        await asyncio.gather(*tasks, return_exceptions=True)
    for doc_id, task in items:
        if _active_tasks.get(doc_id) is task:
            _active_tasks.pop(doc_id, None)


async def recover_pending_deletes(client: Client):
    """Resume any auto-delete jobs that survived a bot restart."""
    try:
        docs = await database.get_pending_deletes()
    except Exception as e:
        logger.error("Could not load pending auto-deletes: %s", e)
        return

    now_utc = datetime.now(pytz.UTC)
    recovered = 0
    for doc in docs:
        try:
            doc_id = doc["_id"]
            if doc_id in _active_tasks:
                continue
            delete_at = database._as_utc(doc["delete_at"])
            remaining = max(0.0, (delete_at - now_utc).total_seconds())
            chat_id = doc["chat_id"]
            message_ids = doc.get("message_ids", [])
            status_message_id = doc.get("status_message_id")
            configured_delay = doc.get("delay_seconds", int(remaining))
        except Exception as e:
            logger.warning("Skipping malformed pending auto-delete document %r: %s", doc, e)
            continue
        task = asyncio.create_task(
            _delete_after_delay(
                client=client,
                doc_id=doc_id,
                chat_id=chat_id,
                message_ids=message_ids,
                status_message_id=status_message_id,
                delay_seconds=remaining,
                configured_delay=configured_delay,
            )
        )
        _active_tasks[doc_id] = task
        recovered += 1
    if recovered:
        logger.info("Recovered %d pending auto-delete job(s).", recovered)
