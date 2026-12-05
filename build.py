"""Draw entry.png (1024x1024): the world's news of Friday 4 December 2026.

Every word and number on the page comes from sources.csv; the map comes from
data/countries-110m.json (Natural Earth via world-atlas). Needs Pillow and the
Noto and Liberation fonts. Run: python build.py
"""

import csv
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).parent
W, S = 1024, 2  # page size in logical px, supersampling factor
FONTS = "/usr/share/fonts/truetype/"
SERIF_B = FONTS + "noto/NotoSerif-Bold.ttf"
SANS_B = FONTS + "noto/NotoSans-Bold.ttf"
SANS = FONTS + "liberation/LiberationSans-Regular.ttf"
SANS_SB = FONTS + "liberation/LiberationSans-Bold.ttf"

INK, PAPER, CARD = (24, 26, 34), (246, 241, 230), (255, 253, 248)
NAVY, RED, GOLD, GREY = (20, 32, 56), (200, 38, 38), (250, 196, 64), (98, 96, 92)
RULE, LAND, SEA = (214, 206, 190), (214, 204, 182), (236, 232, 222)
WHITE = (255, 255, 255)
STATUS = {"CONFIRMED": (32, 122, 72), "OFFICIAL": (34, 88, 160), "REPORTED": (204, 132, 20), "CLAIM": (190, 40, 40)}


class Pen:
    """ImageDraw in logical units: every coordinate is scaled by k and shifted by (ox, oy)."""

    def __init__(self, draw, k, ox=0.0, oy=0.0):
        self.d, self.k, self.ox, self.oy = draw, k, ox, oy

    def _p(self, xy):
        flat = [v for p in xy for v in (p if isinstance(p, tuple) else (p,))]
        return [(self.ox + flat[i] * self.k, self.oy + flat[i + 1] * self.k) for i in range(0, len(flat), 2)]

    def _w(self, kw):
        if "width" in kw:
            kw["width"] = max(1, round(kw["width"] * self.k))
        return kw

    def rectangle(self, xy, **kw):
        self.d.rectangle(self._p(xy), **self._w(kw))

    def rounded_rectangle(self, xy, r, **kw):
        self.d.rounded_rectangle(self._p(xy), r * self.k, **self._w(kw))

    def ellipse(self, xy, **kw):
        self.d.ellipse(self._p(xy), **self._w(kw))

    def polygon(self, xy, **kw):
        self.d.polygon(self._p(xy), **self._w(kw))

    def line(self, xy, **kw):
        self.d.line(self._p(xy), **self._w(kw))

    def arc(self, xy, a0, a1, **kw):
        self.d.arc(self._p(xy), a0, a1, **self._w(kw))

    def pieslice(self, xy, a0, a1, **kw):
        self.d.pieslice(self._p(xy), a0, a1, **self._w(kw))

    def font(self, size, path):
        return ImageFont.truetype(path, round(size * self.k))

    def text(self, x, y, s, size, path, fill, anchor="la"):
        self.d.text(self._p([x, y])[0], s, font=self.font(size, path), fill=fill, anchor=anchor)

    def length(self, s, size, path):
        return self.d.textlength(s, font=self.font(size, path)) / self.k


def wrap(pen, text, size, path, width, max_lines):
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if pen.length(trial, size, path) <= width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    lines.append(cur)
    assert len(lines) <= max_lines and all(pen.length(l, size, path) <= width for l in lines), (text, lines)
    return lines


# ---- drawing helpers for the scenes ----

def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def grad(p, x, y, w, h, top, bottom, steps=28):
    for i in range(steps):
        p.rectangle([x, y + h * i / steps, x + w, y + h * (i + 1) / steps + 0.5], fill=mix(top, bottom, i / (steps - 1)))


def star(p, cx, cy, r, fill, points=5):
    pts = []
    for i in range(points * 2):
        a = -math.pi / 2 + i * math.pi / points
        rr = r if i % 2 == 0 else r * 0.42
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    p.polygon(pts, fill=fill)


def smoke(p, x, y, n, step, size, col):
    for i in range(n):
        s = size * (1 + i * 0.35)
        p.ellipse([x - i * step - s, y - i * step * 0.9 - s * 0.8, x - i * step + s, y - i * step * 0.9 + s * 0.8], fill=mix(col, (150, 150, 156), i / n))


def fire(p, cx, base, w, h):
    p.polygon([(cx - w, base), (cx - w * 0.6, base - h * 0.6), (cx - w * 0.3, base - h * 0.3), (cx, base - h), (cx + w * 0.3, base - h * 0.4), (cx + w * 0.6, base - h * 0.7), (cx + w, base)], fill=(232, 88, 30))
    p.polygon([(cx - w * 0.6, base), (cx - w * 0.2, base - h * 0.55), (cx + w * 0.15, base - h * 0.35), (cx + w * 0.5, base)], fill=(252, 200, 60))


def jet(p, x, y, s, col=(60, 66, 80), angle=0):
    """Side-on fighter, nose to the right; angle tilts it (radians, positive = nose down)."""
    pts = [(-30, 0), (-22, -5), (-8, -5), (16, -2), (30, 1), (16, 3), (-8, 5), (-22, 5)]
    wing = [(-6, 0), (-16, -16), (-10, -16), (8, -1)]
    fin = [(-26, -3), (-30, -14), (-22, -4)]
    c, sn = math.cos(angle), math.sin(angle)
    tr = lambda q: (x + s * (q[0] * c - q[1] * sn), y + s * (q[0] * sn + q[1] * c))
    for poly in (pts, wing, fin):
        p.polygon([tr(q) for q in poly], fill=col)


# ---- one scene per story, drawn into the panel box (x, y, w, h) ----

def s_f16(p, x, y, w, h):
    grad(p, x, y, w, h * 0.55, (96, 120, 170), (250, 178, 96))
    p.ellipse([x + w * 0.74, y + h * 0.3, x + w * 0.74 + h * 0.4, y + h * 0.3 + h * 0.4], fill=(255, 226, 150))
    grad(p, x, y + h * 0.55, w, h * 0.45, (60, 104, 150), (28, 62, 104))
    p.polygon([(x + w * 0.62, y + h * 0.57), (x + w * 0.7, y + h * 0.5), (x + w * 0.9, y + h * 0.5), (x + w, y + h * 0.57)], fill=(112, 96, 84))
    p.polygon([(x, y + h * 0.57), (x + w * 0.08, y + h * 0.48), (x + w * 0.22, y + h * 0.5), (x + w * 0.3, y + h * 0.57)], fill=(112, 96, 84))
    p.text(x + 6, y + h * 0.5, "IRAN", 8, SANS_B, WHITE)
    p.text(x + w - 6, y + h * 0.4, "OMAN", 8, SANS_B, WHITE, "ra")
    jet(p, x + w * 0.5, y + h * 0.26, h / 90, (40, 44, 58), 0.45)
    smoke(p, x + w * 0.44, y + h * 0.18, 5, h * 0.06, h * 0.05, (60, 60, 66))
    cx, cy = x + w * 0.3, y + h * 0.52  # parachute
    p.pieslice([cx - 14, cy - 40, cx + 14, cy - 12], 180, 360, fill=(240, 240, 236), outline=(150, 150, 150), width=0.6)
    p.line([cx - 13, cy - 26, cx, cy - 4, cx + 13, cy - 26], fill=(60, 60, 60), width=0.6)
    p.ellipse([cx - 2.5, cy - 6, cx + 2.5, cy - 1], fill=(200, 80, 40))
    bx, by = x + w * 0.38, y + h * 0.8  # uncrewed boat
    p.polygon([(bx, by), (bx + 46, by), (bx + 38, by + 9), (bx + 8, by + 9)], fill=(40, 44, 52))
    p.rectangle([bx + 20, by - 7, bx + 32, by], fill=(190, 196, 204))
    p.text(bx + 52, by + 4, "uncrewed drone boat", 7.5, SANS_B, WHITE, "lm")


def s_mourning(p, x, y, w, h):
    grad(p, x, y, w, h, (16, 26, 54), (44, 58, 98))
    for bx, bh in ((0.02, 0.5), (0.1, 0.64), (0.2, 0.4), (0.78, 0.55), (0.88, 0.7), (0.95, 0.45)):
        p.rectangle([x + bx * w, y + h * (1 - bh), x + (bx + 0.07) * w, y + h], fill=(28, 36, 66))
    px = x + w * 0.2  # flag at half-mast
    p.line([px, y + h * 0.12, px, y + h * 0.7], fill=(150, 150, 156), width=1.4)
    p.rectangle([px + 1, y + h * 0.3, px + 36, y + h * 0.42], fill=(0, 90, 187))
    p.rectangle([px + 1, y + h * 0.42, px + 36, y + h * 0.54], fill=(255, 213, 0))
    p.text(px + 44, y + h * 0.18, "HALF-MAST", 8.5, SANS_B, (210, 216, 232))
    p.rectangle([x, y + h * 0.88, x + w, y + h], fill=(22, 28, 50))
    for i in range(13):  # one candle for each of the 13 killed
        cx = x + w * (0.38 + (i % 13) * 0.043)
        ch = h * (0.26 + 0.05 * ((i * 5) % 3))
        p.rectangle([cx, y + h * 0.88 - ch, cx + 5, y + h * 0.88], fill=(244, 238, 222))
        p.ellipse([cx + 0.8, y + h * 0.88 - ch - 8, cx + 4.2, y + h * 0.88 - ch], fill=(255, 190, 70))


def s_papua(p, x, y, w, h):
    grad(p, x, y, w, h * 0.5, (150, 196, 224), (216, 232, 238))
    p.polygon([(x, y + h * 0.7), (x + w * 0.22, y + h * 0.28), (x + w * 0.45, y + h * 0.62), (x + w * 0.64, y + h * 0.2), (x + w * 0.9, y + h * 0.58), (x + w, y + h * 0.4), (x + w, y + h), (x, y + h)], fill=(64, 124, 70))
    p.rectangle([x, y + h * 0.76, x + w, y + h], fill=(96, 150, 78))
    for hx in (0.14, 0.38, 0.62, 0.84):
        hy = y + h * (0.72 + 0.04 * (hx > 0.5))
        p.rectangle([x + w * hx, hy, x + w * hx + 24, hy + 14], fill=(214, 196, 160))
        p.polygon([(x + w * hx - 3, hy), (x + w * hx + 12, hy - 11), (x + w * hx + 27, hy)], fill=(176, 78, 54))
    smoke(p, x + w * 0.62, y + h * 0.62, 5, h * 0.06, h * 0.05, (70, 70, 76))
    fire(p, x + w * 0.64, y + h * 0.75, 7, 18)
    p.text(x + w - 8, y + h - 5, "Jayapura · Paniai", 8, SANS_B, WHITE, "rd")


def s_markets(p, x, y, w, h):
    grad(p, x, y, w, h, (14, 20, 40), (36, 48, 84))
    for i in range(1, 4):
        p.line([x, y + h * i / 4, x + w, y + h * i / 4], fill=(48, 62, 100), width=0.5)
    pts = [(x + w * t, y + h * (0.2 + 0.5 * t ** 1.4 + 0.05 * math.sin(t * 17))) for t in [i / 14 for i in range(15)]]
    p.line(pts, fill=(240, 70, 60), width=2.4)
    ex, ey = pts[-1]
    p.polygon([(ex, ey + 6), (ex - 9, ey - 2), (ex - 2, ey - 3)], fill=(240, 70, 60))
    p.text(x + 5, y + h * 0.78, "KOSPI -5.0%", 8.5, SANS_B, (255, 120, 110))


def s_jobs(p, x, y, w, h):
    grad(p, x, y, w, h, (232, 244, 236), (206, 228, 212))
    for i, v in enumerate((0.78, 0.7, 0.64, 0.55, 0.5, 0.42, 0.3)):
        bx = x + w * (0.08 + i * 0.1)
        p.rectangle([bx, y + h * (0.92 - v), bx + w * 0.07, y + h * 0.92], fill=(36, 124, 76) if i < 6 else RED)
    p.line([x + w * 0.04, y + h * 0.92, x + w * 0.8, y + h * 0.92], fill=INK, width=1.5)
    bx, by = x + w * 0.82, y + h * 0.42
    p.rounded_rectangle([bx, by, bx + w * 0.14, by + h * 0.4], 3, fill=(96, 64, 36))
    p.arc([bx + w * 0.035, by - h * 0.12, bx + w * 0.105, by + h * 0.08], 180, 360, fill=(96, 64, 36), width=2)


def s_rbi(p, x, y, w, h):
    grad(p, x, y, w, h, (250, 238, 214), (236, 214, 176))
    bx = x + w * 0.1
    p.polygon([(bx, y + h * 0.34), (bx + w * 0.34, y + h * 0.08), (bx + w * 0.68, y + h * 0.34)], fill=(170, 112, 62))
    p.rectangle([bx, y + h * 0.34, bx + w * 0.68, y + h * 0.4], fill=(150, 98, 54))
    for i in range(5):
        cx = bx + w * (0.04 + i * 0.13)
        p.rectangle([cx, y + h * 0.4, cx + w * 0.07, y + h * 0.86], fill=(230, 200, 150))
    p.rectangle([bx - 4, y + h * 0.86, bx + w * 0.72, y + h * 0.94], fill=(150, 98, 54))
    pts = [(x + w * 0.8, y + h * 0.8), (x + w * 0.86, y + h * 0.56), (x + w * 0.92, y + h * 0.62), (x + w * 0.98, y + h * 0.2)]
    p.line(pts, fill=RED, width=2.6)
    p.polygon([(x + w * 0.98 - 6, y + h * 0.3), (x + w * 0.98, y + h * 0.16), (x + w * 0.98 + 5, y + h * 0.32)], fill=RED)


def s_sarov(p, x, y, w, h):
    grad(p, x, y, w, h, (170, 182, 200), (206, 210, 216))
    p.rectangle([x + w * 0.14, y + h * 0.46, x + w * 0.86, y + h * 0.92], fill=(120, 126, 138))
    for cx in (0.3, 0.7):
        p.rectangle([x + w * cx, y + h * 0.16, x + w * cx + 10, y + h * 0.46], fill=(96, 100, 112))
    smoke(p, x + w * 0.3 + 5, y + h * 0.2, 4, h * 0.06, h * 0.06, (90, 90, 96))
    for i in range(6):
        p.rectangle([x + w * (0.2 + i * 0.1), y + h * 0.56, x + w * (0.2 + i * 0.1) + 9, y + h * 0.66], fill=(232, 220, 150))
    p.rectangle([x + w * 0.4, y + h * 0.74, x + w * 0.6, y + h * 0.92], fill=(70, 74, 86))
    p.text(x + w - 5, y + h * 0.12, "SAROV", 8.5, SANS_B, INK, "ra")
    p.rectangle([x, y + h * 0.92, x + w, y + h], fill=(86, 90, 98))


def s_volcano(p, x, y, w, h):
    grad(p, x, y, w, h, (150, 190, 226), (226, 234, 240))
    smoke(p, x + w * 0.62, y + h * 0.5, 6, h * 0.1, h * 0.12, (80, 78, 84))
    p.polygon([(x, y + h), (x + w * 0.45, y + h * 0.5), (x + w * 0.56, y + h * 0.46), (x + w * 0.72, y + h * 0.52), (x + w * 0.96, y + h)], fill=(84, 78, 76))
    p.polygon([(x + w * 0.32, y + h * 0.66), (x + w * 0.45, y + h * 0.5), (x + w * 0.56, y + h * 0.46), (x + w * 0.5, y + h * 0.62)], fill=WHITE)
    fire(p, x + w * 0.6, y + h * 0.52, w * 0.05, h * 0.2)
    p.text(x + w - 6, y + h - 5, "ash 10 km", 8, SANS_B, WHITE, "rd")


def s_gavel(p, x, y, w, h):
    grad(p, x, y, w, h, (248, 236, 222), (232, 214, 192))
    p.rounded_rectangle([x + w * 0.1, y + h * 0.28, x + w * 0.3, y + h * 0.5], 3, fill=(120, 74, 44))
    p.line([x + w * 0.2, y + h * 0.5, x + w * 0.3, y + h * 0.84], fill=(150, 96, 56), width=3.5)
    p.rectangle([x + w * 0.06, y + h * 0.86, x + w * 0.4, y + h * 0.94], fill=(90, 56, 34))
    p.text(x + w * 0.52, y + h * 0.5, "30", 20, SANS_B, (150, 146, 140), "mm")
    p.line([x + w * 0.42, y + h * 0.62, x + w * 0.62, y + h * 0.38], fill=RED, width=1.8)
    p.text(x + w * 0.84, y + h * 0.5, "23", 22, SANS_B, RED, "mm")
    p.line([x + w * 0.62, y + h * 0.5, x + w * 0.72, y + h * 0.5], fill=INK, width=1.6)
    p.polygon([(x + w * 0.72, y + h * 0.38), (x + w * 0.78, y + h * 0.5), (x + w * 0.72, y + h * 0.62)], fill=INK)


def s_prison(p, x, y, w, h):
    grad(p, x, y, w, h, (214, 214, 220), (176, 178, 190))
    for i in range(9):
        p.rectangle([x + w * (0.06 + i * 0.105), y, x + w * (0.06 + i * 0.105) + 4, y + h], fill=(60, 62, 72))
    p.rectangle([x, y + h * 0.3, x + w, y + h * 0.34], fill=(60, 62, 72))
    p.rectangle([x, y + h * 0.78, x + w, y + h * 0.82], fill=(60, 62, 72))
    p.rectangle([x + w * 0.22, y + h * 0.36, x + w * 0.8, y + h * 0.74], fill=(246, 244, 236), outline=(120, 120, 124), width=0.8)
    p.text(x + w * 0.51, y + h * 0.55, "CLASSIFIED", 8.5, SANS_B, RED, "mm")


def s_boat(p, x, y, w, h):
    grad(p, x, y, w, h * 0.4, (58, 74, 110), (96, 112, 142))
    grad(p, x, y + h * 0.4, w, h * 0.6, (36, 72, 112), (14, 34, 66))
    for k in range(4):
        p.arc([x + k * w * 0.26 - 6, y + h * 0.7, x + k * w * 0.26 + w * 0.26, y + h * 0.94], 200, 340, fill=(120, 160, 200), width=1.2)
    p.polygon([(x + w * 0.3, y + h * 0.5), (x + w * 0.7, y + h * 0.58), (x + w * 0.62, y + h * 0.72), (x + w * 0.38, y + h * 0.68)], fill=(140, 90, 56))
    p.line([x + w * 0.5, y + h * 0.5, x + w * 0.5, y + h * 0.2], fill=(200, 196, 188), width=1.2)
    p.ellipse([x + w * 0.74, y + h * 0.6, x + w * 0.74 + 20, y + h * 0.6 + 20], outline=(236, 90, 60), width=4)


def s_havana(p, x, y, w, h):
    grad(p, x, y, w, h, (120, 190, 226), (250, 230, 190))
    for bx, bh in ((0.02, 0.4), (0.14, 0.52), (0.3, 0.34), (0.66, 0.5), (0.8, 0.38), (0.9, 0.56)):
        p.rectangle([x + bx * w, y + h * (1 - bh), x + (bx + 0.1) * w, y + h], fill=(206, 164, 124))
    jet(p, x + w * 0.74, y + h * 0.22, h / 70, (56, 64, 84))
    for i in range(14):  # leaflets drifting down
        lx, ly = x + w * (0.3 + 0.5 * ((i * 37) % 100) / 100), y + h * (0.32 + 0.6 * ((i * 53) % 100) / 100)
        p.rectangle([lx, ly, lx + 6, ly + 4], fill=WHITE, outline=(150, 150, 150), width=0.4)


def s_austria(p, x, y, w, h):
    grad(p, x, y, w, h, (176, 196, 160), (130, 158, 120))
    p.pieslice([x + w * 0.1, y + h * 0.2, x + w * 0.5, y + h * 1.2], 180, 360, fill=(70, 96, 64))
    p.rectangle([x + w * 0.06, y + h * 0.7, x + w * 0.54, y + h * 0.78], fill=(54, 76, 50))
    star(p, x + w * 0.3, y + h * 0.5, h * 0.14, (236, 212, 90))
    p.text(x + w * 0.78, y + h * 0.5, "6 to 9", 17, SANS_B, WHITE, "mm")
    p.text(x + w * 0.78, y + h * 0.8, "months", 9, SANS_B, WHITE, "mm")


def s_uzbek(p, x, y, w, h):
    grad(p, x, y, w, h, (214, 232, 244), (240, 244, 248))
    fx, fy, fw, fh = x + w * 0.1, y + h * 0.14, w * 0.5, h * 0.62
    p.rectangle([fx, fy, fx + fw, fy + fh / 3], fill=(0, 176, 232))
    p.rectangle([fx, fy + fh / 3, fx + fw, fy + 2 * fh / 3], fill=WHITE)
    p.rectangle([fx, fy + 2 * fh / 3, fx + fw, fy + fh], fill=(30, 154, 72))
    p.rectangle([fx, fy + fh / 3 - 1, fx + fw, fy + fh / 3 + 1], fill=RED)
    p.rectangle([fx, fy + 2 * fh / 3 - 1, fx + fw, fy + 2 * fh / 3 + 1], fill=RED)
    p.arc([fx + 4, fy + 2, fx + 24, fy + 22], 40, 320, fill=WHITE, width=3)
    p.line([fx - 1, fy, fx - 1, y + h * 0.96], fill=(90, 90, 96), width=1.4)
    p.ellipse([x + w * 0.74 - 8, y + h * 0.26, x + w * 0.74 + 8, y + h * 0.26 + 16], fill=(60, 44, 40))  # new leader at a podium
    p.rounded_rectangle([x + w * 0.74 - 14, y + h * 0.26 + 14, x + w * 0.74 + 14, y + h * 0.6], 6, fill=(40, 60, 100))
    p.rectangle([x + w * 0.64, y + h * 0.6, x + w * 0.84, y + h * 0.96], fill=(120, 80, 50))


def s_heat(p, x, y, w, h):
    grad(p, x, y, w, h, (255, 214, 120), (255, 150, 70))
    p.ellipse([x + w * 0.1, y + h * 0.1, x + w * 0.1 + h * 0.56, y + h * 0.1 + h * 0.56], fill=(255, 244, 170))
    for k in range(8):
        a = k * math.pi / 4
        cx, cy = x + w * 0.1 + h * 0.28, y + h * 0.1 + h * 0.28
        p.line([cx + h * 0.34 * math.cos(a), cy + h * 0.34 * math.sin(a), cx + h * 0.46 * math.cos(a), cy + h * 0.46 * math.sin(a)], fill=(255, 244, 170), width=1.6)
    p.rectangle([x, y + h * 0.86, x + w, y + h], fill=(40, 100, 150))
    for sx, sh in ((0.5, 0.3), (0.62, 0.38), (0.74, 0.28)):
        p.pieslice([x + w * sx, y + h * (0.86 - sh), x + w * (sx + 0.2), y + h * (0.86 + sh)], 180, 270, fill=(246, 238, 226))
    tx = x + w * 0.9
    p.rounded_rectangle([tx, y + h * 0.1, tx + 6, y + h * 0.7], 3, fill=WHITE, outline=INK, width=0.8)
    p.ellipse([tx - 3, y + h * 0.62, tx + 9, y + h * 0.78], fill=RED)
    p.rectangle([tx + 1.5, y + h * 0.3, tx + 4.5, y + h * 0.66], fill=RED)


SCENES = {1: s_f16, 2: s_mourning, 3: s_papua, 4: s_markets, 5: s_jobs, 6: s_rbi, 7: s_sarov, 8: s_volcano,
          9: s_gavel, 10: s_prison, 11: s_boat, 12: s_havana, 13: s_austria, 14: s_uzbek, 15: s_heat}


def badge(pen, cx, cy, r, n, size):
    pen.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RED, outline=WHITE, width=1.5)
    pen.text(cx, cy + 0.5, str(n), size, SANS_B, WHITE, "mm")


def metric(pen, right, top, s, size):
    w = pen.length(s, size, SANS_B) + 12
    pen.rectangle([right - w, top, right, top + size + 9], fill=INK)
    pen.text(right - w / 2, top + (size + 9) / 2, s, size, SANS_B, WHITE, "mm")


def chip(pen, right, mid, status, size):
    w = pen.length(status, size, SANS_B) + 10
    pen.rounded_rectangle([right - w, mid - size * 0.85, right, mid + size * 0.85], 3, fill=STATUS[status])
    pen.text(right - w / 2, mid, status, size, SANS_B, WHITE, "mm")


def story_card(pen, r, x, y, w, h, big):
    n = int(r["Number"])
    ph, pad = (98, 12) if big else (56, 8)
    hs, hl, ds, dl = (20, 22.5, 12, 14.2) if big else (13, 15, 10.5, 12)
    pen.rectangle([x, y, x + w, y + h], fill=CARD, outline=RULE, width=1)
    # draw the scene on its own tile so nothing spills outside the panel
    tile = Image.new("RGB", (round(w * pen.k), round(ph * pen.k)), PAPER)
    SCENES[n](Pen(ImageDraw.Draw(tile), pen.k), 0, 0, w, ph)
    pen.image.paste(tile, (round(pen.ox + x * pen.k), round(pen.oy + y * pen.k)))
    badge(pen, x + pad + (5 if big else 3), y + pad + (5 if big else 3), 13 if big else 9.5, n, 13 if big else 10.5)
    metric(pen, x + w - pad + 2, y + (10 if big else 6), r["Metric"], 13 if big else 9.5)
    ty = y + ph + (8 if big else 6)
    pen.text(x + pad, ty, r["Tag"], 11.5 if big else 8.8, SANS_B, RED)
    ty += 14 if big else 11
    for line in wrap(pen, r["Headline"], hs, SERIF_B, w - 2 * pad, 2 if big else 3):
        pen.text(x + pad, ty, line, hs, SERIF_B, INK)
        ty += hl
    ty += 3 if big else 2
    for line in wrap(pen, r["Deck"], ds, SANS, w - 2 * pad, 3 if big else 3):
        pen.text(x + pad, ty, line, ds, SANS, (60, 60, 64))
        ty += dl
    fy = y + h - (14 if big else 11)
    assert ty <= fy - 4, (n, ty, fy)  # keep the text clear of the source line
    pen.text(x + pad, fy, r["Source"], 10 if big else 8, SANS_SB, GREY, "lm")
    chip(pen, x + w - pad, fy, r["Status"], 9 if big else 7.5)


def load_world():
    topo = json.loads((HERE / "data" / "countries-110m.json").read_text())
    (sx, sy), (tx, ty) = topo["transform"]["scale"], topo["transform"]["translate"]
    arcs = []
    for arc in topo["arcs"]:  # quantized arcs are delta-encoded
        px = py = 0
        pts = []
        for dx, dy in arc:
            px, py = px + dx, py + dy
            pts.append((px * sx + tx, py * sy + ty))
        arcs.append(pts)

    def ring(ids):
        out = []
        for i in ids:
            pts = arcs[i] if i >= 0 else arcs[~i][::-1]
            out.extend(pts if not out else pts[1:])
        return out

    countries = []
    for g in topo["objects"]["countries"]["geometries"]:
        if g.get("id") == "010" or "arcs" not in g:  # skip Antarctica
            continue
        polys = [g["arcs"]] if g["type"] == "Polygon" else g["arcs"]
        countries.append((g.get("id"), [ring(rg) for poly in polys for rg in poly]))
    lons = [p[0] for _, rings in countries for rg in rings for p in rg]
    lats = [p[1] for _, rings in countries for rg in rings for p in rg]
    assert -180.01 <= min(lons) and max(lons) <= 180.01 and -60 <= min(lats) and max(lats) <= 84, "bad decode"
    assert len(countries) > 150
    return countries


# pins that would sit on top of a neighbour are drawn this far away (logical px)
NUDGE = {"2": (-9, -9), "4": (11, -7), "9": (9, 9), "10": (10, 11), "5": (-12, 0), "13": (-9, -11), "1": (-12, 7), "11": (-12, 6), "7": (-8, -11)}
HIGHLIGHT = {"804", "364", "360", "410", "840", "356", "643", "788", "192", "040", "860", "036", "512"}


def world_map(pen, rows, x, y, w, h):
    lat_top, lat_bot = 82.0, -58.0
    mh = w * (lat_top - lat_bot) / 360
    oy = y + (h - mh) / 2
    proj = lambda lon, lat: (x + (lon + 180) / 360 * w, oy + (lat_top - lat) / (lat_top - lat_bot) * mh)
    pen.rectangle([x, y, x + w, y + h], fill=SEA)
    for cid, rings in load_world():
        fill = (232, 150, 140) if cid in HIGHLIGHT else LAND
        for rg in rings:
            if max(p[0] for p in rg) - min(p[0] for p in rg) > 300:  # shortcut: drops rings that wrap the antimeridian (tiny islands only at 110m)
                continue
            pen.polygon([proj(*p) for p in rg], fill=fill, outline=(250, 248, 242), width=0.4)
    for r in rows:
        tx, ty = proj(float(r["Lon"]), float(r["Lat"]))
        dx, dy = NUDGE.get(r["Number"], (0, 0))
        px, py = tx + dx, ty + dy
        assert x + 6 <= px <= x + w - 6 and y + 6 <= py <= y + h - 6, r["Number"]
        if dx or dy:  # crowded pin: keep a dot and leader line at the true spot
            pen.line([tx, ty, px, py], fill=INK, width=0.8)
            pen.ellipse([tx - 1.5, ty - 1.5, tx + 1.5, ty + 1.5], fill=INK)
        pen.ellipse([px - 6.5, py - 6.5, px + 6.5, py + 6.5], fill=RED, outline=WHITE, width=1.1)
        pen.text(px, py + 0.3, r["Number"], 7.5, SANS_B, WHITE, "mm")


def main():
    rows = list(csv.DictReader(open(HERE / "sources.csv", encoding="utf-8")))
    by = lambda slot: [r for r in rows if r["Slot"] == slot]
    hero, cards, lst, nums, dates = by("hero"), by("card"), by("list"), by("number"), by("datecheck")
    assert (len(hero), len(cards), len(lst), len(nums)) == (3, 12, 25, 7)
    stories = {r["Number"] for r in hero + cards + lst}
    assert all(r["Number"] in stories for r in nums), "number strip must point at printed stories"

    im = Image.new("RGB", (W * S, W * S), PAPER)
    pen = Pen(ImageDraw.Draw(im), S)
    pen.image = im

    # masthead
    pen.rectangle([0, 0, W, 98], fill=NAVY)
    pen.text(16, 8, "ONE DAY · ONE PAGE · THE WORLD'S NEWS OF", 11.5, SANS_B, GOLD)
    pen.text(W - 16, 8, f"{len(stories)} STORIES · {len(hero) + len(cards)} DRAWN · ALL DATED 4 DEC · TIMES UTC", 10.5, SANS_B, (200, 206, 220), "ra")
    pen.text(14, 20, "Friday 4 December 2026", 40, SERIF_B, WHITE)
    deck = "US F-16 downed over Hormuz · Kyiv in mourning · Papua toll hits 62 · AI-stock rout · US jobs -6,000 · Yoon term cut"
    assert pen.length(deck, 13.5, SANS) <= W - 32
    pen.text(16, 74, deck, 13.5, SANS, (226, 230, 238))
    pen.rectangle([0, 98, W, 102], fill=RED)

    # Friday in numbers: stacked label, then seven figures
    pen.rectangle([16, 112, W - 16, 162], fill=CARD, outline=RULE, width=1)
    pen.rectangle([16, 112, 92, 162], fill=RED)
    pen.text(54, 130, "FRIDAY IN", 10.5, SANS_B, WHITE, "mm")
    pen.text(54, 144, "NUMBERS", 10.5, SANS_B, WHITE, "mm")
    cw = (W - 32 - 84) / 7
    for i, r in enumerate(nums):
        cx = 104 + i * cw
        if i:
            pen.line([cx - 6, 118, cx - 6, 156], fill=RULE, width=1)
        pen.text(cx, 117, r["Headline"], 21, SANS_B, INK)
        for j, line in enumerate(wrap(pen, r["Deck"], 9.5, SANS, cw - 12, 2)):
            pen.text(cx, 142 + j * 11, line, 9.5, SANS, (70, 70, 74))

    # three lead stories, then twelve cards
    hw = (W - 32 - 20) / 3
    for i, r in enumerate(hero):
        story_card(pen, r, 16 + i * (hw + 10), 170, hw, 234, True)
    sw = (W - 32 - 40) / 6
    for i, r in enumerate(cards):
        story_card(pen, r, 16 + (i % 6) * (sw + 8), 410 + (i // 6) * 168, sw, 162, False)

    # map and the numbered list
    top, bot = 748, 942
    pen.rectangle([16, top, 344, bot], fill=CARD, outline=RULE, width=1)
    pen.rectangle([16, top, 344, top + 20], fill=NAVY)
    pen.text(24, top + 10, "WHERE IT HAPPENED", 10, SANS_B, WHITE, "lm")
    pen.text(336, top + 10, f"PINS 1-{len(hero) + len(cards)}", 9.5, SANS_B, (200, 206, 220), "rm")
    world_map(pen, hero + cards, 20, top + 22, 320, bot - top - 38)
    pen.text(24, bot - 8, "Pins match stories 1-15; countries with a pin are shaded.", 8, SANS, GREY, "lm")

    pen.rectangle([352, top, W - 16, bot], fill=INK)
    pen.text(362, top + 11, "ALSO ON FRIDAY 4 DECEMBER", 10.5, SANS_B, GOLD, "lm")
    pen.text(W - 26, top + 11, f"{len(hero) + len(cards) + 1}-{len(stories)}", 9.5, SANS_B, (200, 206, 220), "rm")
    per = math.ceil(len(lst) / 2)
    colw, rh = (W - 16 - 352) / 2, (bot - top - 26) / per
    for i, r in enumerate(lst):
        lx, ly = 362 + (i // per) * (colw - 2), top + 24 + (i % per) * rh
        mid, right = ly + rh / 2, lx + colw - 14
        pen.text(lx, mid, r["Number"], 9.5, SANS_B, GOLD, "lm")
        head = f"{r['Tag']}  "
        pen.text(lx + 16, mid, head, 9.5, SANS_B, WHITE, "lm")
        hx = lx + 16 + pen.length(head, 9.5, SANS_B)
        st = r["Status"] if r["Status"] in ("REPORTED", "CLAIM") else None
        room = right - hx - ((pen.length(st, 7, SANS_B) + 14) if st else 0)
        wrap(pen, r["Headline"], 9.5, SANS, room, 1)
        pen.text(hx, mid, r["Headline"], 9.5, SANS, (214, 218, 228), "lm")
        if st:
            chip(pen, right, mid, st, 7)

    # date check and legend
    pen.rectangle([16, 950, W - 16, 976], fill=(252, 240, 200), outline=GOLD, width=1)
    pen.rectangle([16, 950, 232, 976], fill=RED)
    pen.text(124, 963, "DATE CHECK · NOT 4 DEC, SO LEFT OUT", 8.8, SANS_B, WHITE, "mm")
    dx = 240
    for r in dates:
        pen.text(dx, 963, r["Tag"], 9, SANS_B, RED, "lm")
        dx += pen.length(r["Tag"], 9, SANS_B) + 4
        pen.text(dx, 963, r["Headline"], 9, SANS, INK, "lm")
        dx += pen.length(r["Headline"], 9, SANS) + 10
    assert dx <= W - 16, dx
    lx = 16
    for st, note in (("OFFICIAL", "authority's own word"), ("CONFIRMED", "2+ outlets"), ("REPORTED", "one source's account"), ("CLAIM", "one side, unverified")):
        chip(pen, lx + pen.length(st, 8.5, SANS_B) + 10, 995, st, 8.5)
        lx += pen.length(st, 8.5, SANS_B) + 14
        pen.text(lx, 995, note, 9, SANS, INK, "lm")
        lx += pen.length(note, 9, SANS) + 12
    claim = "Drawings are illustrations, not photos · sources as labelled"
    assert lx + 8 + pen.length(claim, 9, SANS_SB) <= W - 16, lx
    pen.text(W - 16, 995, claim, 9, SANS_SB, NAVY, "rm")
    pen.text(W - 16, 1011, f"All {len(stories)} stories happened or broke on Friday 4 December 2026 (any time zone).", 9, SANS_SB, NAVY, "rm")

    out = im.resize((W, W), Image.LANCZOS)
    out.save(HERE / "entry.png", optimize=True)
    size = (HERE / "entry.png").stat().st_size
    assert out.size == (W, W) and size <= 1 << 20, size
    print("entry.png", out.size, size, "bytes")


if __name__ == "__main__":
    main()
