"""Save every pose to one PNG, on a light and a dark background."""
import struct
import sys
import zlib

from sprites import PALETTE, SIZE, WIDTH, frames

SCALE = 7


def rgb(color):
    return bytes.fromhex(color[1:])


def main(path):
    poses = frames()
    grids = [poses["sit"][0], poses["walk"][0], poses["walk"][2],
             poses["lick"][1], poses["yawn"][0], poses["sleep"][1],
             poses["wrap"][0], poses["stretch"][0], poses["wiggle"][0], poses["wiggle"][1],
             poses["wash"][0], poses["wash"][1], poses["wash"][2]]
    rows = (len(grids) + 2) // 3
    cell_w, cell = (WIDTH + 4) * SCALE, (SIZE + 4) * SCALE
    width, height = cell_w * 3, cell * rows * 2
    image = [bytearray() for _ in range(height)]
    for y in range(height):
        background = rgb("#eef1f4") if y < cell * rows else rgb("#1b1e24")
        image[y] = bytearray(background * width)
    for band in (0, rows):
        for i, grid in enumerate(grids):
            ox = (i % 3) * cell_w + 2 * SCALE
            oy = (band + i // 3) * cell + 2 * SCALE
            for y, row in enumerate(grid):
                for x, key in enumerate(row):
                    if key == ".":
                        continue
                    for j in range(SCALE):
                        start = (ox + x * SCALE) * 3
                        image[oy + y * SCALE + j][start:start + SCALE * 3] = rgb(PALETTE[key]) * SCALE

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    raw = b"".join(b"\x00" + bytes(row) for row in image)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n"
                + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw))
                + chunk(b"IEND", b""))
    print(path)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "preview.png")
