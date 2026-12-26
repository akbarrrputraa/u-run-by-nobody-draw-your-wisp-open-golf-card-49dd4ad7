"""Draw a Wisp Open golf card (1024x1024 PNG) with no dependencies.

A cream clubhouse scorecard on a dawn-green links: the golfer's name,
the ten holes solved, and the byte count of each program, with bytes
treated as strokes. Rendered at 2x and box-downsampled for smooth edges,
then encoded as PNG by hand so it runs anywhere Python 3 does.
"""

import math
import os
import struct
import zlib

SS = 2
W = H = 1024
GOLFER = "LUCKY-QUASAR-13"
HOLES = [
    (1, "SUM", 84), (2, "FIZZ", 141), (3, "LETTERS", 132),
    (4, "SAY", 148), (5, "ROMAN", 181), (6, "SPIRAL", 171),
    (7, "LIFE", 228), (8, "FACTORS", 176), (9, "MAZE", 196),
    (10, "CALC", 189),
]
PAR = 3540

# 5x7 bitmap glyphs, rows top to bottom, '#' = ink.
FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "D": ["###..", "#..#.", "#...#", "#...#", "#...#", "#..#.", "###.."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "J": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "X": ["#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "0": [".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "3": ["#####", "...#.", "..#..", "...#.", "....#", "#...#", ".###."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."],
    "-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    ",": [".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    "/": ["....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."],
    " ": ["....."] * 7,
}


class Canvas:
    def __init__(self):
        self.w, self.h = W * SS, H * SS
        self.px = bytearray(self.w * self.h * 3)

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def rect(self, x, y, w, h, color):
        x, y, w, h = [int(round(v * SS)) for v in (x, y, w, h)]
        row = bytes(color) * max(w, 0)
        for yy in range(max(y, 0), min(y + h, self.h)):
            i = (yy * self.w + max(x, 0)) * 3
            self.px[i:i + len(row)] = row

    def ellipse(self, cx, cy, rx, ry, color):
        for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            t = ((yy / SS - cy) / ry) ** 2
            if t >= 1:
                continue
            half = rx * math.sqrt(1 - t)
            self.rect(cx - half, yy / SS, half * 2, 1 / SS + 0.01, color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def rrect(self, x, y, w, h, r, color):
        self.rect(x + r, y, w - 2 * r, h, color)
        self.rect(x, y + r, w, h - 2 * r, color)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.circle(cx, cy, r, color)

    def line(self, x1, y1, x2, y2, width, color):
        steps = int(max(abs(x2 - x1), abs(y2 - y1)) * SS) + 1
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                        width / 2, color)

    def poly(self, pts, color):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
            y = yy / SS
            xs = []
            for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for a, b in zip(xs[::2], xs[1::2]):
                self.rect(a, y, b - a, 1 / SS + 0.01, color)

    def text_w(self, s, size, tracking=0.16):
        unit = size / 7
        return len(s) * unit * (5 + tracking * 5) - unit * tracking * 5

    def text(self, s, x, y, size, color, align="left", tracking=0.16):
        unit = size / 7
        if align == "center":
            x -= self.text_w(s, size, tracking) / 2
        elif align == "right":
            x -= self.text_w(s, size, tracking)
        for ch in s.upper():
            glyph = FONT.get(ch, FONT[" "])
            for gy, row in enumerate(glyph):
                run = 0
                for gx in range(6):
                    ink = gx < 5 and row[gx] == "#"
                    if ink:
                        run += 1
                    elif run:
                        self.rect(x + (gx - run) * unit, y + gy * unit,
                                  run * unit + 0.4, unit + 0.4, color)
                        run = 0
            x += unit * (5 + tracking * 5)
        return x

    def png_bytes(self):
        raw = bytearray()
        for y in range(H):
            raw.append(0)
            for x in range(W):
                acc = [0, 0, 0]
                for dy in range(SS):
                    base = ((y * SS + dy) * self.w + x * SS) * 3
                    for dx in range(SS):
                        i = base + dx * 3
                        acc[0] += self.px[i]
                        acc[1] += self.px[i + 1]
                        acc[2] += self.px[i + 2]
                raw += bytes(v // (SS * SS) for v in acc)

        def chunk(tag, data):
            body = tag + data
            return (struct.pack(">I", len(data)) + body
                    + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

        ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
                + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
                + chunk(b"IEND", b""))


CREAM = (250, 244, 224)
INK = (16, 52, 40)
GOLD = (232, 184, 75)
RED = (205, 64, 52)
MINT = (168, 224, 188)


def draw():
    c = Canvas()
    # Dawn-green gradient sky over the links.
    for y in range(H):
        t = y / H
        col = (int(9 + 18 * t), int(56 + 52 * t), int(42 + 30 * t))
        c.rect(0, y, W, 1.01, col)
    # Low sun and rolling fairways.
    c.circle(934, 104, 46, (244, 205, 105))
    for sx, sy in ((210, 66), (806, 52), (872, 196), (150, 196), (760, 120)):
        c.circle(sx, sy, 4, (220, 240, 215))
    c.ellipse(180, 1080, 720, 300, (22, 110, 72))
    c.ellipse(900, 1120, 640, 300, (28, 128, 80))
    c.ellipse(512, 1150, 760, 260, (34, 146, 88))
    # Flagstick on the green, bottom left, clear of the footer text.
    c.ellipse(128, 964, 112, 28, (120, 205, 140))
    c.line(128, 964, 128, 862, 5, CREAM)
    c.poly([(128, 862), (186, 877), (128, 894)], RED)
    c.circle(96, 970, 9, (255, 255, 255))
    # The wisp: a small white ghost drifting over the card.
    wx, wy = 96, 118
    c.circle(wx, wy, 34, (252, 252, 246))
    c.rect(wx - 34, wy, 68, 38, (252, 252, 246))
    for i in range(4):
        c.poly([(wx - 34 + i * 17, wy + 38), (wx - 25 + i * 17, wy + 54),
                (wx - 17 + i * 17, wy + 38)], (252, 252, 246))
    c.ellipse(wx - 13, wy - 3, 5, 8, INK)
    c.ellipse(wx + 13, wy - 3, 5, 8, INK)
    c.ellipse(wx, wy + 14, 6, 4, (240, 160, 150))

    # Header.
    c.text("THE WISP OPEN", 512, 56, 66, CREAM, "center", 0.08)
    c.rect(332, 140, 360, 4, GOLD)
    c.text("OFFICIAL GOLF CARD", 512, 158, 29, GOLD, "center", 0.40)
    c.text("GOLFER", 512, 212, 24, MINT, "center", 0.5)
    c.text(GOLFER, 512, 240, 52, (255, 255, 255), "center", 0.08)

    # The scorecard.
    c.rrect(64, 322, 896, 512, 26, (10, 40, 30))
    c.rrect(56, 314, 896, 512, 26, CREAM)
    c.text("HOLE", 104, 344, 26, (120, 110, 80), tracking=0.3)
    c.text("BYTES", 452, 344, 26, (120, 110, 80), "right", 0.3)
    c.text("HOLE", 584, 344, 26, (120, 110, 80), tracking=0.3)
    c.text("BYTES", 912, 344, 26, (120, 110, 80), "right", 0.3)
    c.rect(96, 384, 816, 3, GOLD)
    c.rect(508, 396, 3, 330, (226, 216, 188))

    for i, (num, name, size) in enumerate(HOLES):
        col, row = divmod(i, 5)
        x = 104 + col * 480
        y = 404 + row * 66
        if row % 2 == 0:
            c.rrect(x - 14, y - 8, 372, 58, 10, (244, 236, 210))
        c.circle(x + 20, y + 21, 21, INK)
        c.text(str(num), x + 20, y + 9, 25, CREAM, "center", 0)
        c.text(name, x + 56, y + 7, 30, INK, tracking=0.04)
        c.text(str(size), x + 348, y, 44, (150, 44, 36), "right", 0.02)

    total = sum(h[2] for h in HOLES)
    c.rrect(96, 742, 816, 60, 12, INK)
    c.text("TOTAL", 128, 758, 30, GOLD, tracking=0.3)
    c.text(f"{total:,} BYTES", 880, 752, 42, CREAM, "right", 0.04)

    # Footer lines under the card, kept clear of the flagstick.
    c.text(f"{PAR - total:,} UNDER PAR", 560, 856, 38, GOLD, "center", 0.10)
    c.text("BYTES ARE STROKES - FEWER WINS", 560, 912, 25, CREAM,
           "center", 0.14)
    c.text("TEN HOLES SOLVED IN WISP", 560, 952, 21, MINT, "center", 0.30)
    return c.png_bytes()


def main():
    out_dir = "/output" if os.path.isdir("/output") else "output"
    os.makedirs(out_dir, exist_ok=True)
    data = draw()
    with open(os.path.join(out_dir, "entry.png"), "wb") as fh:
        fh.write(data)
    print(f"wrote {len(data)} bytes")


if __name__ == "__main__":
    main()
