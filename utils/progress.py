import time
import math
from utils.helpers import format_bytes

_last_edit_time: dict[tuple[int, int], float] = {}
_EDIT_INTERVAL_SECONDS = 5.0
_STALE_ENTRY_SECONDS = 3600.0


async def progress_for_pyrogram(current, total, ud_type, message, start):
    if total <= 0:
        return
    now = time.time()
    if len(_last_edit_time) > 1000:
        cutoff = now - _STALE_ENTRY_SECONDS
        for k in [k for k, ts in _last_edit_time.items() if ts < cutoff]:
            _last_edit_time.pop(k, None)
    msg_key = (message.chat.id, message.id)
    last_edit = _last_edit_time.get(msg_key, 0.0)
    is_done = current >= total
    if not is_done and (now - last_edit) < _EDIT_INTERVAL_SECONDS:
        return

    if is_done:
        _last_edit_time.pop(msg_key, None)
    else:
        _last_edit_time[msg_key] = now

    diff = max(now - start, 0.001)
    percentage = min(max(current * 100 / total, 0.0), 100.0)
    speed = max(current / diff, 1.0)
    time_to_completion = max(0.0, (total - current) / speed)
    filled = math.floor(percentage / 5)

    progress = "[{0}{1}] \n".format(
        "█" * filled,
        "░" * (20 - filled),
    )

    eta_total = int(time_to_completion)
    eta_h, eta_rem = divmod(eta_total, 3600)
    eta_m, eta_s = divmod(eta_rem, 60)

    tmp = progress + "{0} of {1}\nSpeed: {2}/s\nETA: {3}\n".format(
        format_bytes(current),
        format_bytes(total),
        format_bytes(speed),
        f"{eta_h:02d}:{eta_m:02d}:{eta_s:02d}",
    )

    try:
        await message.edit(text=f"**{ud_type}**\n\n{tmp}")
    except Exception:
        pass
