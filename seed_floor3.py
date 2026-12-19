"""Factory 3: corridors, rooms and doors, in pixel coordinates on floor3.svg (1299 x 672).
Edit here, then run  python build_data.py"""
import json
import os

import graph_builder

FLOOR_ID = "f3"
FLOOR_NAME = "Factory 3"
IMAGE = "floor3.svg"
IMG_W, IMG_H = 1299, 672
ID_OFFSET = 2000

# --- corridors (the red lines on the plan) ---------------------------------
# two long east-west corridors (y=108 north, y=558 south) joined by five north-south corridors,
# plus short stubs to the stairs (north) and the exits (south)
CORRIDOR_NODES = {
    # north corridor y=108
    "T17": (17, 108), "T190": (190, 108), "T240": (240, 108), "T452": (452, 108), "T465": (465, 108),
    "T527": (527, 108), "T690": (690, 108), "T913": (913, 108), "T1053": (1053, 108), "T1140": (1140, 108),
    "T1250": (1250, 108),
    # south corridor y=558
    "B17": (17, 558), "B190": (190, 558), "B240": (240, 558), "B452": (452, 558), "B465": (465, 558),
    "B528": (528, 558), "B690": (690, 558), "B707": (707, 558), "B913": (913, 558), "B980": (980, 558),
    "B1140": (1140, 558), "B1262": (1262, 558),
    # stubs: stairs at the top, exits at the bottom
    "U190": (190, 2), "U452": (452, 2), "U527": (527, 2), "U1053": (1053, 2),
    "D190": (190, 648), "D452": (452, 648), "D528": (528, 648), "D707": (707, 648), "D980": (980, 648), "D1262": (1262, 648),
}
CORRIDORS = [
    ["T17", "T190", "T240", "T452", "T465", "T527", "T690", "T913", "T1053", "T1140", "T1250"],
    ["B17", "B190", "B240", "B452", "B465", "B528", "B690", "B707", "B913", "B980", "B1140", "B1262"],
    ["T240", "B240"], ["T465", "B465"], ["T690", "B690"], ["T913", "B913"], ["T1140", "B1140"],
    ["U190", "T190"], ["U452", "T452"], ["U527", "T527"], ["U1053", "T1053"],
    ["B190", "D190"], ["B452", "D452"], ["B528", "D528"], ["B707", "D707"], ["B980", "D980"], ["B1262", "D1262"],
]

# --- rooms: (code, name, label point, aliases, door point on the wall, via waypoints) -------
# door points are snapped to the nearest real door symbol (door_symbols_f3.json) when one is within 12 px.
# Codes are PLACEHOLDERS (F3-01 ...). Replace with the official codes from the timetable.
ROOMS = [
    ("F3-01", "Makmal PSM & Inovasi", (97, 170), "psm innovation", (228, 165), []),
    ("F3-02", "Makmal Teknologi Pemesinan 2", (110, 295), "machining technology 2", (230, 347), []),
    ("F3-03", "Makmal Komposit", (155, 456), "composite lab makmal komposit", (230, 445), []),
    ("F3-04", "Stor Pusat JTKP (F3)", (120, 515), "central store jtkp f3", (158, 541), []),
    ("F3-05", "Makmal Kecekapan Tenaga", (325, 172), "energy efficiency", (250, 140), []),
    ("F3-06", "Makmal Kecerdikan Tiruan", (330, 295), "artificial intelligence ai", (250, 245), []),
    ("F3-07", "Makmal Sistem Kuasa Lanjutan", (330, 390), "advanced power system", (250, 345), []),
    ("F3-08", "Makmal PSM JTKP", (325, 500), "psm jtkp lab", (250, 528), []),
    ("F3-09", "Stor Pusat JTI", (535, 177), "central store jti", (470, 140), []),
    ("F3-10", "Studio Analisis Kimpalan", (545, 285), "welding analysis studio kimpalan", (677, 253), []),
    ("F3-11", "Studio Analisis Pemesinan", (545, 393), "machining analysis studio pemesinan", (677, 352), []),
    ("F3-12", "Studio Realiti Maya", (545, 487), "virtual reality studio vr realiti maya", (678, 455), []),
    ("F3-13", "Makmal Industri Pemesinan 3", (755, 177), "industrial machining 3 pemesinan", (698, 140), []),
    ("F3-14", "Makmal Kualiti Kimpalan", (755, 293), "welding quality kimpalan", (698, 322), []),
    ("F3-15", "Makmal Kimpalan Bahan Konvensional", (755, 385), "conventional material welding kimpalan bahan konvensional", (698, 352), []),
    ("F3-16", "Makmal Metalurgi & Perincian", (755, 490), "metallurgy detailing metalurgi perincian", (698, 457), []),
    ("F3-17", "UTEM Holding", (865, 59), "utem holding holdings office", (900, 102), []),
    ("F3-18", "Makmal Industri Laser", (1040, 192), "industrial laser lab", (1127, 130), []),
    ("F3-19", "Makmal Industri Pemesinan 2", (1010, 297), "industrial machining 2 pemesinan", (1128, 293), []),
    ("F3-20", "Makmal Industri Pemesinan 1", (1000, 470), "industrial machining 1 pemesinan", (1128, 402), []),
    ("F3-21", "Bilik Kuliah 40", (1216, 154), "lecture room 40", (1147, 127), []),
    ("F3-22", "Bilik Kuliah 39", (1216, 233), "lecture room 39", (1147, 184), []),
    ("F3-23", "Bilik Kuliah 38", (1216, 303), "lecture room 38", (1147, 272), []),
    ("F3-24", "Bilik Kuliah 37", (1216, 372), "lecture room 37", (1147, 335), []),
    ("F3-25", "Bilik Kuliah 36", (1216, 432), "lecture room 36", (1147, 393), []),
    ("F3-26", "Bilik Kuliah 35", (1216, 505), "lecture room 35", (1147, 455), []),
    ("F3-27", "Surau Pelajar (P)", (495, 78), "prayer room female students musolla", (487, 101), []),
    ("F3-28", "Surau Pelajar (L)", (720, 45), "prayer room male students musolla", (730, 74), []),
    ("F3-29", "Surau Staff (P)", (495, 590), "prayer room female staff musolla", (495, 568), []),
    ("F3-30", "Surau Staff (L)", (1020, 590), "prayer room male staff musolla", (1020, 566), []),
    ("F3-31", "Kawasan Rehat Pelajar", (776, 590), "student rest area lounge", (778, 575), []),
]

# --- QR points ---------------------------------------------------------------
QR_POINTS = {
    "f3_pintu_1": "D1262",
    "f3_pintu_2": "D980",
    "f3_pintu_3": "D707",
    "f3_pintu_4": "D452",
    "f3_pintu_5": "D190",
}
# CHECK these names against real signage.
QR_LABELS = {
    "f3_pintu_1": "Pintu 1 / Door 1",
    "f3_pintu_2": "Pintu 2 / Door 2",
    "f3_pintu_3": "Pintu 3 / Door 3",
    "f3_pintu_4": "Pintu 4 / Door 4",
    "f3_pintu_5": "Pintu 5 / Door 5",
}


def _symbols():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "door_symbols_f3.json")
    with open(path) as f:
        return [(x, y) for x, y, w, h in json.load(f)]


def build():
    return graph_builder.build_floor(FLOOR_ID, ID_OFFSET, CORRIDOR_NODES, CORRIDORS, ROOMS, QR_POINTS, _symbols())
