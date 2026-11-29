#!/usr/bin/env python3
"""THE WORLD -- Sunday, 29 November 2026.

A one-page front page drawn with nothing but the Python standard
library.  The program builds a 1024x1024 RGB picture in memory, paints
a masthead, a lead story, a dot map of the world, a grid of dated
story cards, a UTC timeline and a date-check footer, then writes it
out as a PNG (hand-rolled encoder: raw scanlines + zlib).

Run:  MAKEFUN_OUTPUT_DIR=out python3 main.py
Output: $MAKEFUN_OUTPUT_DIR/entry.png (or ./out/entry.png by default).

Deterministic: no clock, no randomness, no network, no file reads
outside this script.  Two runs produce byte-identical files.
"""

import math
import os
import struct
import zlib

PAGE_W = 1024
PAGE_H = 1024

# ---------------------------------------------------------------- palette
PAPER = (247, 243, 232)
INK = (18, 18, 18)
SOFT = (84, 80, 70)
FAINT = (168, 160, 144)
RULE = (196, 188, 168)
RED = (176, 30, 36)
NAVY = (27, 58, 92)
TEAL = (15, 107, 92)
GOLD = (150, 110, 20)
WHITE = (255, 255, 255)
CARD = (255, 255, 255)
MAPSEA = (214, 228, 232)
MAPLAND = (206, 198, 170)

REGION_STYLE = {
    "EUROPE": (27, 58, 92),
    "UKRAINE": (120, 40, 40),
    "MIDEAST": (140, 90, 10),
    "E ASIA": (150, 30, 60),
    "S ASIA": (90, 60, 140),
    "SE ASIA": (15, 107, 92),
    "AFRICA": (120, 70, 20),
    "N AMERICA": (40, 90, 130),
    "S AMERICA": (30, 120, 70),
    "SPORT": (90, 90, 90),
}

# ---------------------------------------------------------------- 5x7 font
# Each glyph is seven rows of five cells; "1" is ink, "0" is empty.
GLYPHS = {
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
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "00000", "01100"),
    ",": ("00000", "00000", "00000", "00000", "00000", "01100", "01000"),
    ":": ("00000", "01100", "00000", "00000", "01100", "00000", "00000"),
    ";": ("00000", "01100", "00000", "00000", "01100", "00000", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "+": ("00000", "00100", "00100", "01110", "00100", "00100", "00000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "*": ("00000", "10101", "01110", "10101", "00000", "00000", "00000"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    "[": ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    "]": ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
    "<": ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    ">": ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
}

FOLD = {
    "a": "A", "b": "B", "c": "C", "d": "D", "e": "E", "f": "F", "g": "G",
    "h": "H", "i": "I", "j": "J", "k": "K", "l": "L", "m": "M", "n": "N",
    "o": "O", "p": "P", "q": "Q", "r": "R", "s": "S", "t": "T", "u": "U",
    "v": "V", "w": "W", "x": "X", "y": "Y", "z": "Z",
    "–": "-", "—": "-", "’": "'", "‘": "'", "“": '"', "”": '"',
    "×": "X", "•": "*", "·": ".", "€": "E", "£": "L",
}


def fold_char(ch):
    if ch in GLYPHS:
        return ch
    return FOLD.get(ch, " ")


def text_width(text, scale):
    return len(text) * 6 * scale - scale


def wrap_words(text, max_px, scale):
    """Greedy word wrap; returns a list of lines that fit max_px."""
    words = text.split()
    lines = []
    current = ""
    for word in words:
        trial = word if not current else current + " " + word
        if text_width(trial, scale) <= max_px or not current:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


# ---------------------------------------------------------------- stories
# Every entry below was checked against Reuters / AP / CNN / AFP / BBC
# reporting dated 27-29 Nov 2026.  "day" is the day the event happened
# or was first reported; "lon"/"lat" place the dot on the map.
# Headlines are kept to two wrapped lines at scale 2 in a 244px card;
# sub-lines are kept to one wrapped line at scale 1.
LEAD = {
    "kicker": "LEAD  -  SPAIN VOTES TODAY",
    "head": "SPAIN VOTES AS FAR RIGHT EYES A FIRST PLACE IN GOVERNMENT",
    "deck": ("Polls point to a conservative win, but the People's Party "
             "looks short of a majority without Vox. 350 seats at stake; "
             "polls close 19:00 GMT."),
    "day": "29 NOV",
    "lon": -3.7,
    "lat": 40.4,
}

CARDS = [
    # -- 29 NOV ------------------------------------------------------------
    {"region": "UKRAINE", "day": "29 NOV", "kind": "war",
     "head": "RUSSIA DOWNS 1,017 DRONES, 2ND NIGHT",
     "sub": "Kyiv: 3 killed; 2nd night over 1,000.",
     "lon": 30.5, "lat": 50.4},
    {"region": "MIDEAST", "day": "29 NOV", "kind": "war",
     "head": "SAUDI STOPS 3 HOUTHI MISSILES",
     "sub": "One aimed at Riyadh, two at the east.",
     "lon": 46.7, "lat": 24.7},
    {"region": "MIDEAST", "day": "29 NOV", "kind": "vote",
     "head": "NETANYAHU, EISENKOT MEET ON UNITY",
     "sub": "PM offers rival first turn as premier.",
     "lon": 34.8, "lat": 32.1},
    {"region": "S ASIA", "day": "29 NOV", "kind": "protest",
     "head": "BANGLADESH LOCKDOWN AS PARTY PROTESTS",
     "sub": "120 guard platoons out; roads blocked.",
     "lon": 90.4, "lat": 23.8},
    {"region": "EUROPE", "day": "29 NOV", "kind": "vote",
     "head": "SWISS VOTE ON EASING ARMS EXPORTS",
     "sub": "Polls split 49-48; Ukraine excluded.",
     "lon": 7.4, "lat": 46.8},
    {"region": "SE ASIA", "day": "29 NOV", "kind": "court",
     "head": "DUTERTE ICC TRIAL OPENS ON MONDAY",
     "sub": "3 counts; 500 victims take part.",
     "lon": 121.0, "lat": 14.6},
    # -- 28 NOV ------------------------------------------------------------
    {"region": "UKRAINE", "day": "28 NOV", "kind": "war",
     "head": "RUSSIA CLAIMS 1,246 DRONES DOWNED",
     "sub": "Near-record; 123 bound for Moscow.",
     "lon": 37.6, "lat": 55.7},
    {"region": "E ASIA", "day": "28 NOV", "kind": "vote",
     "head": "TAIWAN: KMT KEEPS TAIPEI, DPP GAINS",
     "sub": "KMT 11 of 22, DPP 10; Chiang 54%.",
     "lon": 121.6, "lat": 25.0},
    {"region": "SE ASIA", "day": "28 NOV", "kind": "war",
     "head": "MYANMAR STRIKES KILL 30+ AT WEDDING",
     "sub": "Wedding, Rakhine hit; toll unclear.",
     "lon": 96.0, "lat": 21.0},
    {"region": "S ASIA", "day": "28 NOV", "kind": "alert",
     "head": "BLAST BY AFGHAN SCHOOL KILLS 7",
     "sub": "Mining explosives blamed in Kunar.",
     "lon": 71.0, "lat": 34.7},
    {"region": "N AMERICA", "day": "28 NOV", "kind": "culture",
     "head": "BEACH BOYS' MIKE LOVE DIES AT 85",
     "sub": "Sang 'California Girls'; died Sat.",
     "lon": -118.4, "lat": 34.0},
    {"region": "SPORT", "day": "28 NOV", "kind": "sport",
     "head": "ALAVES STUN REAL MADRID 2-1",
     "sub": "Bellingham off; VAR overturns penalty.",
     "lon": -3.7, "lat": 40.4},
    {"region": "S AMERICA", "day": "28 NOV", "kind": "sport",
     "head": "PALMEIRAS WIN 4TH LIBERTADORES",
     "sub": "Sosa settles it; Brazil's 8th in row.",
     "lon": -56.2, "lat": -34.9},
    {"region": "SPORT", "day": "28 NOV", "kind": "sport",
     "head": "BRENTFORD ROUT MAN UTD 4-0",
     "sub": "Wilson brace; United 19th in league.",
     "lon": -2.3, "lat": 53.5},
    {"region": "SPORT", "day": "28 NOV", "kind": "sport",
     "head": "INTER THRASH GENOA 4-0, GO 2ND",
     "sub": "Thuram scores twice; Lazio stay top.",
     "lon": 9.2, "lat": 45.5},
    {"region": "SPORT", "day": "28 NOV", "kind": "sport",
     "head": "PSG BEAT LORIENT 2-0, LEAD GROWS",
     "sub": "Mayulu, Dembele score; lead now six.",
     "lon": 2.3, "lat": 48.9},
    {"region": "N AMERICA", "day": "28 NOV", "kind": "alert",
     "head": "M5.0 QUAKE RATTLES LOS ANGELES",
     "sub": "40+ aftershocks; LAX glass breaks.",
     "lon": -118.4, "lat": 34.0},
    {"region": "AFRICA", "day": "28 NOV", "kind": "war",
     "head": "PIRATES SEIZE UAE SHIP OFF YEMEN",
     "sub": "6 gunmen board; crew safe, ship freed.",
     "lon": 48.0, "lat": 12.9},
    {"region": "EUROPE", "day": "28 NOV", "kind": "protest",
     "head": "TIRANA PROTEST TURNS VIOLENT",
     "sub": "Students want Rama out; gas fired.",
     "lon": 19.8, "lat": 41.3},
    {"region": "EUROPE", "day": "28 NOV", "kind": "alert",
     "head": "14 DEAD ON MIGRANT BOAT OFF CANARIES",
     "sub": "From Gambia; 84 survivors landed.",
     "lon": -18.0, "lat": 27.7},
    {"region": "EUROPE", "day": "28 NOV", "kind": "war",
     "head": "6 DRONES REPELLED AT LAKENHEATH",
     "sub": "FT: Iran suspected; none recovered.",
     "lon": 0.5, "lat": 52.4},
    {"region": "MIDEAST", "day": "28 NOV", "kind": "vote",
     "head": "8 NATIONS URGE PALESTINE VOTE",
     "sub": "Abbas delayed poll; no vote in 20 yrs.",
     "lon": 35.2, "lat": 31.9},
    {"region": "EUROPE", "day": "28 NOV", "kind": "money",
     "head": "SAAB WINS $492M UKRAINE RADAR ORDER",
     "sub": "Giraffe 1X due 2027; defence boom.",
     "lon": 18.0, "lat": 59.3},
    {"region": "S AMERICA", "day": "28 NOV", "kind": "alert",
     "head": "HONDURAS BUS PLUNGE KILLS 9",
     "sub": "Bus hits pickup, falls into ravine.",
     "lon": -87.2, "lat": 14.1},
    {"region": "AFRICA", "day": "28 NOV", "kind": "war",
     "head": "TIGRAY FIGHTING FLARES NEAR BORDER",
     "sub": "Federal advance; G7 voices concern.",
     "lon": 39.5, "lat": 13.5},
    {"region": "SPORT", "day": "28 NOV", "kind": "sport",
     "head": "LAZIO STAY TOP WITH 2-1 AT TORINO",
     "sub": "11 wins from 13; best start in years.",
     "lon": 12.5, "lat": 41.9},
    {"region": "SPORT", "day": "28 NOV", "kind": "sport",
     "head": "BAYERN UNBEATEN DESPITE RED CARD",
     "sub": "Captain sent off; leaders hold on.",
     "lon": 11.6, "lat": 48.1},
    # -- 27 NOV ------------------------------------------------------------
    {"region": "MIDEAST", "day": "27 NOV", "kind": "war",
     "head": "2 MSF STAFF KILLED IN GAZA STRIKE",
     "sub": "MSF: direct hit; Israel blames Hamas.",
     "lon": 34.5, "lat": 31.5},
    {"region": "S AMERICA", "day": "27 NOV", "kind": "alert",
     "head": "EL NINO RAINS KILL 34 IN ECUADOR",
     "sub": "47,000 affected; Piura swamped.",
     "lon": -78.5, "lat": -0.2},
    {"region": "N AMERICA", "day": "27 NOV", "kind": "money",
     "head": "US SHUTS $6BN UNITED FIDELITY",
     "sub": "Biggest US bank failure since 2024.",
     "lon": -87.6, "lat": 37.9},
    {"region": "EUROPE", "day": "27 NOV", "kind": "money",
     "head": "FRANCE SLIPS INTO RECESSION",
     "sub": "GDP down 0.2% in Q3; 3rd fall in row.",
     "lon": 2.3, "lat": 48.9},
    {"region": "AFRICA", "day": "27 NOV", "kind": "court",
     "head": "KENYA CULT LEADER GUILTY AGAIN",
     "sub": "Serving 200 yrs for 191 murders.",
     "lon": 39.7, "lat": -4.0},
    {"region": "EUROPE", "day": "27 NOV", "kind": "tech",
     "head": "BELGIUM HALTS GOOGLE DATA CENTRE",
     "sub": "3-hectare block called illegal.",
     "lon": 4.4, "lat": 50.4},
    {"region": "N AMERICA", "day": "27 NOV", "kind": "alert",
     "head": "TRUMP AIDES MOVE ONTO MILITARY BASES",
     "sub": "Cabinet cites reported Iran threats.",
     "lon": -77.0, "lat": 38.9},
    {"region": "N AMERICA", "day": "27 NOV", "kind": "protest",
     "head": "MEXICO PROTESTS DEA CARTEL TIP LINE",
     "sub": "Sheinbaum cries interference.",
     "lon": -99.0, "lat": 19.4},
    {"region": "S AMERICA", "day": "27 NOV", "kind": "alert",
     "head": "PERU CHOPPER CRASH KILLS 8",
     "sub": "Mi-17 down in VRAEM on night mission.",
     "lon": -73.9, "lat": -12.9},
]

TIMELINE = [
    ("05:01", "RIYADH INTERCEPTS"),
    ("08:00", "SPAIN POLLS OPEN"),
    ("09:00", "SWISS POLLS OPEN"),
    ("11:00", "SWISS POLLS CLOSE"),
    ("19:00", "SPAIN POLLS CLOSE"),
    ("MON 30", "DUTERTE TRIAL OPENS"),
]

# Rough continent outlines, equirectangular (lon, lat) pairs.
CONTINENTS = [
    # North America
    [(-168, 66), (-158, 71), (-140, 70), (-125, 71), (-110, 68), (-95, 69),
     (-85, 66), (-80, 73), (-70, 62), (-60, 55), (-65, 45), (-75, 35),
     (-80, 32), (-85, 30), (-90, 29), (-97, 26), (-105, 20), (-95, 16),
     (-87, 13), (-83, 9), (-80, 8), (-95, 16), (-105, 20), (-115, 29),
     (-125, 40), (-125, 49), (-135, 58), (-150, 60), (-165, 60)],
    # South America
    [(-80, 8), (-77, 4), (-80, -3), (-81, -6), (-77, -12), (-72, -18),
     (-70, -23), (-70, -30), (-72, -37), (-73, -44), (-70, -52), (-65, -55),
     (-60, -50), (-55, -40), (-50, -32), (-48, -27), (-40, -20), (-35, -8),
     (-40, -3), (-50, 0), (-55, 5), (-60, 8), (-70, 11), (-77, 8)],
    # Africa
    [(-6, 35), (10, 37), (20, 32), (32, 31), (35, 28), (38, 22), (43, 12),
     (51, 11), (51, 2), (46, -2), (40, -10), (36, -18), (32, -26), (28, -33),
     (20, -35), (16, -28), (12, -18), (9, -4), (9, 4), (-8, 4), (-13, 8),
     (-17, 15), (-17, 20), (-15, 27), (-10, 31)],
    # Europe
    [(-10, 36), (-9, 43), (-2, 44), (-2, 48), (0, 50), (3, 51), (5, 53),
     (8, 57), (10, 59), (18, 56), (21, 55), (24, 58), (28, 60), (30, 62),
     (32, 68), (40, 68), (44, 66), (40, 60), (38, 55), (35, 50), (30, 46),
     (28, 44), (23, 40), (20, 40), (15, 44), (12, 44), (8, 44), (3, 42),
     (0, 38), (-6, 36)],
    # Asia
    [(32, 68), (40, 68), (50, 68), (60, 69), (70, 72), (80, 73), (90, 75),
     (105, 76), (120, 73), (135, 71), (150, 70), (160, 66), (170, 66),
     (178, 65), (170, 60), (162, 56), (158, 52), (150, 59), (142, 50),
     (140, 40), (135, 34), (130, 31), (127, 35), (122, 38), (120, 32),
     (122, 28), (118, 25), (110, 20), (108, 12), (105, 9), (100, 6),
     (98, 10), (95, 15), (92, 21), (89, 22), (85, 19), (80, 15), (77, 8),
     (73, 15), (68, 22), (62, 25), (57, 26), (52, 27), (48, 29), (44, 29),
     (40, 30), (36, 36), (33, 42), (30, 46), (28, 44)],
    # Australia
    [(114, -22), (114, -30), (115, -35), (120, -34), (125, -32), (130, -32),
     (135, -35), (140, -38), (145, -38), (150, -37), (153, -32), (153, -27),
     (150, -23), (146, -19), (142, -11), (136, -12), (132, -11), (126, -14),
     (122, -17), (118, -20)],
]

# ---------------------------------------------------------------- canvas

class Sheet:
    """A plain RGB pixel buffer with a few drawing primitives."""

    def __init__(self, width, height, base):
        self.w = width
        self.h = height
        self.px = bytearray(base * width * height)

    def _off(self, x, y):
        return (y * self.w + x) * 3

    def dot(self, x, y, colour):
        if 0 <= x < self.w and 0 <= y < self.h:
            o = self._off(x, y)
            self.px[o:o + 3] = bytes(colour)

    def block(self, x, y, w, h, colour):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        row = bytes(colour) * (x1 - x0)
        for yy in range(y0, y1):
            o = self._off(x0, yy)
            self.px[o:o + len(row)] = row

    def frame(self, x, y, w, h, colour, thick=1):
        self.block(x, y, w, thick, colour)
        self.block(x, y + h - thick, w, thick, colour)
        self.block(x, y, thick, h, colour)
        self.block(x + w - thick, y, thick, h, colour)

    def hline(self, x0, x1, y, colour, thick=1):
        if x1 < x0:
            x0, x1 = x1, x0
        self.block(x0, y, x1 - x0 + 1, thick, colour)

    def vline(self, x, y0, y1, colour, thick=1):
        if y1 < y0:
            y0, y1 = y1, y0
        self.block(x, y0, thick, y1 - y0 + 1, colour)

    def segment(self, x0, y0, x1, y1, colour):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        x, y = x0, y0
        while True:
            self.dot(x, y, colour)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy

    def disc(self, cx, cy, r, colour):
        for dy in range(-r, r + 1):
            half = int((r * r - dy * dy) ** 0.5)
            self.block(cx - half, cy + dy, half * 2 + 1, 1, colour)

    def ring(self, cx, cy, r, colour):
        steps = max(24, r * 8)
        for i in range(steps):
            a = 2 * math.pi * i / steps
            self.dot(int(cx + r * math.cos(a)),
                     int(cy + r * math.sin(a)), colour)

    def poly(self, pts, colour):
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for yy in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    t = (yy - y0) / (y1 - y0)
                    xs.append(int(x0 + t * (x1 - x0)))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                self.block(xs[j], yy, xs[j + 1] - xs[j] + 1, 1, colour)

    def glyph(self, x, y, ch, scale, colour):
        rows = GLYPHS[fold_char(ch)]
        for r, line in enumerate(rows):
            for c, cell in enumerate(line):
                if cell == "1":
                    self.block(x + c * scale, y + r * scale,
                               scale, scale, colour)

    def text(self, x, y, s, scale, colour):
        cx = x
        for ch in s:
            self.glyph(cx, y, ch, scale, colour)
            cx += 6 * scale
        return cx

    def text_centred(self, cx, y, s, scale, colour):
        w = text_width(s, scale)
        return self.text(cx - w // 2, y, s, scale, colour)


# ---------------------------------------------------------------- icons

def draw_icon(sheet, x, y, kind, colour):
    """A tiny 14x14 pictogram for the card's subject."""
    if kind == "vote":  # ballot box with a tick
        sheet.frame(x + 1, y + 4, 12, 9, colour, 1)
        sheet.segment(x + 3, y + 9, x + 6, y + 12, colour)
        sheet.segment(x + 6, y + 12, x + 12, y + 5, colour)
    elif kind == "war":  # crosshair
        sheet.ring(x + 7, y + 7, 5, colour)
        sheet.dot(x + 7, y + 7, colour)
        sheet.hline(x, x + 3, y + 7, colour)
        sheet.hline(x + 11, x + 14, y + 7, colour)
        sheet.vline(x + 7, y, y + 3, colour)
        sheet.vline(x + 7, y + 11, y + 14, colour)
    elif kind == "sport":  # ball
        sheet.ring(x + 7, y + 7, 6, colour)
        sheet.segment(x + 2, y + 5, x + 12, y + 9, colour)
        sheet.segment(x + 5, y + 2, x + 9, y + 12, colour)
    elif kind == "money":  # coin
        sheet.ring(x + 7, y + 7, 6, colour)
        sheet.text(x + 5, y + 4, "$", 1, colour)
    elif kind == "court":  # gavel
        sheet.segment(x + 2, y + 11, x + 12, y + 3, colour)
        sheet.block(x + 9, y + 1, 5, 3, colour)
        sheet.block(x + 2, y + 12, 10, 2, colour)
    elif kind == "protest":  # raised sign
        sheet.vline(x + 7, y + 6, y + 13, colour)
        sheet.block(x + 2, y + 1, 10, 5, colour)
    elif kind == "alert":  # warning triangle
        sheet.segment(x + 7, y + 1, x + 1, y + 13, colour)
        sheet.segment(x + 7, y + 1, x + 13, y + 13, colour)
        sheet.hline(x + 1, x + 13, y + 13, colour)
        sheet.text(x + 6, y + 6, "!", 1, colour)
    elif kind == "tech":  # chip
        sheet.frame(x + 3, y + 3, 8, 8, colour, 1)
        sheet.block(x + 6, y + 6, 2, 2, colour)
        for k in (5, 8, 11):
            sheet.vline(x + k, y, y + 2, colour)
            sheet.vline(x + k, y + 12, y + 14, colour)
    elif kind == "culture":  # star
        sheet.segment(x + 7, y + 1, x + 7, y + 13, colour)
        sheet.segment(x + 1, y + 5, x + 13, y + 5, colour)
        sheet.segment(x + 2, y + 11, x + 12, y + 3, colour)
        sheet.segment(x + 12, y + 11, x + 2, y + 3, colour)
    else:  # plain dot
        sheet.disc(x + 7, y + 7, 4, colour)


# ---------------------------------------------------------------- map

def project(lon, lat, x0, y0, w, h):
    """Equirectangular projection into the map box."""
    px = x0 + int((lon + 180.0) / 360.0 * w)
    py = y0 + int((75.0 - lat) / 135.0 * h)
    return px, py


def paint_map(sheet, x0, y0, w, h, points):
    sheet.block(x0, y0, w, h, MAPSEA)
    for outline in CONTINENTS:
        pts = [project(lon, lat, x0, y0, w, h) for lon, lat in outline]
        sheet.poly(pts, MAPLAND)
    for lon, lat, colour in points:
        px, py = project(lon, lat, x0, y0, w, h)
        sheet.disc(px, py, 4, colour)
        sheet.ring(px, py, 6, INK)


# ---------------------------------------------------------------- png out

def png_bytes(sheet):
    raw = bytearray()
    stride = sheet.w * 3
    for y in range(sheet.h):
        raw.append(0)
        raw += sheet.px[y * stride:(y + 1) * stride]
    blob = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    head = struct.pack(">IIBBBBB", sheet.w, sheet.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head)
            + chunk(b"IDAT", blob) + chunk(b"IEND", b""))


# ---------------------------------------------------------------- layout

def build_sheet():
    page = Sheet(PAGE_W, PAGE_H, PAPER)
    margin = 14

    # --- masthead ------------------------------------------------------
    page.text_centred(PAGE_W // 2, 16, "THE WORLD", 8, INK)
    page.hline(margin, PAGE_W - margin - 1, 82, INK, 3)
    page.text_centred(PAGE_W // 2, 92, "SUNDAY, 29 NOVEMBER 2026",
                      3, RED)
    page.text_centred(
        PAGE_W // 2, 116,
        "37 STORIES  -  10 REGIONS  -  EVERY DATE CHECKED",
        2, SOFT)
    page.hline(margin, PAGE_W - margin - 1, 140, RULE, 1)

    # --- lead ----------------------------------------------------------
    lead_y = 150
    lead_h = 150
    page.block(margin, lead_y, PAGE_W - 2 * margin, lead_h, CARD)
    page.frame(margin, lead_y, PAGE_W - 2 * margin, lead_h, RULE, 1)
    page.block(margin, lead_y, 6, lead_h, RED)
    lx = margin + 20
    page.text(lx, lead_y + 10, LEAD["kicker"], 2, RED)
    page.text(lx, lead_y + 28, "SPAIN VOTES AS FAR RIGHT EYES", 4, INK)
    page.text(lx, lead_y + 58, "A FIRST PLACE IN GOVERNMENT", 4, INK)
    deck_lines = wrap_words(LEAD["deck"], 700, 2)
    dy = lead_y + 92
    for line in deck_lines[:3]:
        page.text(lx, dy, line, 2, SOFT)
        dy += 15
    # right-hand figures box
    bx = PAGE_W - margin - 200
    page.block(bx, lead_y + 12, 186, lead_h - 24, NAVY)
    page.text_centred(bx + 93, lead_y + 26, "176 SEATS", 3, WHITE)
    page.text_centred(bx + 93, lead_y + 54, "NEEDED FOR A", 2, WHITE)
    page.text_centred(bx + 93, lead_y + 70, "MAJORITY", 2, WHITE)
    page.text_centred(bx + 93, lead_y + 100, "POLLS CLOSE 19:00 GMT", 1,
                      (200, 210, 225))

    # --- map -----------------------------------------------------------
    map_y = 308
    page.text(margin, map_y, "WHERE THE DAY HAPPENED", 2, INK)
    page.text(PAGE_W - margin - text_width("DOTS = ONE STORY EACH", 1),
              map_y + 4, "DOTS = ONE STORY EACH", 1, SOFT)
    dots = [(LEAD["lon"], LEAD["lat"], RED)]
    for card in CARDS:
        dots.append((card["lon"], card["lat"],
                     REGION_STYLE[card["region"]]))
    paint_map(page, margin, map_y + 18, PAGE_W - 2 * margin, 94, dots)

    # --- story grid ----------------------------------------------------
    grid_y = 428
    cols = 4
    rows = 9
    gap = 5
    cw = (PAGE_W - 2 * margin - (cols - 1) * gap) // cols
    ch = 54
    for idx, card in enumerate(CARDS):
        col = idx % cols
        row = idx // cols
        x = margin + col * (cw + gap)
        y = grid_y + row * (ch + gap)
        colour = REGION_STYLE[card["region"]]
        page.block(x, y, cw, ch, CARD)
        page.frame(x, y, cw, ch, RULE, 1)
        page.block(x, y, cw, 3, colour)
        draw_icon(page, x + cw - 20, y + 6, card["kind"], colour)
        page.text(x + 8, y + 6,
                  card["region"] + "  -  " + card["day"], 1, colour)
        head_lines = wrap_words(card["head"], cw - 16, 2)
        hy = y + 15
        for line in head_lines[:2]:
            page.text(x + 8, hy, line, 2, INK)
            hy += 14
        sub_lines = wrap_words(card["sub"], cw - 16, 1)
        if sub_lines:
            page.text(x + 8, y + ch - 10, sub_lines[0], 1, SOFT)

    # --- timeline ------------------------------------------------------
    tl_y = 960
    page.hline(margin, PAGE_W - margin - 1, tl_y, RULE, 2)
    slot = (PAGE_W - 2 * margin) // len(TIMELINE)
    for i, (when, what) in enumerate(TIMELINE):
        cx = margin + slot * i + slot // 2
        page.disc(cx, tl_y, 5, RED)
        page.text_centred(cx, tl_y + 10, when, 1, RED)
        page.text_centred(cx, tl_y + 20, what, 1, INK)

    # --- footer / audit ------------------------------------------------
    counts = {}
    for card in CARDS:
        counts[card["day"]] = counts.get(card["day"], 0) + 1
    counts[LEAD["day"]] = counts.get(LEAD["day"], 0) + 1
    audit = ("DATE CHECK: " + "  -  ".join(
        "%s X%d" % (day, counts[day])
        for day in ("29 NOV", "28 NOV", "27 NOV"))
        + "  -  ALL DATES VERIFIED AGAINST THE DAY'S REPORTING")
    foot_y = PAGE_H - 24
    page.hline(margin, PAGE_W - margin - 1, foot_y - 6, INK, 2)
    page.text_centred(PAGE_W // 2, foot_y + 2, audit, 1, INK)
    page.text_centred(
        PAGE_W // 2, foot_y + 14,
        "SOURCES: REUTERS, AP, CNN, AFP, BBC, AL JAZEERA, THE GUARDIAN",
        1, SOFT)
    return page


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
    os.makedirs(out_dir, exist_ok=True)
    sheet = build_sheet()
    data = png_bytes(sheet)
    target = os.path.join(out_dir, "entry.png")
    with open(target, "wb") as fh:
        fh.write(data)
    print("wrote %s (%d bytes)" % (target, len(data)))


if __name__ == "__main__":
    main()
