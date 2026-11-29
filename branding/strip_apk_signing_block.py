#!/usr/bin/env python3
"""Remove APK v2/v3 signing block so apksigner can create a fresh v1+v2 signature.

The script only removes the APK Signature Scheme signing block between the ZIP
central directory and payload. It preserves the ZIP entries byte-for-byte and
updates the end-of-central-directory offset. It refuses ZIP64 or malformed APKs.
"""
from pathlib import Path
import struct
import sys
import zipfile

APK_MAGIC = b"APK Sig Block 42"
EOCD_MAGIC = b"PK\x05\x06"


def main(source: Path, destination: Path) -> None:
    data = source.read_bytes()
    # EOCD must be within the final 65,557 bytes (22-byte record + max comment).
    search_from = max(0, len(data) - (22 + 0xFFFF))
    eocd = data.rfind(EOCD_MAGIC, search_from)
    if eocd < 0 or eocd + 22 > len(data):
        raise SystemExit("APK ZIP EOCD not found")
    comment_length = struct.unpack_from("<H", data, eocd + 20)[0]
    if eocd + 22 + comment_length != len(data):
        raise SystemExit("Malformed ZIP EOCD/comment length")

    cd_offset = struct.unpack_from("<I", data, eocd + 16)[0]
    if cd_offset == 0xFFFFFFFF or eocd >= 0xFFFFFFFF:
        raise SystemExit("ZIP64 APK is not supported by this safety check")

    # Already unsigned: copy exactly as-is; a later apksigner step will sign it.
    if cd_offset >= 24 and data[cd_offset - 16:cd_offset] != APK_MAGIC:
        destination.write_bytes(data)
        print("No APK v2/v3 signing block found; copied unsigned input")
        return

    if cd_offset < 24 or data[cd_offset - 16:cd_offset] != APK_MAGIC:
        raise SystemExit("APK signing-block magic is missing or inconsistent")
    size = struct.unpack_from("<Q", data, cd_offset - 24)[0]
    block_start = cd_offset - size - 8
    if size < 24 or block_start < 0:
        raise SystemExit("Invalid APK signing-block size")
    leading_size = struct.unpack_from("<Q", data, block_start)[0]
    if leading_size != size:
        raise SystemExit("APK signing-block size fields do not match")
    block_length = size + 8
    new_eocd = eocd - block_length
    if new_eocd < block_start:
        raise SystemExit("APK signing-block overlaps ZIP data")

    stripped = bytearray(data[:block_start] + data[cd_offset:])
    struct.pack_into("<I", stripped, new_eocd + 16, cd_offset - block_length)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(stripped)

    # Structural validation before handing the APK to apksigner.
    with zipfile.ZipFile(destination) as archive:
        bad = archive.testzip()
        if bad is not None:
            raise SystemExit(f"ZIP CRC validation failed: {bad}")
        if "AndroidManifest.xml" not in archive.namelist():
            raise SystemExit("APK has no AndroidManifest.xml")
    print(f"Removed {block_length} bytes of existing APK signing block; ZIP entries remain valid")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: strip_apk_signing_block.py INPUT.apk OUTPUT.apk")
    main(Path(sys.argv[1]), Path(sys.argv[2]))
