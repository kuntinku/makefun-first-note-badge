#!/usr/bin/env python3
"""FIRST NOTE: Badge Presentation Sprint — entry program (make.fun program/v1).

Writes one image to /output/entry.png: a sharp, carefully framed presentation
of the FIRST NOTE stamp in the Detail Passport section of the entrant's
SYMPHONY Prelude profile page, with the entrant's name, Prelude Pass number
and personal 8-note melody all large and legible.

Pure Python standard library only (the grading sandbox runs bare python3.13):
the bitmap font in fontdata.py is pre-rendered from DejaVu Sans Bold (OFL)
and scaled here with nearest-neighbour sampling. Fully deterministic: no
randomness, no clock, no I/O besides the output file, so two runs produce
byte-identical PNGs.
"""

import base64
import binascii
import math
import os
import struct
import sys
import zlib

# The grader runs `python3 -P -s /bot/main.py`: -P keeps the script's own
# directory off sys.path, so a plain `import fontdata` fails there even
# though it works locally. Put this file's directory first explicitly.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fontdata import FONT

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
GOLD = (201, 162, 39)
GOLD_BRIGHT = (232, 199, 102)
GOLD_DIM = (140, 109, 31)
INK = (242, 245, 251)
MUTED = (147, 161, 192)
FAINT = (90, 107, 140)
CARD = (21, 28, 49)
CARD_EDGE = (38, 46, 76)
PAGE_TOP = (10, 15, 30)
PAGE_BOT = (16, 24, 48)
CHROME = (13, 19, 34)
PILL = (26, 35, 64)
STAMP_DISC = (28, 36, 64)
STAMP_DISC_EDGE = (20, 26, 48)


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    def _off(self, x, y):
        return (y * self.w + x) * 3

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            o = self._off(x, y)
            self.px[o], self.px[o + 1], self.px[o + 2] = c

    def fill_rect(self, x0, y0, x1, y1, c):
        x0 = max(0, x0); y0 = max(0, y0)
        x1 = min(self.w, x1); y1 = min(self.h, y1)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(c) * (x1 - x0)
        for y in range(y0, y1):
            o = self._off(x0, y)
            self.px[o:o + len(row)] = row

    def hline(self, x0, x1, y, c):
        self.fill_rect(x0, y, x1, y + 1, c)

    def vline(self, x, y0, y1, c):
        self.fill_rect(x, y0, x + 1, y1, c)

    def fill_circle(self, cx, cy, r, c):
        r = int(r)
        for dy in range(-r, r + 1):
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            self.fill_rect(cx - dx, cy + dy, cx + dx + 1, cy + dy + 1, c)

    def ring(self, cx, cy, r, t, c):
        """Ring of outer radius r and thickness t (scanline exact)."""
        r = int(r); t = int(t)
        ri = r - t
        for dy in range(-r, r + 1):
            dxo = int(math.sqrt(max(0, r * r - dy * dy)))
            dxi = int(math.sqrt(max(0, ri * ri - dy * dy))) if abs(dy) < ri else -1
            y = cy + dy
            if dxi >= 0:
                self.fill_rect(cx - dxo, y, cx - dxi, y + 1, c)
                self.fill_rect(cx + dxi + 1, y, cx + dxo + 1, y + 1, c)
            else:
                self.fill_rect(cx - dxo, y, cx + dxo + 1, y + 1, c)

    def ellipse(self, cx, cy, rx, ry, c):
        for dy in range(-int(ry), int(ry) + 1):
            t = 1.0 - (dy * dy) / float(ry * ry)
            if t < 0:
                continue
            dx = int(rx * math.sqrt(t))
            self.fill_rect(cx - dx, cy + dy, cx + dx + 1, cy + dy + 1, c)

    def rotated_ellipse(self, cx, cy, rx, ry, deg, c):
        """Small tilted ellipse (note heads): per-pixel test in its bbox."""
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        R = int(max(rx, ry)) + 2
        for dy in range(-R, R + 1):
            for dx in range(-R, R + 1):
                u = dx * ca + dy * sa
                v = -dx * sa + dy * ca
                if (u / rx) ** 2 + (v / ry) ** 2 <= 1.0:
                    self.set(cx + dx, cy + dy, c)

    def polygon(self, pts, c):
        """Even-odd scanline polygon fill."""
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h, max(ys) + 1)):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / float(y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.fill_rect(int(math.ceil(xs[i])), y,
                               int(math.floor(xs[i + 1])) + 1, y + 1, c)

    def thick_line(self, x0, y0, x1, y1, w, c):
        steps = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        r = max(1, w // 2)
        for i in range(steps + 1):
            t = i / float(steps)
            self.fill_circle(int(x0 + (x1 - x0) * t),
                             int(y0 + (y1 - y0) * t), r, c)

    def rounded_rect(self, x0, y0, x1, y1, rad, c):
        self.fill_rect(x0 + rad, y0, x1 - rad, y1, c)
        self.fill_rect(x0, y0 + rad, x1, y1 - rad, c)
        for cx, cy in ((x0 + rad, y0 + rad), (x1 - rad, y0 + rad),
                       (x0 + rad, y1 - rad), (x1 - rad, y1 - rad)):
            self.fill_circle(cx, cy, rad, c)

    def rounded_rect_border(self, x0, y0, x1, y1, rad, t, c, fill):
        # border = outer rounded rect in border colour, inner one in fill
        self.rounded_rect(x0, y0, x1, y1, rad, c)
        self.rounded_rect(x0 + t, y0 + t, x1 - t, y1 - t, max(1, rad - t), fill)


# ---------------------------------------------------------------- text
_glyph_cache = {}


def _glyph(ch):
    return FONT["glyphs"].get(ch)


def _scaled_glyph(ch, scale):
    """Return (rows, w, h, dy) for a glyph scaled by `scale` (nearest)."""
    key = (ch, round(scale * 1000))
    if key in _glyph_cache:
        return _glyph_cache[key]
    g = _glyph(ch)
    if g is None or g["w"] == 0:
        res = ([], 0, 0, 0)
        _glyph_cache[key] = res
        return res
    raw = base64.b64decode(g["rows"])
    rb = (g["w"] + 7) // 8
    tw = max(1, int(round(g["w"] * scale)))
    th = max(1, int(round(g["h"] * scale)))
    rows = []
    for ty in range(th):
        sy = min(g["h"] - 1, int(ty / scale))
        row = bytearray(tw)
        base = sy * rb
        for tx in range(tw):
            sx = min(g["w"] - 1, int(tx / scale))
            if (raw[base + sx // 8] >> (7 - sx % 8)) & 1:
                row[tx] = 1
        rows.append(row)
    res = (rows, tw, th, int(round(g["dy"] * scale)))
    _glyph_cache[key] = res
    return res


def text_width(s, cap_px):
    scale = cap_px / float(FONT["glyphs"]["A"]["h"])
    total = 0
    for ch in s:
        g = _glyph(ch)
        if g is None:
            continue
        total += int(round(g["adv"] * scale))
    return total


def draw_text(cv, x, y_baseline, s, cap_px, color, align="left"):
    """Draw string `s` with capital height `cap_px`; y is the baseline."""
    scale = cap_px / float(FONT["glyphs"]["A"]["h"])
    w = text_width(s, cap_px)
    if align == "center":
        x -= w // 2
    elif align == "right":
        x -= w
    cx = x
    for ch in s:
        g = _glyph(ch)
        if g is None:
            continue
        rows, tw, th, dy = _scaled_glyph(ch, scale)
        top = y_baseline + dy
        for ty in range(th):
            row = rows[ty]
            yy = top + ty
            if yy < 0 or yy >= cv.h:
                continue
            o = cv._off(cx, yy)
            for tx in range(tw):
                if row[tx]:
                    cv.px[o + tx * 3] = color[0]
                    cv.px[o + tx * 3 + 1] = color[1]
                    cv.px[o + tx * 3 + 2] = color[2]
        cx += int(round(g["adv"] * scale))
    return cx


# ---------------------------------------------------------------- png
def write_png(cv, path):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", binascii.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ---------------------------------------------------------------- image
MELODY = ["C5", "E5", "G5", "C6", "G5", "E5", "D5", "C5"]


def _pitch_step(note):
    """Diatonic steps above E4 (the staff's bottom line)."""
    idx = {"C": 0, "D": 1, "E": 2, "F": 3, "G": 4, "A": 5, "B": 6}[note[0]]
    return (int(note[1]) * 7 + idx) - (4 * 7 + 2)


def draw_stamp(cv, cx, cy):
    # outer rings
    cv.ring(cx, cy, 205, 3, GOLD_DIM)
    cv.ring(cx, cy, 196, 7, GOLD)
    cv.ring(cx, cy, 186, 2, GOLD_BRIGHT)
    # disc: flat deep-navy face
    cv.fill_circle(cx, cy, 184, STAMP_DISC)
    cv.ring(cx, cy, 184, 2, GOLD_DIM)
    # "SOUNDCHECK" top label (sized to stay inside the disc)
    draw_text(cv, cx, cy - 128, "SOUNDCHECK", 20, GOLD_BRIGHT, align="center")
    # big eighth note, gold
    hx, hy = cx, cy - 8
    cv.rotated_ellipse(hx, hy, 34, 23, -18, GOLD_BRIGHT)
    cv.fill_rect(hx + 26, cy - 108, hx + 34, hy - 4, GOLD_BRIGHT)
    cv.polygon([(hx + 34, cy - 108), (hx + 66, cy - 96), (hx + 84, cy - 66),
                (hx + 76, cy - 46), (hx + 58, cy - 62), (hx + 42, cy - 82)],
               GOLD_BRIGHT)
    # "FIRST" / "NOTE"
    draw_text(cv, cx, cy + 78, "FIRST", 46, INK, align="center")
    draw_text(cv, cx, cy + 130, "NOTE", 46, GOLD_BRIGHT, align="center")


def draw_staff(cv, x0, x1, y_top):
    # 5 lines, 14 px apart
    for i in range(5):
        cv.hline(x0, x1, y_top + i * 14, (120, 134, 168))
    step = 7  # half the line spacing
    bottom = y_top + 4 * 14
    xs = [x0 + 20 + i * 44 for i in range(8)]
    for x, note in zip(xs, MELODY):
        y = bottom - _pitch_step(note) * step
        # ledger lines above the staff when needed
        ly = y_top - 14
        while ly >= y - 1:
            cv.hline(x - 18, x + 18, ly, (120, 134, 168))
            ly -= 14
        cv.rotated_ellipse(x, y, 13, 9, -14, INK)
        cv.fill_rect(x + 10, y - 34, x + 15, y + 2, INK)
        draw_text(cv, x, y_top + 5 * 14 + 34, note, 18, MUTED, align="center")


def render():
    cv = Canvas(W, H)
    # page background: vertical gradient
    for y in range(H):
        t = y / float(H - 1)
        c = tuple(int(PAGE_TOP[i] + (PAGE_BOT[i] - PAGE_TOP[i]) * t)
                  for i in range(3))
        cv.fill_rect(0, y, W, y + 1, c)
    # browser chrome bar (reads as a screenshot of a profile page)
    cv.fill_rect(0, 0, W, 46, CHROME)
    for i, dot in enumerate(((255, 95, 87), (254, 188, 46), (40, 200, 64))):
        cv.fill_circle(30 + i * 24, 23, 6, dot)
    cv.rounded_rect(112, 10, 916, 36, 13, PILL)
    draw_text(cv, 132, 29, "prelude.symphony/profile", 19, MUTED)
    # page header
    draw_text(cv, 64, 100, "SYMPHONY", 30, GOLD_BRIGHT)
    draw_text(cv, 64 + text_width("SYMPHONY ", 30), 100, "· PRELUDE", 30, MUTED)
    draw_text(cv, 960, 100, "DETAIL PASSPORT", 24, MUTED, align="right")
    cv.fill_rect(64, 116, 960, 118, GOLD_DIM)
    # card
    cv.rounded_rect_border(64, 140, 960, 944, 28, 3, GOLD, CARD)
    draw_text(cv, 96, 205, "DETAIL PASSPORT", 26, GOLD_BRIGHT)
    cv.fill_rect(96, 222, 300, 224, GOLD_DIM)
    # stamp (left)
    draw_stamp(cv, 300, 520)
    # right column: the three legible details
    rx = 560
    draw_text(cv, rx, 330, "NAME", 22, GOLD_BRIGHT)
    draw_text(cv, rx, 428, "idnox", 92, INK)
    cv.fill_rect(rx, 472, 920, 474, CARD_EDGE)
    draw_text(cv, rx, 548, "PRELUDE PASS", 22, GOLD_BRIGHT)
    draw_text(cv, rx, 640, "No. 042", 68, INK)
    cv.fill_rect(rx, 684, 920, 686, CARD_EDGE)
    draw_text(cv, rx, 748, "MELODY · 8 NOTES", 22, GOLD_BRIGHT)
    draw_staff(cv, 565, 925, 812)
    # footer caption
    draw_text(cv, 512, 992,
              "FIRST NOTE stamp · Detail Passport · SYMPHONY Prelude",
              22, FAINT, align="center")
    return cv


def main():
    out_dir = os.environ.get("OUTPUT_DIR")
    if not out_dir:
        out_dir = "/output" if os.path.isdir("/output") else "output"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    cv = render()
    n = write_png(cv, path)
    print(f"wrote {path} ({cv.w}x{cv.h}, {n} bytes)")


if __name__ == "__main__":
    main()
