#!/usr/bin/env python3
"""Validate and compare two EDK II dmpstore SocketIioConfig records."""

import argparse
import hashlib
from pathlib import Path
import struct
import sys
import uuid
import zlib

NAME = "SocketIioConfig"
GUID = uuid.UUID("dd84017e-7f52-48f9-b16e-50ed9e0dbe27")
ATTRS = 0x03
SIZE = 0x9C0
OFFSET = 0x34


def parse_dump(raw):
    encoded_name = (NAME + "\0").encode("utf-16le")
    if len(raw) != 8 + len(encoded_name) + 16 + 4 + SIZE + 4:
        raise ValueError("expected one 2560-byte EDK II record")
    name_size, data_size = struct.unpack_from("<II", raw)
    if name_size != len(encoded_name) or data_size != SIZE:
        raise ValueError("unexpected name or payload length")
    if raw[8:8 + name_size] != encoded_name:
        raise ValueError("unexpected variable name")
    guid_offset = 8 + name_size
    if uuid.UUID(bytes_le=raw[guid_offset:guid_offset + 16]) != GUID:
        raise ValueError("unexpected variable GUID")
    attrs = struct.unpack_from("<I", raw, guid_offset + 16)[0]
    if attrs != ATTRS:
        raise ValueError(f"expected attributes 0x03, got {attrs:#04x}")
    crc = struct.unpack_from("<I", raw, len(raw) - 4)[0]
    if zlib.crc32(raw[:-4]) != crc:
        raise ValueError("record CRC-32 verification failed")
    return raw[guid_offset + 20:-4]


def read_dump(path):
    raw = path.read_bytes()
    try:
        payload = parse_dump(raw)
    except ValueError as error:
        raise ValueError(f"{path.name}: {error}") from error
    print(f"{path.name}: SHA-256 {hashlib.sha256(raw).hexdigest()}")
    print(f"  {NAME} {GUID}, attributes 0x{ATTRS:02x}, 0x{SIZE:x} payload bytes")
    print(f"  IOU0..IOU2 (0x32..0x34): {payload[0x32:0x35].hex(' ')}")
    return payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--expect", type=lambda value: int(value, 0),
                        choices=(0x00,), metavar="0x00",
                        help="require exactly one changed payload byte, 0xff -> 0x00 at 0x34")
    args = parser.parse_args()

    try:
        reference = read_dump(args.reference)
        candidate = read_dump(args.candidate)
        if args.expect is None:
            if reference != candidate:
                raise ValueError("payloads differ")
            print("Verified identical payloads and metadata.")
        else:
            expected = reference[:OFFSET] + bytes([args.expect]) + reference[OFFSET + 1:]
            if reference[OFFSET] != 0xFF or candidate != expected:
                raise ValueError("expected only offset 0x34 to change from 0xff to 0x00")
            print("Verified exactly one changed payload byte: 0x34 (0xff -> 0x00).")
    except (OSError, ValueError) as error:
        print(f"Verification failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
