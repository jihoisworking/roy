"""Make app icons from Roy's face: roy.ico, plus PNGs for a macOS iconset."""
import struct
import sys
import zlib
from pathlib import Path

from sprites import PALETTE, frames

FACE = 24  # art pixels square, cut around the head of the sitting pose


def face():
    grid = frames()["sit"][0]
    # the head is centred at column 22 of the frame; ears start near row 3
    return [[grid[y][x] if y < 22 else "." for x in range(10, 10 + FACE)]
            for y in range(1, 1 + FACE)]


def png(size):
    art = face()
    rows = bytearray()
    for y in range(size):
        rows.append(0)
        for x in range(size):
            key = art[y * FACE // size][x * FACE // size]
            rows += b"\0\0\0\0" if key == "." else bytes.fromhex(PALETTE[key][1:]) + b"\xff"

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(rows)))
            + chunk(b"IEND", b""))


def ico(sizes=(16, 24, 32, 48, 64, 128, 256)):
    images = [png(size) for size in sizes]
    offset = 6 + 16 * len(images)
    entries = b""
    for size, image in zip(sizes, images):
        entries += struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(image), offset)
        offset += len(image)
    return struct.pack("<HHH", 0, 1, len(images)) + entries + b"".join(images)


def main(out):
    out.mkdir(parents=True, exist_ok=True)
    (out / "roy.ico").write_bytes(ico())
    iconset = out / "roy.iconset"
    iconset.mkdir(exist_ok=True)
    for size in (16, 32, 128, 256, 512):
        (iconset / f"icon_{size}x{size}.png").write_bytes(png(size))
        (iconset / f"icon_{size}x{size}@2x.png").write_bytes(png(size * 2))


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "build"))
