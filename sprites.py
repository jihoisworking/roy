"""Roy's pixel art, built from simple shapes so poses stay consistent."""

SIZE = 32  # frame height, and the width the upright poses are drawn in
WIDTH = 44  # frame width: room for the big stretch

PALETTE = {
    "K": "#161a22",  # outline
    "G": "#464f5f",  # blue-grey coat
    "D": "#363e4c",  # shade
    "S": "#808da3",  # silver tips
    "E": "#9be366",  # green eye
    "P": "#10131a",  # pupil
    "W": "#f2f6fa",  # eye glint
    "N": "#c8909c",  # inner ear, tongue
    "B": "#08090c",  # nose
    "Z": "#929fb3",  # sleeping z
}


def blank():
    return [["."] * WIDTH for _ in range(SIZE)]


def ellipse(cx, cy, rx, ry):
    return {(x, y) for y in range(SIZE) for x in range(WIDTH)
            if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1}


def triangle(a, b, c):
    def side(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    cells = set()
    for y in range(SIZE):
        for x in range(WIDTH):
            point = (x + 0.5, y + 0.5)
            signs = [side(a, b, point), side(b, c, point), side(c, a, point)]
            if all(s >= 0 for s in signs) or all(s <= 0 for s in signs):
                cells.add((x, y))
    return cells


def stroke(points, radius):
    """A thick line through the points, used for tails."""
    cells = set()
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        for i in range(25):
            t = i / 24
            cells |= ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, radius, radius)
    return cells


def rect(x, y, w, h):
    return {(i, j) for i in range(x, x + w) for j in range(y, y + h)
            if 0 <= i < WIDTH and 0 <= j < SIZE}


def part(grid, cells, color="G", tips=True):
    """Paint one body part with its own outline and a silver top edge."""
    for x, y in cells:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if (nx, ny) not in cells and 0 <= nx < WIDTH and 0 <= ny < SIZE:
                grid[ny][nx] = "K"
    for x, y in cells:
        top = (x, y - 1) not in cells
        grid[y][x] = "S" if tips and top else color


def dots(grid, color, *points):
    for x, y in points:
        grid[y][x] = color


def head(grid, cx, cy):
    ears = (triangle((cx - 9, cy - 10), (cx - 8, cy - 1), (cx - 2, cy - 5))
            | triangle((cx + 9, cy - 10), (cx + 8, cy - 1), (cx + 2, cy - 5)))
    part(grid, ears | ellipse(cx, cy, 9, 7))
    for dx in (-7, -6, 5, 6):
        dots(grid, "N", (cx + dx, cy - 6), (cx + dx, cy - 5))


def big_eye(g, left, top):
    """A round 5x5 green eye with a dark pupil and a glint."""
    for y in range(5):
        for x in range(5):
            if not (x in (0, 4) and y in (0, 4)):
                dots(g, "E", (left + x, top + y))
    for y in (1, 2, 3):
        dots(g, "P", (left + 1, top + y), (left + 2, top + y), (left + 3, top + y))
    dots(g, "W", (left + 1, top + 1))


def whiskers(g, cx, cy):
    """Two black whiskers on each cheek; the part past the canvas is dropped."""
    upper = [(6, 2), (7, 2), (8, 2), (9, 1), (10, 1), (11, 1)]
    lower = [(6, 4), (7, 4), (8, 4), (9, 5), (10, 5), (11, 5)]
    for dx, dy in upper + lower:
        for x in (cx - dx - 1, cx + dx):
            if 0 <= x < WIDTH and 0 <= cy + dy < SIZE:
                dots(g, "B", (x, cy + dy))


def front_face(grid, cx, cy, eyes="open", mouth="closed"):
    for left in (cx - 7, cx + 2):
        if eyes == "open":
            big_eye(grid, left, cy - 3)
        else:  # happy or sleeping: a curved line
            dots(grid, "P", (left, cy), (left + 1, cy + 1), (left + 2, cy + 1), (left + 3, cy + 1), (left + 4, cy))
    dots(grid, "B", (cx - 1, cy + 2), (cx, cy + 2))
    if mouth == "yawn":
        for x in (cx - 2, cx - 1, cx, cx + 1):
            dots(grid, "P", (x, cy + 4), (x, cy + 5))
        dots(grid, "N", (cx - 1, cy + 5), (cx, cy + 5))
    else:
        dots(grid, "K", (cx - 2, cy + 4), (cx - 1, cy + 3), (cx, cy + 3), (cx + 1, cy + 4))


def sit(eyes="open", mouth="closed", paw_up=False, bob=0):
    """Front view. paw_up leaves one paw off the floor; bob lowers the head."""
    g = blank()
    part(g, stroke([(21, 29), (27, 28), (28.5, 22)], 1.8), "D")
    part(g, ellipse(16, 24, 8, 7.5))
    part(g, ellipse(12.5, 29.5, 3, 2))
    if not paw_up:
        part(g, ellipse(19.5, 29.5, 3, 2))
    head(g, 16, 13 + bob)
    front_face(g, 16, 13 + bob, eyes, mouth)
    whiskers(g, 16, 13 + bob)
    return g


def lick(step):
    """Paw held to the mouth, tongue going in and out."""
    g = sit(eyes="closed", paw_up=True, bob=step)
    part(g, stroke([(22, 27), (19, 22)], 1.9) | ellipse(17.5, 21, 3, 2.5))
    tongue = [(15, 18), (16, 18)] if step == 0 else [(15, 18), (16, 18), (15, 19), (16, 19), (16, 20)]
    dots(g, "N", *tongue)
    return g


def wash(step):
    """The same paw rubbing from behind the ear down to the cheek."""
    g = sit(eyes="closed", paw_up=True, bob=(0, 1, 1)[step])
    x, y = ((23, 9), (22, 13.5), (20.5, 18))[step]
    part(g, stroke([(22, 26), (28, 22), (x + 1, y + 1)], 1.6) | ellipse(x, y, 3.2, 2.7))
    return g


def wrap():
    """Sitting with the tail curled round in front of the paws."""
    g = blank()
    part(g, ellipse(16, 24, 8, 7.5))
    part(g, ellipse(12.5, 28, 3, 2))
    part(g, ellipse(19.5, 28, 3, 2))
    head(g, 16, 13)
    front_face(g, 16, 13)
    whiskers(g, 16, 13)
    part(g, stroke([(22.5, 25), (24.5, 28.5), (21, 30.3), (11, 30.3), (9, 29)], 1.7), "D")
    return g


def stretch():
    """Side view: rump high, chest low, front paws reaching far, head in profile."""
    g = blank()
    part(g, stroke([(7, 9), (3.5, 6), (3.5, 3), (6, 1.5)], 1.5), "D")        # tail
    part(g, stroke([(13, 15), (15.5, 23), (16, 30)], 1.8), "D", tips=False)  # far hind leg
    part(g, stroke([(25, 24), (34, 26), (41, 27)], 1.5), "D", tips=False)    # far front leg
    part(g, ellipse(10.5, 13, 7, 7.5) | stroke([(12, 13), (18, 21), (24, 24.5)], 4.4))
    part(g, stroke([(8.5, 16), (8, 23), (10, 30)], 2.2) | ellipse(11.5, 30.3, 2.8, 1.6))
    part(g, stroke([(23, 26), (31, 28.5), (40, 30)], 1.7) | ellipse(40.5, 29.8, 2.6, 1.8))
    ears = triangle((22, 16), (23.5, 8), (28, 13.5)) | triangle((28, 13.5), (32.5, 9.5), (31.5, 17))
    part(g, ears | ellipse(27.5, 18.5, 6, 5.8) | ellipse(32, 20.5, 3, 2.6))
    dots(g, "N", (24, 11), (24, 12), (24, 13), (25, 12), (25, 13), (31, 12), (31, 13))
    dots(g, "B", (28, 17), (29, 18), (30, 18), (31, 17))          # closed eye
    dots(g, "B", (33, 19), (34, 19), (34, 20))                    # nose
    dots(g, "B", (31, 22), (32, 22), (33, 21))                    # mouth
    dots(g, "B", (35, 21), (36, 21), (37, 20), (35, 23), (36, 24), (37, 24))  # whiskers
    return g


def dangle(sway):
    """Held up in the air: long body, legs and tail hanging."""
    g = blank()
    part(g, stroke([(18, 26), (22 - sway, 28), (21 - 2 * sway, 31)], 1.5), "D")
    part(g, stroke([(13.5, 25), (12.5 + sway, 30)], 1.8), "D", tips=False)
    part(g, stroke([(18.5, 25), (19.5 + sway, 30)], 1.8), "D", tips=False)
    part(g, ellipse(16, 22, 6, 7.5))
    head(g, 16, 11)
    front_face(g, 16, 11)
    whiskers(g, 16, 11)
    part(g, stroke([(11.5, 19), (11 + sway, 24)], 1.7))
    part(g, stroke([(20.5, 19), (21 + sway, 24)], 1.7))
    return g


def wiggle(shift):
    """Crouched and aiming, rump up and swinging before a jump."""
    g = blank()
    part(g, stroke([(6 + shift, 18), (2 + shift, 13), (2.5 + 2 * shift, 7)], 1.7), "D")
    part(g, stroke([(13 + shift, 23), (15, 30)], 1.8), "D", tips=False)
    part(g, ellipse(10 + shift, 20.5 - shift * 0.5, 7.5, 7))
    part(g, stroke([(13 + shift, 22), (20, 26)], 4))
    part(g, stroke([(8 + shift, 23), (7, 28.5), (11, 30.3)], 2.0))
    head(g, 23, 21)
    front_face(g, 23, 21)
    whiskers(g, 23, 21)
    part(g, ellipse(20, 30, 2.8, 1.8))
    part(g, ellipse(27, 30, 2.8, 1.8))
    return g


def walk(step):
    """Side view facing right."""
    g = blank()
    sway = 1 if step in (1, 3) else 0
    part(g, stroke([(6, 21), (2.5, 17), (3 + sway, 10)], 1.8), "D")
    offsets = [(2, -1, -2, 1), (0, 0, 0, 0), (-2, 1, 2, -1), (0, 0, 0, 0)][step]
    for x, off, color in zip((8, 11, 18, 21), offsets, "DGDG"):
        part(g, stroke([(x + 0.5, 23), (x + 0.5 + off, 29.5)], 1.6), color, tips=False)
    part(g, ellipse(14, 21.5, 10, 6))
    head(g, 21, 15)
    for left in (15, 22):
        big_eye(g, left, 12)
    dots(g, "B", (21, 17), (22, 17))
    dots(g, "K", (21, 19), (22, 19))
    whiskers(g, 22, 15)
    return g


def sleep(breath):
    g = blank()
    part(g, ellipse(18, 24.5 - breath * 0.5, 12, 6.5 + breath * 0.5))
    head(g, 11, 23)
    front_face(g, 11, 23, eyes="closed")
    whiskers(g, 11, 23)
    part(g, stroke([(28, 25), (27, 29.5), (17, 30)], 1.6), "D")
    z = [(22, 9), (23, 9), (24, 9), (23, 10), (22, 11), (23, 11), (24, 11)]
    big = [(26, 2), (27, 2), (28, 2), (29, 2), (28, 3), (27, 4), (26, 5), (27, 5), (28, 5), (29, 5)]
    dots(g, "Z", *(z if breath == 0 else z + big))
    return g


def centered(grid):
    """Move an upright pose from the left of the frame to the middle."""
    pad = (WIDTH - SIZE) // 2
    return [["."] * pad + row[:WIDTH - pad] for row in grid]


def runs(grid):
    """(x, y, length, color key) for each same-colored stretch of a row."""
    found = []
    for y, row in enumerate(grid):
        start = 0
        for x in range(1, len(row) + 1):
            if x == len(row) or row[x] != row[start]:
                if row[start] != ".":
                    found.append((start, y, x - start, row[start]))
                start = x
    return found


def frames():
    return {
        "sit": [centered(g) for g in [sit()]],
        "wrap": [centered(wrap())],
        "stretch": [stretch()],
        "wiggle": [centered(wiggle(0)), centered(wiggle(2))],
        "purr": [centered(sit(eyes="closed"))],
        "dangle": [centered(dangle(0)), centered(dangle(1))],
        "walk": [centered(walk(i)) for i in range(4)],
        "lick": [centered(lick(i)) for i in range(2)],
        "wash": [centered(wash(i)) for i in range(3)],
        "yawn": [centered(g) for g in [sit(eyes="closed", mouth="yawn")]],
        "sleep": [centered(g) for g in [sleep(0), sleep(1)]],
    }
