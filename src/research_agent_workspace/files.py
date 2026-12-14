"""Paths, content fingerprints and platform-specific file handles."""

import contextlib
import ctypes
import hashlib
import os
from pathlib import Path
import re
import shutil
import stat
from typing import BinaryIO
from unicodedata import normalize


class WorkspaceError(Exception):
    """An action could not safely complete."""


def canonical(path: str) -> str:
    parts = path.replace("\\", "/").split("/")
    for part in parts:
        if (
            not part
            or part.endswith((" ", "."))
            or re.search(r'[\x00-\x1f<>:"|?*]|~[0-9]+(?:\.|$)', part)
            or re.fullmatch(r"(?i)(con|prn|aux|nul|conin\$|conout\$|com[0-9¹²³]|lpt[0-9¹²³])(?:\..*)?", part)
        ):
            raise WorkspaceError(f"Invalid relative file path: {path}")
    return "/".join(parts)


def path_key(relative: str) -> str:
    return normalize("NFC", relative).casefold()


def checked_path(root: Path, relative: str) -> Path:
    path = root
    parts = canonical(relative).split("/")
    for index, part in enumerate(parts):
        path /= part
        try:
            info = path.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 1024:
            raise WorkspaceError(f"Linked path is unsupported: {relative}")
        if index < len(parts) - 1:
            if not stat.S_ISDIR(info.st_mode):
                raise WorkspaceError(f"Parent is not a directory: {relative}")
        elif not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise WorkspaceError(f"Expected a regular, single-link file: {relative}")
    return path


def managed_path(root: Path, name: str, *, write: bool = False) -> tuple[str, Path]:
    relative = canonical(name)
    parts = tuple(path_key(part) for part in relative.split("/"))
    if (
        any(part in {".raws", ".git", ".env", ".ssh", ".hg", ".svn"} for part in parts)
        or parts[-1].startswith(("~$", ".env."))
        or (write and parts[0] == "raw")
    ):
        raise WorkspaceError(f"Protected workspace path: {relative}")
    return relative, checked_path(root, relative)


def ensure_directory(root: Path, relative: str) -> Path:
    # A synthetic leaf lets the same checks validate every parent component.
    folder = checked_path(root, f"{relative}/.directory-check").parent
    folder.mkdir(parents=True, exist_ok=True)
    return checked_path(root, f"{relative}/.directory-check").parent


def check_office(path: Path) -> None:
    if path.suffix.lower() in {
        ".doc", ".docx", ".docm", ".dot", ".dotx", ".dotm",
        ".xls", ".xlsx", ".xlsb", ".xlsm", ".xlt", ".xltx", ".xltm",
        ".ppt", ".pptx", ".pptm", ".pps", ".ppsx", ".ppsm", ".pot", ".potx", ".potm",
    }:
        for name in ("~$" + path.name, "~$" + path.name[2:]):
            if os.path.lexists(path.with_name(name)):
                raise WorkspaceError(f"Office owner marker for {path.name}")


def _windows_exclusive(path: Path) -> BinaryIO:
    from ctypes import wintypes
    import msvcrt

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    create = kernel.CreateFileW
    create.argtypes = (
        wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
        wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE,
    )
    create.restype = wintypes.HANDLE
    close = kernel.CloseHandle
    close.argtypes = (wintypes.HANDLE,)
    close.restype = wintypes.BOOL
    handle = create(str(path), 0xC0000000, 0, None, 3, 0x00200080, None)
    if handle == ctypes.c_void_p(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        fd = msvcrt.open_osfhandle(handle, os.O_RDWR | os.O_BINARY)
    except BaseException:
        close(handle)
        raise
    return os.fdopen(fd, "r+b")


@contextlib.contextmanager
def exclusive(path: Path):
    """Open an existing file without sharing on Windows, or use flock on POSIX."""
    if os.name == "nt":
        with _windows_exclusive(path) as stream:
            assert_same_entry(path, stream)
            yield stream
        return

    import fcntl

    fd = os.open(path, os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "r+b") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        assert_same_entry(path, stream)
        yield stream


def assert_same_entry(path: Path, stream: BinaryIO) -> None:
    handle_info = os.fstat(stream.fileno())
    if (
        not stat.S_ISREG(handle_info.st_mode)
        or handle_info.st_nlink != 1
        or getattr(handle_info, "st_file_attributes", 0) & 1024
    ):
        raise WorkspaceError(f"Expected a regular, single-link file: {path.name}")
    if os.name != "nt" and not os.path.samestat(path.lstat(), handle_info):
        raise WorkspaceError(f"Path changed while open: {path.name}")


def fingerprint(stream: BinaryIO) -> dict:
    stream.seek(0)
    before = os.fstat(stream.fileno())
    digest = hashlib.file_digest(stream, "sha256").hexdigest()
    after = os.fstat(stream.fileno())
    stream.seek(0)
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise WorkspaceError("File changed while being fingerprinted")
    return {"sha256": digest, "bytes": after.st_size}


def file_version(path: Path) -> dict | None:
    try:
        with path.open("rb") as stream:
            assert_same_entry(path, stream)
            return fingerprint(stream)
    except FileNotFoundError:
        return None


def copy_new(source: BinaryIO, destination: Path) -> dict:
    expected = fingerprint(source)
    with destination.open("xb") as out:
        shutil.copyfileobj(source, out)
        out.flush()
        os.fsync(out.fileno())
    actual = file_version(destination)
    if actual != expected or fingerprint(source) != expected:
        raise WorkspaceError("Snapshot verification failed")
    return expected


def write_content(source: Path, target: BinaryIO) -> None:
    target.seek(0)
    with source.open("rb") as stream:
        shutil.copyfileobj(stream, target)
    target.truncate()
    target.flush()
    os.fsync(target.fileno())
