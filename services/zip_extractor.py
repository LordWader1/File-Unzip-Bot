import asyncio
from concurrent.futures import ThreadPoolExecutor
import ntpath
import os
import shutil
import stat
import subprocess
import zipfile

executor = ThreadPoolExecutor(max_workers=5)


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
    res = subprocess.run(
        [seven_zip, "x", archive_path, f"-o{extract_to}", "-p", "-y"],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        errors="replace",
    )
    if res.returncode != 0:
        raise RuntimeError(res.stderr.strip() or res.stdout.strip() or "7z extraction failed.")
    _remove_symlinks(extract_to)
    return [os.path.join(r, f) for r, _, fs in os.walk(extract_to) for f in fs]


def extract_sync(zip_path: str, extract_to: str) -> list[str]:
    extracted_files = []
    os.makedirs(extract_to, exist_ok=True)
    try:
        with zipfile.ZipFile(zip_path, "r") as zip_ref:
            for info in zip_ref.infolist():
                member = info.filename
                if not is_safe_path(extract_to, member):
                    continue  # Prevent directory traversal attacks
                mode = info.external_attr >> 16
                if mode and stat.S_ISLNK(mode):
                    continue  # Skip symlink entries
                zip_ref.extract(info, extract_to)
                extracted_files.append(os.path.join(extract_to, member))
    except NotImplementedError:
        if _find_7z_binary():
            return _extract_with_7z(zip_path, extract_to)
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
