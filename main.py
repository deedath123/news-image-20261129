#!/usr/bin/env python3
"""THE WORLD TODAY - news-image-20261129.

One 1024x1024 RGB PNG summing up Sunday 29 November 2026's world news.
Python 3.13 standard library only. Deterministic: no network, no clock,
no randomness. All story text comes from stories.md (35 verified stories).

Layout: navy masthead, red lead banner, 15 pictured stories in a 5x3 grid,
dotted world map with numbered dots + key, by-the-numbers strip, 20 listed
stories, footer.
"""

import hashlib
import os
import struct
import sys
import zlib

W, H = 1024, 1024

CREAM = (250, 243, 227)
NAVY = (27, 42, 74)
NAVY_SOFT = (70, 90, 130)
RED = (185, 28, 28)
RED_DARK = (140, 20, 20)
INK = (30, 30, 30)
GREY = (110, 105, 95)
GOLD = (201, 162, 39)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)

# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 bits ("1" = ink). Uppercase only; input is
# uppercased before rendering, so only capitals, digits and punctuation
# are needed.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "00000", "00000", "00000", "01100", "00000"),
    ";": ("00000", "01100", "00000", "00000", "01100", "00100", "01000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "%": ("11001", "10010", "00010", "00100", "01000", "01001", "10011"),
    "+": ("00000", "00100", "00100", "01110", "00100", "00100", "00000"),
    "=": ("00000", "00000", "01110", "00000", "01110", "00000", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "$": ("00100", "01110", "10101", "01110", "00101", "01110", "00100"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
}


def normalise(text):
    """Uppercase and fold punctuation the font cannot draw."""
    out = []
    for ch in text.upper():
        if ch in ("\u2019", "\u2018"):
            out.append("'")
        elif ch in ("\u2013", "\u2014"):
            out.append("-")
        elif ch == "\u00d7":
            out.append("X")
        elif ch in FONT:
            out.append(ch)
        elif ch == " ":
            out.append(" ")
        else:
            out.append(" ")
    return "".join(out)


# ------------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bytes(bg) * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = c[0]
            self.px[i + 1] = c[1]
            self.px[i + 2] = c[2]

    def rect(self, x, y, w, h, c):
        x, y, w, h = round(x), round(y), round(w), round(h)
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(c) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def hline(self, x, y, w, c):
        self.rect(x, y, w, 1, c)

    def vline(self, x, y, h, c):
        self.rect(x, y, 1, h, c)

    def line(self, x0, y0, x1, y1, c):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def thick_line(self, x0, y0, x1, y1, r, c):
        """A line drawn by stamping filled discs along its path."""
        steps = int(max(abs(x1 - x0), abs(y1 - y0), 1))
        for i in range(steps + 1):
            t = i / steps
            self.circle(round(x0 + (x1 - x0) * t), round(y0 + (y1 - y0) * t), r, c)

    def circle(self, cx, cy, r, c):
        cx, cy, r = round(cx), round(cy), round(r)
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, c)

    def ring(self, cx, cy, r, c):
        cx, cy, r = round(cx), round(cy), round(r)
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d2 = (xx - cx) ** 2 + (yy - cy) ** 2
                if (r - 1) ** 2 <= d2 <= r * r:
                    self.set(xx, yy, c)

    def poly(self, pts, c):
        """Filled polygon via scanline fill."""
        if len(pts) < 3:
            return
        pts = [(round(px), round(py)) for px, py in pts]
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    t = (y - y0) / (y1 - y0)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                for x in range(int(xs[i]), int(xs[i + 1]) + 1):
                    self.set(x, y, c)

    def text_w(self, text, scale, spacing=1):
        text = normalise(text)
        if not text:
            return 0
        return len(text) * (5 * scale + spacing) - spacing

    def text(self, x, y, text, scale, c, spacing=1):
        text = normalise(text)
        cx = x
        for ch in text:
            glyph = FONT.get(ch, FONT[" "])
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == "1":
                        self.rect(cx + col * scale, y + row * scale,
                                  scale, scale, c)
            cx += 5 * scale + spacing
        return cx

    def text_centred(self, cx, y, text, scale, c, spacing=1):
        w = self.text_w(text, scale, spacing)
        return self.text(cx - w // 2, y, text, scale, c, spacing)

    def wrap(self, text, scale, max_w, spacing=1):
        """Greedy word wrap. Returns a list of lines (uppercased)."""
        text = normalise(text)
        words = text.split(" ")
        lines = []
        cur = ""
        for word in words:
            trial = word if not cur else cur + " " + word
            if self.text_w(trial, scale, spacing) <= max_w:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                # hard-split a single overlong word
                while self.text_w(word, scale, spacing) > max_w:
                    cut = max_w // (5 * scale + spacing)
                    lines.append(word[:cut])
                    word = word[cut:]
                cur = word
        if cur:
            lines.append(cur)
        return lines


def write_png(path, cv):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * cv.w * 3:(y + 1) * cv.w * 3]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return png

# --------------------------------------------------------------------- data
# (headline, summary, lon, lat, pictogram, map-key label)
PICTURED = [
    ("RIYADH MISSILE DOWNED",
     "Cruise missile aimed at Riyadh downed Sat, 3rd weapon type in 72h; "
     "726 strikes in a day, 121 Houthis killed or hurt; Sanaa gas station "
     "hit, 13 hurt. (Reuters)",
     46.7, 24.6, "missile", "RIYADH"),
    ("SCHOOL BLAST KILLS 7 IN KUNAR",
     "Explosives depot beside a middle school in Asadabad blows up Sat "
     "morning; 7 students killed, up to 99 hurt; officials blame depot "
     "negligence. (AP)",
     71.1, 34.9, "fire", "KUNAR"),
    ("BRENTFORD ROUT UNITED 4-0",
     "Wilson scores twice on Pochettino's Old Trafford debut; United 19th, "
     "1 win in 12, worst start in 40 years; Brentford's first win there "
     "since 1937. (Reuters)",
     -2.3, 53.5, "ball", "MANCHESTER"),
    ("TAIWAN VOTES UNDER JETS",
     "Local elections in 22 cities and counties Sat, plus a nuclear-power "
     "referendum; China sent 33 warplanes and 8 warships around the island. "
     "(Reports)",
     121.6, 25.0, "ballot", "TAIWAN"),
    ("VICTORIA TURNS BLUE",
     "Australia's conservatives win a landslide in Victoria, ending 12 "
     "years of Labor; Jess Wilson to be the state's first popularly elected "
     "female premier. (Reports)",
     145.0, -37.8, "chart-up", "VICTORIA"),
    ("RUSSIA CLAIMS 1,246 DRONES DOWN",
     "Moscow says air defences shot down 1,246 Ukrainian drones overnight, "
     "400+ aimed at Moscow - a record claim, unverified; Kyiv offers a "
     "Black Sea ceasefire. (Reuters)",
     37.6, 55.8, "shield", "MOSCOW"),
    ("MSF STAFF KILLED IN GAZA",
     "Israeli strike kills 2 MSF staff outside a Gaza City clinic late "
     "Fri; MSF says 17 of its staff now killed in Gaza; army acknowledges "
     "the strike. (MSF)",
     34.5, 31.5, "candle", "GAZA"),
    ("GERMANY PASSES 556BN BUDGET",
     "Bundestag approves a record 2027 budget, 317-260, with 210.4bn euros "
     "in new borrowing - the second-highest since WWII. (Reports)",
     13.4, 52.5, "chart-up", "BERLIN"),
    ("KENYA CULT LEADER GUILTY",
     "Court finds Paul Mackenzie guilty of manslaughter of 123 followers "
     "he told to fast to death in Shakahola forest. (Reports)",
     39.7, -3.5, "lock", "SHAKAHOLA"),
    ("PERU CHOPPER CRASH KILLS 8",
     "Air Force helicopter crashes in the remote VRAEM valley on a rescue "
     "mission; 8 dead, pilot the sole survivor. (Reports)",
     -74.0, -12.0, "plane", "VRAEM"),
    ("SPAIN VOTES SUNDAY",
     "Snap general election Sun; final polls put the conservative PP ahead "
     "of Sanchez's Socialists, far-right Vox third. (Reports)",
     -3.7, 40.4, "flag", "MADRID"),
    ("STOCKS REBOUND ON AI CALM",
     "S&P 500 jumps 1.6% to 7,297, Shanghai +3.73%, as AI-profit fears "
     "ease; Brent holds near $91, gold $3,668.50. (Reports)",
     -74.0, 40.7, "coin", "NEW YORK"),
    ("US DISABLES IRAN-BLOCKADE SHIP",
     "US forces disable the Palau-flagged Pacific Archer in the Gulf of "
     "Oman, saying it tried to breach the Iran blockade; Tehran vows to "
     "break the blockade. (Reports)",
     57.0, 24.0, "ship", "GULF OF OMAN"),
    ("ARGENTINA BANS MONEY PRINTING",
     "Congress bars the central bank from printing money to fund the "
     "government, enshrining a pillar of Milei's anti-inflation fight. (AP)",
     -58.4, -34.6, "chart-down", "BUENOS AIRES"),
    ("EBOLA VACCINE TRIAL STARTS",
     "Uganda begins Africa's first trial of an mRNA vaccine against the "
     "Bundibugyo Ebola strain. (Reports)",
     32.6, 0.3, "cross", "UGANDA"),
]

LISTED = [
    "Yemen govt forces report 779 strikes on Houthi positions in hours. (Reports)",
    "UN: hunger to deepen in 16 countries over six months; Sudan, Yemen gravest. (UN)",
    "Netanyahu offers Eisenkot a rotating premiership in coalition talks. (Reports)",
    "Canada's top court largely upholds Quebec religious-symbols ban. (Reports)",
    "Myanmar airstrike on a wedding venue kills about 20, witnesses say. (Reports)",
    "Tribunal rejects Argentina's bid to halt Falklands oil drilling. (Reports)",
    "North Korean hackers launder $6.3bn crypto haul, researchers say. (Reports)",
    "Mexico files complaint over DEA tip lines. (Reports)",
    "Lula picks banker Trabuco as finance minister. (Reports)",
    "UK energy bills to rise 26% in January. (Reports)",
    "S&P cuts France's outlook. (Reports)",
    "South Sudan voter registration closes; 141,600 registered in Eastern Equatoria; polls 11 Feb 2027. (Reports)",
    "WHO: measles progress has stalled worldwide. (WHO)",
    "Two American Airlines jets clip wingtips in Washington. (Reports)",
    "Zelensky criticises Trump's 'friendship' with Putin. (Reports)",
    "Pentagon denies cyberattack on Air Force cloud. (Reports)",
    "Canary Islands: at least 8 bodies found on migrant boat. (Reports)",
    "383,000 displaced in Sudan's Kordofan, aid groups say. (Reports)",
    "China unveils defence-education plan; Japan holds missile training in India. (Reports)",
    "Leeds beat Coventry 3-0; Forest edged Chelsea 3-2 on Friday. (Reports)",
]

NUMBERS = [
    ("1,246", "DRONES MOSCOW CLAIMS DOWN"),
    ("4-0", "BRENTFORD AT MAN UTD"),
    ("556BN", "GERMAN 2027 BUDGET EUR"),
    ("123", "MACKENZIE VICTIMS"),
    ("33", "WARPLANES AROUND TAIWAN"),
]

LEAD_HEADLINE = "RIYADH MISSILE DOWNED"
LEAD_SUMMARY = ("Saudi defences intercept a Houthi cruise missile aimed at "
                "Riyadh Sat, the third weapon type in 72 hours; 726 strikes "
                "in a day, 121 Houthis killed or hurt.")

# Dotted world map: 29 rows, lat 87.5 down to -52.5 in 5-degree steps;
# 72 columns, lon -177.5 to 177.5. Each entry lists inclusive column
# ranges that are land. Column = round((lon + 180) / 5).
LAND = [
    [(19, 20), (24, 30)],
    [(12, 24), (25, 32), (38, 40)],
    [(3, 8), (12, 24), (25, 31), (56, 71)],
    [(3, 9), (13, 26), (39, 42), (43, 71)],
    [(4, 10), (13, 27), (37, 42), (43, 71)],
    [(5, 10), (14, 28), (31, 33), (37, 41), (43, 71)],
    [(7, 10), (15, 30), (35, 36), (37, 40), (41, 70)],
    [(15, 31), (35, 36), (36, 42), (43, 70)],
    [(11, 23), (24, 25), (36, 43), (44, 58), (58, 66), (64, 65)],
    [(11, 22), (36, 43), (41, 44), (51, 60), (64, 67)],
    [(11, 24), (34, 43), (44, 48), (49, 53), (54, 62), (64, 66)],
    [(11, 25), (34, 44), (45, 49), (50, 55), (55, 62)],
    [(13, 18), (24, 25), (34, 45), (46, 50), (51, 55), (55, 57)],
    [(13, 18), (35, 46), (47, 50), (52, 55), (56, 60)],
    [(17, 19), (36, 46), (52, 55), (57, 61)],
    [(17, 20), (37, 46), (58, 62)],
    [(20, 24), (38, 46), (59, 64)],
    [(19, 25), (38, 46), (60, 66)],
    [(18, 25), (38, 46), (61, 68), (68, 71)],
    [(18, 26), (38, 46), (62, 68)],
    [(18, 27), (38, 46), (62, 65)],
    [(18, 28), (38, 46), (44, 46), (62, 67)],
    [(19, 28), (38, 45), (44, 45), (62, 68)],
    [(19, 28), (38, 45), (62, 68)],
    [(20, 27), (38, 44), (62, 67), (69, 71)],
    [(20, 26), (39, 43), (63, 66), (69, 70)],
    [(21, 25), (69, 70)],
    [(21, 24)],
    [(22, 24)],
]

# ---------------------------------------------------------------- pictograms
# Each draws inside a square of side s with top-left (x, y).
def draw_icon(cv, kind, x, y, s, c):
    cx, cy = x + s // 2, y + s // 2
    if kind == "fire":
        cv.poly([(cx, y + 2), (cx + s * 0.32, y + s * 0.45),
                 (cx + s * 0.18, y + s * 0.62), (cx + s * 0.42, y + s * 0.95),
                 (cx - s * 0.42, y + s * 0.95), (cx - s * 0.18, y + s * 0.62),
                 (cx - s * 0.32, y + s * 0.45)], (220, 80, 30))
        cv.poly([(cx, y + s * 0.45), (cx + s * 0.16, y + s * 0.68),
                 (cx + s * 0.22, y + s * 0.9), (cx - s * 0.22, y + s * 0.9),
                 (cx - s * 0.16, y + s * 0.68)], (250, 200, 40))
    elif kind == "missile":
        cv.thick_line(x + s * 0.2, y + s * 0.8, x + s * 0.75, y + s * 0.25, 3, c)
        cv.poly([(x + s * 0.75, y + s * 0.25), (x + s * 0.98, y + s * 0.02),
                 (x + s * 0.82, y + s * 0.42)], c)
        cv.poly([(x + s * 0.2, y + s * 0.8), (x + s * 0.05, y + s * 0.85),
                 (x + s * 0.28, y + s * 0.62)], c)
        cv.poly([(x + s * 0.2, y + s * 0.8), (x + s * 0.15, y + s * 0.95),
                 (x + s * 0.38, y + s * 0.72)], c)
        cv.circle(x + s * 0.14, y + s * 0.86, 2, (220, 80, 30))
    elif kind == "ball":
        cv.circle(cx, cy, s * 0.42, WHITE)
        cv.ring(cx, cy, s * 0.42, c)
        cv.poly([(cx, cy - 5), (cx + 5, cy - 1), (cx + 3, cy + 5),
                 (cx - 3, cy + 5), (cx - 5, cy - 1)], c)
        cv.line(cx, cy - 5, cx, y + 2, c)
        cv.line(cx + 5, cy - 1, x + s - 2, cy - 2, c)
        cv.line(cx + 3, cy + 5, x + s - 4, y + s - 3, c)
        cv.line(cx - 3, cy + 5, x + 4, y + s - 3, c)
        cv.line(cx - 5, cy - 1, x + 2, cy - 2, c)
    elif kind == "ballot":
        cv.rect(x + 3, y + 3, s - 6, s - 6, WHITE)
        cv.rect(x + 3, y + 3, s - 6, 2, c)
        cv.rect(x + 3, y + s - 5, s - 6, 2, c)
        cv.rect(x + 3, y + 3, 2, s - 6, c)
        cv.rect(x + s - 5, y + 3, 2, s - 6, c)
        cv.thick_line(x + s * 0.2, y + s * 0.55, x + s * 0.42, y + s * 0.78, 2, RED)
        cv.thick_line(x + s * 0.42, y + s * 0.78, x + s * 0.85, y + s * 0.25, 2, RED)
    elif kind in ("chart-up", "chart-down"):
        cv.hline(x + 3, y + s - 4, s - 6, c)
        cv.vline(x + 3, y + 3, s - 6, c)
        if kind == "chart-up":
            pts = [(x + 6, y + s - 10), (x + s * 0.35, y + s * 0.6),
                   (x + s * 0.55, y + s * 0.7), (x + s - 6, y + 6)]
        else:
            pts = [(x + 6, y + 8), (x + s * 0.35, y + s * 0.4),
                   (x + s * 0.55, y + s * 0.3), (x + s - 6, y + s - 8)]
        for a, b in zip(pts, pts[1:]):
            cv.thick_line(a[0], a[1], b[0], b[1], 2, RED if kind == "chart-down" else (30, 130, 60))
        ex, ey = pts[-1]
        cv.poly([(ex, ey), (ex - 7, ey + 1), (ex - 1, ey + 7)],
                RED if kind == "chart-down" else (30, 130, 60))
    elif kind == "shield":
        cv.poly([(cx, y + 2), (cx + s * 0.42, y + s * 0.18),
                 (cx + s * 0.42, y + s * 0.6), (cx, y + s - 3),
                 (cx - s * 0.42, y + s * 0.6), (cx - s * 0.42, y + s * 0.18)], c)
        cv.thick_line(cx - s * 0.18, cy, cx - s * 0.04, cy + s * 0.14, 2, WHITE)
        cv.thick_line(cx - s * 0.04, cy + s * 0.14, cx + s * 0.22, cy - s * 0.16, 2, WHITE)
    elif kind == "candle":
        cv.circle(cx, y + 6, 4, (250, 180, 40))
        cv.rect(cx - 1, y + 11, 2, 4, c)
        cv.rect(cx - 5, y + 15, 10, s - 18, WHITE)
        cv.rect(cx - 5, y + 15, 10, 2, c)
        cv.rect(cx - 5, y + s - 5, 10, 2, c)
        cv.rect(cx - 5, y + 15, 2, s - 18, c)
        cv.rect(cx + 3, y + 15, 2, s - 18, c)
    elif kind == "lock":
        cv.ring(cx, y + 10, 6, c)
        cv.rect(cx - 6, y + 4, 12, 8, CREAM)
        cv.rect(cx - 6, y + 10, 12, 2, c)
        cv.rect(cx - 9, y + 13, 18, s - 16, c)
        cv.circle(cx, y + 20, 2, GOLD)
        cv.rect(cx - 1, y + 20, 2, 5, GOLD)
    elif kind == "plane":
        cv.poly([(x + 4, cy), (x + s - 4, cy - 4), (x + s - 2, cy),
                 (x + s - 4, cy + 4)], c)
        cv.poly([(cx - 2, cy - 3), (cx + 6, cy - 14), (cx + 10, cy - 3)], c)
        cv.poly([(cx - 6, cy + 2), (cx + 2, cy + 12), (cx + 6, cy + 2)], c)
        cv.poly([(x + 2, cy - 2), (x + 8, cy - 6), (x + 10, cy - 1)], c)
    elif kind == "flag":
        cv.vline(x + 6, y + 3, s - 6, c)
        cv.poly([(x + 6, y + 4), (x + s - 3, y + 8), (x + s - 8, y + 13),
                 (x + s - 3, y + 18), (x + 6, y + 20)], RED)
    elif kind == "coin":
        cv.circle(cx, cy, s * 0.42, GOLD)
        cv.ring(cx, cy, s * 0.42, (150, 115, 20))
        cv.text_centred(cx, cy - 4, "$", 1, (120, 90, 10), spacing=0)
    elif kind == "ship":
        cv.poly([(x + 3, cy + 2), (x + s - 3, cy + 2), (x + s - 7, y + s - 4),
                 (x + 7, y + s - 4)], c)
        cv.vline(cx, y + 5, s - 14, c)
        cv.poly([(cx, y + 5), (cx + s * 0.32, y + s * 0.45), (cx, y + s * 0.45)], WHITE)
        cv.rect(cx, y + 5, s * 0.32, 1, c)
    elif kind == "cross":
        cv.circle(cx, cy, s * 0.42, WHITE)
        cv.ring(cx, cy, s * 0.42, c)
        cv.rect(cx - 3, cy - 9, 6, 18, RED)
        cv.rect(cx - 9, cy - 3, 18, 6, RED)

# ------------------------------------------------------------------- layout
GRID_X0, GRID_Y0 = 24, 200
CELL_W, CELL_H, CELL_GX, CELL_GY = 188, 136, 8, 6
MAP_X0, MAP_Y0, MAP_W, MAP_H = 24, 640, 640, 152
KEY_X0 = 684
STRIP_Y0, STRIP_H = 800, 52
LISTED_Y0, LISTED_H = 864, 114


def project(lon, lat):
    x = MAP_X0 + (lon + 180.0) / 360.0 * MAP_W
    y = MAP_Y0 + (85.0 - lat) / 145.0 * MAP_H
    return x, y


def audit(cv):
    """Wrap audit: every text must fit its box; report line counts."""
    problems = []

    def check(label, lines, limit):
        n = len(lines)
        print("AUDIT %-28s %d line(s) (max %d)" % (label, n, limit))
        if n > limit:
            problems.append("%s wraps to %d lines (max %d)" % (label, n, limit))

    lead = cv.wrap(LEAD_SUMMARY, 2, 928, spacing=0)
    check("lead summary", lead, 2)
    for i, (head, summ, _lon, _lat, _icon, _key) in enumerate(PICTURED, 1):
        check("headline %02d" % i, cv.wrap(head, 2, CELL_W - 4), 3)
        check("summary %02d" % i, cv.wrap(summ, 1, CELL_W - 4, spacing=0), 5)
        hl = len(cv.wrap(head, 2, CELL_W - 4))
        sl = len(cv.wrap(summ, 1, CELL_W - 4, spacing=0))
        if 44 + hl * 16 + 4 + sl * 8 > CELL_H:
            problems.append("cell %02d vertical overflow" % i)
    for j, item in enumerate(LISTED, 16):
        check("listed %02d" % j,
              cv.wrap("%d. %s" % (j, item), 1, 480, spacing=0), 2)
    # listed column heights
    for half, col in enumerate((LISTED[:10], LISTED[10:])):
        total = 0
        for k, item in enumerate(col):
            n = len(cv.wrap("%d. %s" % (16 + half * 10 + k, item), 1, 480,
                            spacing=0))
            total += n * 8 + (2 if k else 0)
        print("AUDIT listed column %d height %dpx (max %d)"
              % (half + 1, total, LISTED_H))
        if total > LISTED_H:
            problems.append("listed column %d too tall: %d" % (half + 1, total))
    if problems:
        for p in problems:
            print("AUDIT FAIL: " + p, file=sys.stderr)
        raise SystemExit("wrap audit failed")
    print("AUDIT OK: all text fits, zero overflows")


def render():
    cv = Canvas(W, H, CREAM)
    # page frame
    cv.rect(0, 0, W, 2, NAVY)
    cv.rect(0, H - 2, W, 2, NAVY)

    # ---- masthead
    cv.text_centred(W // 2, 28, "THE WORLD TODAY", 5, NAVY)
    cv.hline(24, 66, 976, NAVY)
    cv.text(24, 72, "No. 334", 2, NAVY)
    cv.text_centred(W // 2, 72, "SUNDAY 29 NOVEMBER 2026", 2, NAVY)
    w35 = cv.text_w("35 STORIES", 2)
    cv.text(1000 - w35, 72, "35 STORIES", 2, NAVY)
    cv.hline(24, 94, 976, NAVY)

    # ---- red lead banner
    cv.rect(24, 104, 976, 84, RED)
    cv.text(40, 114, LEAD_HEADLINE, 3, WHITE)
    y = 146
    for line in cv.wrap(LEAD_SUMMARY, 2, 928, spacing=0):
        cv.text(40, y, line, 2, WHITE, spacing=0)
        y += 16

    # ---- pictured 5x3 grid
    for idx, (head, summ, _lon, _lat, icon, _key) in enumerate(PICTURED):
        row, col = divmod(idx, 5)
        cx = GRID_X0 + col * (CELL_W + CELL_GX)
        cy = GRID_Y0 + row * (CELL_H + CELL_GY)
        cv.rect(cx, cy, CELL_W, CELL_H, (255, 251, 240))
        cv.rect(cx, cy, CELL_W, 1, NAVY_SOFT)
        draw_icon(cv, icon, cx + 4, cy + 4, 32, NAVY)
        hy = cy + 44
        for line in cv.wrap(head, 2, CELL_W - 4):
            cv.text(cx + 2, hy, line, 2, NAVY)
            hy += 16
        sy = hy + 4
        for line in cv.wrap(summ, 1, CELL_W - 4, spacing=0):
            cv.text(cx + 2, sy, line, 1, INK, spacing=0)
            sy += 8

    # ---- dotted world map + numbered dots + key
    cv.text(24, 626, "WHERE IT HAPPENED", 1, GREY, spacing=0)
    for r, ranges in enumerate(LAND):
        lat = 87.5 - 5 * r
        for lo, hi in ranges:
            for c in range(lo, hi + 1):
                lon = -177.5 + 5 * c
                dx, dy = project(lon, lat)
                cv.rect(int(dx), int(dy), 2, 2, NAVY_SOFT)
    # badge positions with simple repulsion for collisions
    dots = [project(lon, lat) for (_h, _s, lon, lat, _i, _k) in PICTURED]
    badges = [[dx + 12, dy - 12] for dx, dy in dots]
    for _ in range(60):
        moved = False
        for i in range(len(badges)):
            for j in range(i + 1, len(badges)):
                bx, by = badges[i]
                cx2, cy2 = badges[j]
                ddx, ddy = cx2 - bx, cy2 - by
                d2 = ddx * ddx + ddy * ddy
                if d2 < 26 * 26 and d2 > 0:
                    d = d2 ** 0.5
                    push = (26 - d) / 2
                    ux, uy = ddx / d, ddy / d
                    badges[i][0] -= ux * push
                    badges[i][1] -= uy * push
                    badges[j][0] += ux * push
                    badges[j][1] += uy * push
                    moved = True
        if not moved:
            break
    for (dx, dy), (bx, by), (_h, _s, _lon, _lat, _i, _k) in zip(
            dots, badges, PICTURED):
        bx = max(MAP_X0 + 10, min(MAP_X0 + MAP_W - 10, bx))
        by = max(MAP_Y0 + 10, min(MAP_Y0 + MAP_H - 10, by))
        cv.line(int(dx), int(dy), int(bx), int(by), NAVY)
        cv.circle(int(dx), int(dy), 3, RED)
    for n, (bx, by) in enumerate(badges, 1):
        r = 8 if n >= 10 else 7
        cv.circle(int(bx), int(by), r, NAVY)
        cv.text_centred(int(bx), int(by) - 4, str(n), 1, WHITE, spacing=0)
    # key
    ky = MAP_Y0
    for n, (_h, _s, _lon, _lat, _i, key) in enumerate(PICTURED, 1):
        cv.text(KEY_X0, ky, "%d. %s" % (n, key), 1, INK, spacing=0)
        ky += 10

    # ---- by-the-numbers strip
    bw = (976 - 4 * 6) // 5
    for i, (fig, label) in enumerate(NUMBERS):
        bx = 24 + i * (bw + 6)
        cv.rect(bx, STRIP_Y0, bw, STRIP_H, (255, 251, 240))
        cv.rect(bx, STRIP_Y0, bw, 1, NAVY)
        cv.rect(bx, STRIP_Y0 + STRIP_H - 1, bw, 1, NAVY)
        cv.text_centred(bx + bw // 2, STRIP_Y0 + 8, fig, 3, RED)
        cv.text_centred(bx + bw // 2, STRIP_Y0 + 34, label, 1, NAVY, spacing=0)

    # ---- listed 20 (two columns of ten)
    cv.hline(24, LISTED_Y0 - 8, 976, NAVY)
    for half, col in enumerate((LISTED[:10], LISTED[10:])):
        lx = 24 + half * 496
        ly = LISTED_Y0
        for k, item in enumerate(col):
            for line in cv.wrap("%d. %s" % (16 + half * 10 + k, item),
                                1, 480, spacing=0):
                cv.text(lx, ly, line, 1, INK, spacing=0)
                ly += 8
            ly += 2

    # ---- footer
    cv.text_centred(W // 2, 990,
                    "THE WORLD TODAY - SUNDAY 29 NOVEMBER 2026 - 35 STORIES",
                    1, NAVY)
    return cv


def main():
    cv = Canvas(W, H, CREAM)
    audit(cv)
    page = render()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    png = write_png(path, page)
    digest = hashlib.sha256(png).hexdigest()
    # Self-check the file we just wrote: re-read it from disk, confirm the
    # IHDR really says 1024x1024 RGB, confirm the 1 MiB cap, and confirm the
    # bytes on disk hash exactly to what we generated in memory.
    with open(path, "rb") as f:
        on_disk = f.read()
    if on_disk[:8] != b"\x89PNG\r\n\x1a\n":
        raise SystemExit("self-check failed: bad PNG signature on disk")
    w, h, depth, ctype = struct.unpack(">IIBB", on_disk[16:26])
    if (w, h, depth, ctype) != (1024, 1024, 8, 2):
        raise SystemExit(
            "self-check failed: IHDR is %dx%d depth=%d type=%d"
            % (w, h, depth, ctype))
    if len(on_disk) > 1024 * 1024:
        raise SystemExit("self-check failed: entry.png is %d bytes (>1 MiB)"
                         % len(on_disk))
    if hashlib.sha256(on_disk).hexdigest() != digest:
        raise SystemExit("self-check failed: on-disk hash differs")
    print("SELF-CHECK OK: 1024x1024 RGB, %d bytes, hash matches" % len(on_disk))
    print("ENTRY %s sha256=%s size=%d bytes" % (path, digest, len(png)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
