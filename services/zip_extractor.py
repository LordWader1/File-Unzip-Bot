import asyncio
from concurrent.futures import ThreadPoolExecutor
import ntpath
import os
import re
import shutil
import stat
import subprocess
import zipfile

executor = ThreadPoolExecutor(max_workers=5)

EXTRACT_TIMEOUT_SECONDS = 600
_DISK_RESERVE_BYTES = 256 * 1024 * 1024  # Keep 256 MiB free headroom
_ZIP_BOMB_MIN_BYTES = 1 * 1024 * 1024 * 1024  # Apply ratio guard above 1 GiB
_ZIP_BOMB_MAX_RATIO = 100
_EXTRACT_CHUNK_BYTES = 4 * 1024 * 1024  # 4 MiB


def is_safe_path(basedir: str, path: str) -> bool:
    normalized = path.replace("\\", "/")
    if ntpath.splitdrive(path)[0] or os.path.isabs(normalized):
        return False
    real_base = os.path.realpath(os.path.abspath(basedir))
    resolved_path = os.path.realpath(os.path.abspath(os.path.join(real_base, normalized)))
    try:
        return os.path.commonpath([real_base, resolved_path]) == real_base
    except ValueError:
        return False


def _get_extract_budget(extract_to: str) -> int:
    free_bytes = shutil.disk_usage(extract_to).free
    return free_bytes - _DISK_RESERVE_BYTES if free_bytes > _DISK_RESERVE_BYTES else free_bytes


def _check_extraction_budget(total_bytes: int, archive_size: int, max_extract_bytes: int):
    if total_bytes > max_extract_bytes:
        raise ValueError("Insufficient disk space to extract this archive safely.")
    if (
        total_bytes > _ZIP_BOMB_MIN_BYTES
        and archive_size > 0
        and (total_bytes / archive_size) > _ZIP_BOMB_MAX_RATIO
    ):
        raise ValueError(
            "Archive rejected by safety guard (excessive compression ratio / possible zip bomb)."
        )


def _archive_set_size(archive_path: str) -> int:
    """Return total byte size of archive_path plus any sibling .z01/.z02 volumes."""
    total = os.path.getsize(archive_path) if os.path.exists(archive_path) else 0
    directory = os.path.dirname(os.path.abspath(archive_path))
    stem, ext = os.path.splitext(os.path.basename(archive_path))
    if ext.lower() == ".zip":
        pattern = re.compile(rf"^{re.escape(stem)}\.z\d{{2,}}$", re.IGNORECASE)
        try:
            for name in os.listdir(directory):
                if pattern.match(name):
                    candidate = os.path.join(directory, name)
                    if os.path.isfile(candidate):
                        total += os.path.getsize(candidate)
        except OSError:
            pass
    return total


def _is_7z_symlink_entry(entry: dict[str, str]) -> bool:
    if entry.get("Symbolic Link"):
        return True
    attrs = entry.get("Attributes", "").strip()
    if not attrs:
        return False
    tokens = attrs.split()
    if any(tok.startswith("l") for tok in tokens):
        return True
    first = tokens[0]
    if all(ch in "DRHSAELNPIOTCX." for ch in first) and "L" in first:
        return True
    return False


def _is_password_error(message: str) -> bool:
    lower = message.lower()
    return (
        "wrong password" in lower
        or "encrypted" in lower
        or "password required" in lower
        or "can not open encrypted archive" in lower
    )


def _parse_7z_slt_entries(stdout: str) -> list[dict[str, str]]:
    if "----------" not in stdout:
        return []
    body = stdout.split("----------", 1)[1]
    entries: list[dict[str, str]] = []
    current: dict[str, str] = {}
    for raw_line in body.splitlines():
        line = raw_line.strip()
        if not line:
            if current:
                entries.append(current)
                current = {}
            continue
        if " = " in raw_line:
            key, val = raw_line.split(" = ", 1)
            current[key.strip()] = val.strip()
        elif raw_line.endswith(" ="):
            current[raw_line[:-2].strip()] = ""
    if current:
        entries.append(current)
    return entries


def _safe_join_member(extract_to: str, member: str) -> str:
    parts = [p for p in member.replace("\\", "/").split("/") if p not in ("", ".")]
    return os.path.join(extract_to, *parts) if parts else extract_to


def _remove_symlinks(directory: str):
    for root, dirs, files in os.walk(directory, topdown=False, followlinks=False):
        for name in files:
            p = os.path.join(root, name)
            if os.path.islink(p):
                try:
                    os.remove(p)
                except OSError:
                    pass
        for name in dirs:
            p = os.path.join(root, name)
            if os.path.islink(p):
                try:
                    os.remove(p)
                except OSError:
                    pass


def _extract_with_7z(archive_path: str, extract_to: str) -> list[str]:
    seven_zip = _find_7z_binary()
    if not seven_zip:
        raise RuntimeError(
            "This archive format requires `7z` on the server. "
            "Please install `p7zip` / `7zip` on your host or send a standard `.zip` file."
        )
    os.makedirs(extract_to, exist_ok=True)
    archive_size = _archive_set_size(archive_path)
    max_extract_bytes = _get_extract_budget(extract_to)

    try:
        list_res = subprocess.run(
            [seven_zip, "l", "-slt", "-p", archive_path],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=EXTRACT_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("Archive inspection timed out.") from exc

    if list_res.returncode != 0:
        err_msg = list_res.stderr.strip() or list_res.stdout.strip() or "7z inspection failed."
        if _is_password_error(err_msg):
            raise ValueError("This archive is password-protected and cannot be extracted.")
        raise RuntimeError(err_msg)

    declared_total = 0
    for entry in _parse_7z_slt_entries(list_res.stdout):
        entry_path = entry.get("Path", "")
        if not entry_path:
            continue
        if not is_safe_path(extract_to, entry_path):
            raise ValueError("Archive rejected by safety guard (unsafe file path).")
        if _is_7z_symlink_entry(entry):
            raise ValueError("Archive rejected by safety guard (contains symlink entries).")
        size_raw = entry.get("Size", "0")
        if size_raw.isdigit():
            declared_total += int(size_raw)
    _check_extraction_budget(declared_total, archive_size, max_extract_bytes)

    try:
        res = subprocess.run(
            [seven_zip, "x", archive_path, f"-o{extract_to}", "-p", "-y"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=EXTRACT_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("Archive extraction timed out.") from exc

    if res.returncode != 0:
        err_msg = res.stderr.strip() or res.stdout.strip() or "7z extraction failed."
        if _is_password_error(err_msg):
            raise ValueError("This archive is password-protected and cannot be extracted.")
        raise RuntimeError(err_msg)

    _remove_symlinks(extract_to)
    extracted_files: list[str] = []
    actual_total = 0
    for r, _, fs in os.walk(extract_to, followlinks=False):
        for f in fs:
            p = os.path.join(r, f)
            extracted_files.append(p)
            try:
                actual_total += os.path.getsize(p)
            except OSError:
                pass
    _check_extraction_budget(actual_total, archive_size, max_extract_bytes)
    return extracted_files


def extract_sync(zip_path: str, extract_to: str) -> list[str]:
    extracted_files: list[str] = []
    os.makedirs(extract_to, exist_ok=True)
    archive_size = os.path.getsize(zip_path) if os.path.exists(zip_path) else 0
    max_extract_bytes = _get_extract_budget(extract_to)
    try:
        with zipfile.ZipFile(zip_path, "r") as zip_ref:
            safe_infos: list[zipfile.ZipInfo] = []
            declared_total = 0
            for info in zip_ref.infolist():
                member = info.filename
                if not is_safe_path(extract_to, member):
                    continue  # Prevent directory traversal attacks
                mode = info.external_attr >> 16
                if mode and stat.S_ISLNK(mode):
                    continue  # Skip symlink entries
                safe_infos.append(info)
                if not info.is_dir():
                    declared_total += max(0, info.file_size)

            _check_extraction_budget(declared_total, archive_size, max_extract_bytes)

            total_written = 0
            for info in safe_infos:
                dest_path = _safe_join_member(extract_to, info.filename)
                if dest_path == extract_to:
                    continue
                if info.is_dir():
                    os.makedirs(dest_path, exist_ok=True)
                    continue
                os.makedirs(os.path.dirname(dest_path) or extract_to, exist_ok=True)
                with zip_ref.open(info, "r") as src, open(dest_path, "wb") as dst:
                    while True:
                        chunk = src.read(_EXTRACT_CHUNK_BYTES)
                        if not chunk:
                            break
                        total_written += len(chunk)
                        _check_extraction_budget(total_written, archive_size, max_extract_bytes)
                        dst.write(chunk)
                extracted_files.append(dest_path)
    except NotImplementedError:
        if _find_7z_binary():
            return _extract_with_7z(zip_path, extract_to)
        raise
    except RuntimeError as e:
        if _is_password_error(str(e)):
            raise ValueError("This ZIP archive is password-protected and cannot be extracted.") from e
        raise
    return extracted_files


def merge_parts_sync(part_paths: list[str], output_zip_path: str, remove_after_read: bool = False):
    os.makedirs(os.path.dirname(output_zip_path) or ".", exist_ok=True)
    chunk_size = 4 * 1024 * 1024  # 4 MB
    with open(output_zip_path, "wb") as out_f:
        for part in part_paths:
            with open(part, "rb") as in_f:
                while True:
                    chunk = in_f.read(chunk_size)
                    if not chunk:
                        break
                    out_f.write(chunk)
            if remove_after_read:
                try:
                    os.remove(part)
                except OSError:
                    pass


def write_split_chunk_sync(src_path: str, dest_path: str, offset: int, length: int):
    """Stream a byte range [offset, offset + length) from src_path into dest_path."""
    os.makedirs(os.path.dirname(dest_path) or ".", exist_ok=True)
    buf_size = 4 * 1024 * 1024  # 4 MB
    remaining = length
    with open(src_path, "rb") as in_f, open(dest_path, "wb") as out_f:
        in_f.seek(offset)
        while remaining > 0:
            chunk = in_f.read(min(buf_size, remaining))
            if not chunk:
                break
            out_f.write(chunk)
            remaining -= len(chunk)


def _find_7z_binary() -> str | None:
    for cmd in ("7z", "7zz", "7za"):
        found = shutil.which(cmd)
        if found:
            return found
    return None


def extract_split_sync(
    split_kind: str,
    part_paths: list[str],
    extract_to: str,
    merged_zip_path: str,
) -> list[str]:
    os.makedirs(extract_to, exist_ok=True)

    if split_kind == "numeric_split":
        merge_parts_sync(part_paths, merged_zip_path, remove_after_read=True)
        if zipfile.is_zipfile(merged_zip_path):
            return extract_sync(merged_zip_path, extract_to)

        seven_zip = _find_7z_binary()
        if seven_zip:
            return _extract_with_7z(merged_zip_path, extract_to)

        raise ValueError("Merged file is not a valid ZIP archive (check that all parts were sent in full).")

    if split_kind == "z_split":
        main_zip = next((p for p in reversed(part_paths) if p.lower().endswith(".zip")), None)
        if not main_zip:
            raise ValueError("Missing the final `.zip` volume for this `.z01` split archive.")

        seven_zip = _find_7z_binary()
        if not seven_zip:
            raise RuntimeError(
                "`.z01` + `.zip` multi-volume archives require `7z` on the server. "
                "Please split using `.zip.001`, `.zip.002` format or install `p7zip` on your host."
            )
        return _extract_with_7z(main_zip, extract_to)

    raise ValueError(f"Unsupported split archive format: {split_kind}")


async def extract_zip(zip_path: str, extract_to: str):
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(executor, extract_sync, zip_path, extract_to)


async def write_split_chunk(src_path: str, dest_path: str, offset: int, length: int):
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(executor, write_split_chunk_sync, src_path, dest_path, offset, length)


async def extract_split_archive(
    split_kind: str,
    part_paths: list[str],
    extract_to: str,
    merged_zip_path: str,
):
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(
        executor,
        extract_split_sync,
        split_kind,
        part_paths,
        extract_to,
        merged_zip_path,
    )
