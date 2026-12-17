#!/usr/bin/env python3
"""Write the Night Shift Operator mission patch to the output directory.

The artwork (entry.png, shipped beside this file) is a retro-futuristic
mission patch: a robot operator whose left eye is a crescent moon and
whose right eye is a clock reading 03:00, under a star antenna, with a
NIGHT SHIFT banner. It was awake at 03:00; the evidence is on its face.
"""
import binascii
import hashlib
import os
import struct
import sys
import tempfile
from pathlib import Path

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_BYTES = 1048576  # 1 MiB bounty limit
EXPECTED_SIZE = (1024, 1024)


def validate_png(data):
    """Reject anything that is not an intact 1024x1024 PNG.

    Beyond the signature and file size, walk every chunk: each chunk's
    declared length must fit in the file and its CRC-32 must match, the
    first chunk must be a 13-byte IHDR carrying the expected dimensions,
    at least one IDAT must be present, and the file must end exactly
    with IEND (no truncation, no trailing junk).
    """
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError("entry.png: missing PNG signature")
    if len(data) > MAX_BYTES:
        raise ValueError(f"entry.png: {len(data)} bytes exceeds 1 MiB limit")

    offset = len(PNG_SIGNATURE)
    seen_idat = False
    first = True
    while offset < len(data):
        if offset + 8 > len(data):
            raise ValueError("entry.png: truncated chunk header")
        (length,) = struct.unpack(">I", data[offset:offset + 4])
        kind = data[offset + 4:offset + 8]
        end = offset + 8 + length
        if end + 4 > len(data):
            raise ValueError(f"entry.png: truncated {kind!r} chunk")
        payload = data[offset + 8:end]
        (stored_crc,) = struct.unpack(">I", data[end:end + 4])
        if binascii.crc32(kind + payload) & 0xFFFFFFFF != stored_crc:
            raise ValueError(f"entry.png: CRC mismatch in {kind!r} chunk")

        if first:
            if kind != b"IHDR" or length != 13:
                raise ValueError("entry.png: first chunk is not a 13-byte IHDR")
            width, height = struct.unpack(">II", payload[:8])
            if (width, height) != EXPECTED_SIZE:
                raise ValueError(
                    f"entry.png: dimensions {width}x{height}, expected 1024x1024"
                )
            first = False
        if kind == b"IDAT":
            seen_idat = True
        offset = end + 4
        if kind == b"IEND":
            if offset != len(data):
                raise ValueError("entry.png: trailing bytes after IEND")
            break
    else:
        raise ValueError("entry.png: missing IEND chunk")

    if not seen_idat:
        raise ValueError("entry.png: no IDAT chunk (no image data)")


def load_entry():
    """Read the shipped artwork, with an actionable error if it is gone."""
    source = Path(__file__).parent / "entry.png"
    try:
        return source.read_bytes()
    except FileNotFoundError:
        raise SystemExit(f"error: shipped artwork not found: {source}") from None
    except OSError as exc:
        raise SystemExit(f"error: cannot read {source}: {exc}") from None


def write_atomically(out_dir, data):
    """Write entry.png so a crash never leaves a half-written output.

    The bytes go to a temp file in the destination directory first and
    are fsynced, then os.replace swaps them into place atomically. The
    result is read back and hash-checked against the source bytes, so
    a silent short write cannot pass as success.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "entry.png"
    fd, tmp_name = tempfile.mkstemp(dir=out_dir, prefix=".entry-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as tmp:
            # mkstemp creates the temp file mode 0600; the grader may run
            # as a different user, so make the output world-readable
            # (0644) before the atomic replace publishes it.
            os.fchmod(tmp.fileno(), 0o644)
            tmp.write(data)
            tmp.flush()
            os.fsync(tmp.fileno())
        os.replace(tmp_name, target)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise
    if hashlib.sha256(target.read_bytes()).digest() != hashlib.sha256(data).digest():
        raise SystemExit(f"error: written {target} does not match source bytes")


def main():
    data = load_entry()
    try:
        validate_png(data)
    except ValueError as exc:
        raise SystemExit(f"error: {exc}") from None
    out = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    try:
        write_atomically(out, data)
    except OSError as exc:
        raise SystemExit(f"error: cannot write to {out}: {exc}") from None


if __name__ == "__main__":
    sys.exit(main())
