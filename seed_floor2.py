"""Factory 2: corridors, rooms and doors, in pixel coordinates on floor2.svg (1242 x 602).
Edit here, then run  python build_data.py"""
import json
import os

import graph_builder

FLOOR_ID = "f2"
FLOOR_NAME = "Factory 2"
IMAGE = "floor2.svg"
IMG_W, IMG_H = 1242, 602
ID_OFFSET = 1000

# --- corridors (the red lines on the plan) ---------------------------------
CORRIDOR_NODES = {
    # west corridor x=178 and the three cross corridors
    "BT": (178, 2), "B81": (178, 81), "B224": (178, 224), "B361": (178, 361), "B505": (178, 505), "BB": (178, 591),
    # centre corridor x=571
    "CT": (571, 2), "C81": (571, 81), "C224": (571, 224), "C361": (571, 361), "CB": (571, 591),
    # aisle under the big lab block and the exit stub at x=453
    "AD": (453, 505), "DB": (453, 591),
    # corridor x=783 (with its top ramp at x=805)
    "DT0": (805, 2), "DT1": (805, 63), "DT2": (783, 63), "SD": (783, 591),
    # corridor x=981, corridor x=1097 and the y=531 corridor joining them
    "FT": (981, 2), "F531": (981, 531), "BR1": (1035, 531), "G531": (1097, 531), "GT": (1097, 35), "EE": (1215, 531),
    # branch down to the south exit near the surau
    "BR2": (1035, 566), "BR3": (1014, 566), "SE": (1014, 591),
}
CORRIDORS = [
    ["BT", "B81", "B224", "B361", "B505", "BB"],
    ["B81", "C81"], ["B224", "C224"], ["B361", "C361"],
    ["CT", "C81", "C224", "C361", "CB"],
    ["B505", "AD"], ["AD", "DB"],
    ["BB", "DB", "CB", "SD", "SE"],            # south walkway: ASSUMED continuous (joins all the corridors)
    ["DT0", "DT1", "DT2", "SD"],
    ["FT", "F531", "BR1", "G531", "EE"], ["GT", "G531"],
    ["BR1", "BR2", "BR3", "SE"],
]

# --- rooms: (code, name, label point, aliases, door point on the wall, via waypoints) -------
# door points are snapped to the nearest real door symbol (door_symbols_f2.json) when one is within 12 px.
# Codes are PLACEHOLDERS (F2-01 ...). Replace with the official codes from the timetable.
ROOMS = [
    ("F2-01", "Makmal Teknologi Pencantuman", (110, 118), "joining welding pencantuman", (173, 80), []),
    ("F2-02", "Makmal Teknologi Sistem Pemacu", (102, 267), "drive system sistem pemacu", (173, 288), []),
    ("F2-03", "Makmal Teknologi Tenaga Diperbaharui", (101, 340), "renewable energy tenaga diperbaharui", (173, 345), []),
    ("F2-04", "Makmal Teknologi Papan Pesuisan", (101, 420), "switchgear papan pesuisan", (173, 420), []),
    ("F2-05", "Makmal Asas Teknologi Elektronik", (132, 490), "electronics asas teknologi elektronik", (173, 503), []),
    ("F2-06", "Toilet 1", (82, 555), "tandas bilik air toilet 1", (120, 547), []),
    ("F2-07", "Makmal Teknologi Elektrik", (225, 167), "electrical technology", (198, 96), []),
    ("F2-08", "Makmal Instrumentasi", (297, 162), "instrumentation", (295, 96), []),
    ("F2-09", "Makmal Elektronik Perhubungan", (357, 167), "communication electronics", (362, 97), []),
    ("F2-10", "Makmal Elektronik Industri", (435, 165), "industrial electronics", (405, 97), []),
    ("F2-11", "Makmal Mesin Elektrik", (515, 165), "electrical machines", (515, 96), []),
    ("F2-12", "Makmal Teknologi Generator Set", (340, 47), "generator", (397, 62), []),
    ("F2-13", "Bengkel Elektrik 1", (265, 296), "electrical workshop", (277, 235), []),
    ("F2-14", "Makmal Sistem Rangkaian", (418, 291), "circuit systems", (385, 235), []),
    ("F2-15", "Makmal Sistem Kawalan 2", (505, 265), "control systems", (480, 234), []),
    ("F2-16", "Makmal Sistem Kawalan 1", (505, 318), "control systems", (548, 355), []),
    ("F2-17", "Bengkel Kawalan, Instrumentasi dan Mekatronik", (283, 430), "mechatronics instrumentation", (368, 372), []),
    ("F2-18", "Makmal Komunikasi Data & Rangkaian", (417, 430), "data communication networking", (417, 369), []),
    ("F2-19", "Makmal Kawalan Industri", (503, 435), "industrial control", (478, 369), []),
    ("F2-20", "Makmal Komunikasi Tanpa Wayar", (500, 520), "wireless communication tanpa wayar", (562, 523), []),
    ("F2-21", "Bilik Penolong Jurutera FTK", (285, 542), "assistant engineer office bilik penolong jurutera ftk", (343, 522), []),
    ("F2-22", "Makmal Projek & Penentukuran", (375, 528), "project calibration penentukuran", (449, 525), []),
    ("F2-24", "Makmal Elektrik & Elektronik 1", (630, 150), "electrical electronic", (580, 175), []),
    ("F2-25", "Makmal Elektrik & Elektronik 2", (630, 213), "electrical electronic", (580, 218), []),
    ("F2-26", "Makmal Perhubungan Asas 1", (630, 276), "basic communication", (580, 275), []),
    ("F2-27", "Makmal Elektronik Asas 1", (630, 328), "basic electronics", (580, 313), []),
    ("F2-28", "Makmal Elektronik Asas 2", (630, 385), "basic electronics", (580, 368), []),
    ("F2-29", "Makmal Automasi", (630, 470), "automation", (580, 448), []),
    ("F2-30", "Makmal Asas Pematerian", (633, 535), "soldering materials pematerian", (582, 523), []),
    ("F2-31", "Makmal Menggegas & Fabrikasi Logam", (727, 163), "fabrication sheet metal", (774, 157), []),
    ("F2-32", "Bilik Kuliah SCL 3", (710, 292), "lecture room scl3", (772, 263), [(756, 268), (741, 276)]),
    ("F2-33", "Makmal Rekabentuk Produk", (717, 385), "product design dfx rekabentuk produk", (773, 368), []),
    ("F2-34", "Bilik Kuliah SCL 2", (692, 478), "lecture room scl2", (773, 455), [(745, 457), (719, 457)]),
    ("F2-35", "Pembuatan Terpantas & Pembuatan Logam", (725, 552), "rapid manufacturing metal fabrication pembuatan terpantas logam", (773, 455), [(735, 520)]),
    ("F2-36", "Makmal Waterjet Cutting", (838, 132), "waterjet cutting", (793, 132), []),
    ("F2-37", "Bilik Kuliah SCL 1", (838, 228), "lecture room scl1", (793, 215), []),
    ("F2-38", "Makmal Teknologi Pemesinan 1", (838, 345), "machining teknologi pemesinan 1", (793, 375), [(815, 345)]),
    ("F2-39", "Stor Bahan Guna Habis", (850, 505), "store consumables", (793, 533), []),
    ("F2-40", "Makmal Teknologi Solar", (913, 52), "solar technology teknologi solar", (972, 108), []),
    ("F2-41", "Makmal Teknologi Automasi Industri 2", (920, 160), "industrial automation", (972, 178), []),
    ("F2-42", "Makmal Teknologi Telekomunikasi", (920, 255), "telecommunication", (973, 275), []),
    ("F2-43", "Makmal Teknologi IOT", (920, 350), "iot internet of things", (972, 333), []),
    ("F2-44", "Makmal Termobendalir", (917, 427), "thermofluid", (972, 418), []),
    ("F2-45", "Makmal Teknologi Perkhidmatan Penyelenggaraan Bangunan", (937, 535), "building maintenance services penyelenggaraan bangunan", (972, 512), []),
    ("F2-46", "Makmal Aplikasi Rekabentuk Mekanikal", (1049, 62), "mechanical design application aplikasi rekabentuk mekanikal", (995, 43), []),
    ("F2-47", "Makmal Kolaborasi Termaju Akademia-Industri (AiCL)", (1048, 138), "aicl academia industry collaboration kolaborasi termaju", (995, 133), []),
    ("F2-48", "Pusat Kecemerlangan & Penyelidikan Tenaga Termaju (CARe)", (1048, 230), "care advanced energy research tenaga termaju", (995, 257), []),
    ("F2-49", "Makmal Kejuruteraan Penyelenggaraan", (1048, 293), "maintenance engineering kejuruteraan penyelenggaraan", (995, 322), []),
    ("F2-50", "Makmal Getaran & Akustik", (1042, 385), "vibration acoustics getaran akustik", (995, 385), []),
    ("F2-51", "Makmal Inovasi", (1040, 466), "innovation lab makmal inovasi", (995, 478), []),
    ("F2-52", "Makmal Kimia", (1195, 85), "chemistry makmal kimia", (1107, 42), []),
    ("F2-53", "Makmal Tribologi", (1175, 133), "tribology makmal tribologi", (1107, 125), []),
    ("F2-54", "Stor Bahan Gunaan & Pelupusan (F2)", (1160, 185), "consumables disposal store stor bahan gunaan pelupusan", (1107, 197), []),
    ("F2-55", "Studio LabVIEW", (1135, 260), "labview studio", (1105, 350), [(1140, 340), (1153, 311), (1153, 300)]),
    ("F2-56", "Makmal Penyelidikan Aplikasi Tenaga Solar", (1190, 265), "solar energy application research penyelidikan aplikasi tenaga solar", (1105, 350), [(1150, 340), (1183, 311), (1183, 300)]),
    ("F2-57", "Makmal Pemantauan Struktur Bahan", (1163, 352), "structural health monitoring pemantauan struktur bahan", (1105, 350), []),
    ("F2-58", "Makmal Penyelenggaraan Berasas Keadaan", (1157, 410), "condition based maintenance penyelenggaraan berasas keadaan", (1105, 415), []),
    ("F2-59", "Makmal Perincian Bahan Termaju", (1133, 472), "advanced material characterization perincian bahan termaju", (1108, 516), []),
    ("F2-61", "Female Surau", (1060, 562), "prayer room musolla", (1060, 547), []),
    ("F2-62", "Male Surau", (1120, 568), "prayer room musolla", (1120, 547), []),
    ("F2-63", "Toilet 2", (1185, 555), "toilet tandas bilik air 2", (1170, 548), []),
]

# --- QR points ---------------------------------------------------------------
QR_POINTS = {
    "f2_pintu_1": "BB",
    "f2_pintu_2": "CB",
    "f2_pintu_3": "SD",
    "f2_pintu_4": "SE",
}
# CHECK these names against real signage.
QR_LABELS = {
    "f2_pintu_1": "Pintu 1 / Door 1",
    "f2_pintu_2": "Pintu 2 / Door 2",
    "f2_pintu_3": "Pintu 3 / Door 3",
    "f2_pintu_4": "Pintu 4 / Door 4",
}


def _symbols():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "door_symbols_f2.json")
    with open(path) as f:
        return [(x, y) for x, y, w, h in json.load(f)]


def build():
    return graph_builder.build_floor(FLOOR_ID, ID_OFFSET, CORRIDOR_NODES, CORRIDORS, ROOMS, QR_POINTS, _symbols())
