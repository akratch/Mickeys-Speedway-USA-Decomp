#!/usr/bin/env python3
"""Content digests that pin the inputs and tools of a proof."""
import hashlib
import json
import os
import stat
import time
from pathlib import Path


def loaded_implementations(paths):
    """Pin proof implementation files at module load for subsequent drift checks."""
    return {name: (Path(path), hashlib.sha256(Path(path).read_bytes()).hexdigest())
            for name, path in paths}

MAX_ARTIFACT_BYTES = 128 * 1024 * 1024

def owned_bytes(root: Path, relative: str, *, limit: int = MAX_ARTIFACT_BYTES,
                deadline: float | None = None) -> bytes:
    """Read only regular files below an owned directory, without following links."""
    parts = relative.split("/")
    if any(p in ("", ".", "..") for p in parts) or relative.startswith("/"):
        raise ValueError("unsafe artifact path")
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for part in parts[:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = child
        file_fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
        with os.fdopen(file_fd, "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise ValueError("artifact is not a regular file")
            if os.fstat(stream.fileno()).st_size > limit:
                raise ValueError("artifact exceeds byte cap")
            chunks, size = [], 0
            while True:
                if deadline is not None and time.monotonic() >= deadline:
                    raise TimeoutError("read deadline reached")
                chunk = stream.read(min(1024 * 1024, limit - size + 1))
                if not chunk:
                    return b"".join(chunks)
                size += len(chunk)
                if size > limit:
                    raise ValueError("artifact exceeds byte cap")
                chunks.append(chunk)
    finally:
        os.close(fd)

def digest(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

def file_digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def tree_digest(root: Path, *, source_only: bool = False) -> str:
    """Hash actual files, including dirty source, without build/cache churn."""
    excluded = {".git", ".venv", "__pycache__", ".pytest_cache", "build", "nonmatchings", "test"}
    rows = []
    for directory, dirs, names in os.walk(root, followlinks=True):
        dirs[:] = sorted(d for d in dirs if d not in excluded)
        for name in sorted(names):
            path = Path(directory) / name
            if source_only and path.suffix not in {".py", ".toml", ".inc", ".h", ".c", ".txt", ".sh"}:
                continue
            if path.is_file() and not name.startswith("debug_"):
                rows.append((path.relative_to(root).as_posix(), file_digest(path)))
    if not rows:
        raise ValueError(f"no tool identity inputs under {root}")
    return digest(rows)
