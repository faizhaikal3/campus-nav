"""Builds the graph for Floor 1 from pixel coordinates on floor1.png (1266x640).

Run:  python build_data.py      -> writes the website data for ALL buildings
Edit the CORRIDOR_NODES / CORRIDORS / ROOMS below, re-run, re-import.
"""
import json
import math
import os

IMG_W, IMG_H = 1266, 640

# --- 1. Corridor junctions (follow the red lines) -------------------------
CORRIDOR_NODES = {
    # west half: main E-W corridor (y=320), ends at x=778
    "W": (30, 320), "J1": (275, 320), "J2": (575, 320), "J3": (778, 320),
    # top loop
    "P0": (30, 113), "P1": (275, 113), "T1": (275, 131), "T2": (575, 131), "T3": (778, 131),
    # bottom lab corridor (y=530)
    "B0": (30, 530), "B1": (275, 530), "B1b": (292, 530), "B2": (575, 530),
    "B2b": (620, 530), "B3": (778, 530),
    # main spine (x=912)
    "S0": (912, 10), "M1": (912, 290), "J4": (912, 320), "M3": (912, 530), "C3": (912, 570),
    # east spine (x=1080) and east corridors
    "E0": (1080, 125), "M2": (1080, 290), "J5": (1080, 317), "M4": (1080, 530), "C4": (1080, 570),
    "E_END": (1226, 317), "ES": (1225, 530),
    # exits at the bottom
    "C1": (292, 570), "C2": (620, 570),
}

# Each list is a walkable corridor, joined in order.
CORRIDORS = [
    ["W", "J1", "J2", "J3"],                 # y=320, west half only (wall at x=788)
    ["P0", "P1", "T1", "J1", "B1"],          # x=275 vertical (+ top-left leg)
    ["T1", "T2", "T3"],                      # inner top, y=131
    ["T2", "J2", "B2"],                      # x=577 vertical
    ["T3", "J3", "B3"],                      # x=778 vertical
    ["B0", "B1", "B1b", "B2", "B2b", "B3"],  # bottom lab corridor, y=530
    ["B3", "M3"],                            # open passage x=778 -> spine (ASSUMED walkable)
    ["S0", "M1", "J4", "M3", "C3"],          # main spine x=912
    ["M1", "M2"],                            # y=290 link between spines
    ["E0", "M2", "J5", "M4", "C4"],                # east spine x=1080
    ["J5", "E_END"],                         # y=317 east corridor
    ["M3", "M4"], ["M4", "ES"],              # y=530 east corridor
    ["B1b", "C1"], ["B2b", "C2"],            # exit stubs going south
]

# --- 2. Rooms ------------------------------------------------------------
# (code, name, label point, aliases, door point on the wall, via waypoints)
# door  = where the double-door symbol is on the plan (read from the zoomed PDF image)
# via   = extra waypoints inside, for rooms you enter through another room
# Codes are PLACEHOLDERS (F1-01...). Replace with the official codes from the timetable.
ROOMS = [
    ("F1-01", "Stor Pusat JTKP F1", (65, 61), "central store stor pusat jtkp f1", (65, 110), []),
    ("F1-02", "Makmal Teknologi Pembentukan Termaju", (190, 75), "forming lab pembentukan termaju", (190, 110), []),
    ("F1-03", "Makmal Statik 2", (325, 101), "statics statik 2", (325, 128), []),
    ("F1-04", "Makmal Teknologi Pencantuman Termaju", (465, 68), "welding joining lab pencantuman termaju", (465, 128), []),
    ("F1-05", "Makmal Robotik & DCS", (733, 93), "robotics dcs", (733, 128), []),
    ("F1-06", "Makmal FMS", (992, 120), "fms flexible manufacturing", (915, 125), []),
    ("F1-07", "Makmal Teknologi Sistem Generator", (1160, 89), "generator power system sistem generator", (1083, 95), []),
    ("F1-08", "Makmal Teknologi Plastik", (126, 160), "plastic lab teknologi plastik", (126, 134), []),
    ("F1-09", "Makmal Prototaip Terpantas", (104, 229), "rapid prototyping 3d print prototaip terpantas", (104, 317), []),
    ("F1-10", "Studio DFX", (203, 282), "dfx", (203, 317), []),
    ("F1-11", "Makmal Metrologi", (371, 157), "metrology", (371, 134), []),
    ("F1-12", "Makmal Pengujian Bahan", (518, 165), "material testing pengujian bahan", (518, 134), []),
    ("F1-13", "Makmal Kejuruteraan Industri & Kawalan Kualiti", (396, 259), "industrial engineering quality control", (396, 317), []),
    ("F1-14", "Makmal Projek 1", (630, 191), "jtkp projek 1", (578, 191), []),
    ("F1-15", "Bengkel Elektronik", (720, 183), "electronics workshop bengkel elektronik", (775, 183), []),
    ("F1-16", "Makmal Sistem Elektronik", (722, 270), "electronic systems sistem elektronik", (775, 270), []),
    ("F1-17", "Bengkel Elektrik 2", (851, 201), "electrical workshop bengkel elektrik 2", (909, 201), []),
    ("F1-18", "Makmal Pneumatik dan Hidraulik", (985, 232), "pneumatic hydraulic pneumatik hidraulik", (915, 232), []),
    ("F1-19", "Makmal Voltan Tinggi", (1147, 246), "high voltage voltan tinggi", (1083, 246), []),
    ("F1-20", "Makmal Pengagihan Kuasa", (1153, 453), "power distribution pengagihan kuasa", (1083, 453), []),
    ("F1-21", "Makmal Sistem Kuasa", (1002, 346), "power system sistem kuasa", (915, 346), []),
    ("F1-22", "Makmal Elektronik Kuasa dan Pemacu", (982, 448), "power electronics drives elektronik kuasa pemacu", (915, 448), []),
    ("F1-23", "Makmal Pengaturcaraan Komputer 2", (846, 477), "programming pengaturcaraan komputer 2", (781, 477), []),
    ("F1-24", "Makmal Penyelenggaraan Mesin", (1155, 370), "machine maintenance", (1083, 370), []),
    ("F1-25", "Makmal Diagnostik dan Getaran Mesin", (1160, 465), "diagnostic vibration", (1083, 465), []),
    ("F1-26", "Makmal Teknologi Perbuatan Termaju", (101, 377), "advanced manufacturing perbuatan termaju", (101, 323), []),
    ("F1-27", "Studio CNC", (217, 395), "cnc", (217, 323), []),
    ("F1-28", "Makmal Teknologi Pemesinan Termaju", (145, 472), "machining advanced pemesinan termaju", (145, 527), []),
    ("F1-29", "Studio CATIA PLM", (327, 396), "catia plm", (327, 323), []),
    ("F1-30", "Makmal Rekabentuk Ergonomik & OSHE", (451, 394), "ergonomic oshe rekabentuk ergonomik", (451, 323), []),
    ("F1-31", "Makmal Rekabentuk Industri", (393, 470), "industrial design rekabentuk industri", (393, 527), []),
    ("F1-32", "Bilik SCL 6", (540, 390), "scl6 lecture room", (572, 390), []),
    ("F1-33", "Bilik SCL 1", (540, 481), "scl1 lecture room", (572, 481), []),
    ("F1-34", "Makmal Antenna", (639, 378), "antenna", (578, 378), []),
    ("F1-35", "Makmal Frekuensi Radio", (721, 380), "radio frequency rf frekuensi radio", (775, 380), []),
    ("F1-36", "Makmal Gelombang Mikro", (631, 475), "microwave gelombang mikro", (578, 475), []),
    ("F1-37", "Makmal Sistem Telekomunikasi", (721, 476), "telecommunication sistem telekomunikasi", (775, 476), []),
    ("F1-38", "Makmal Sistem Pengoperasian", (846, 342), "operating system os sistem pengoperasian", (781, 342), []),
    ("F1-39", "Makmal Perisian", (846, 423), "software perisian", (781, 423), []),
    ("F1-40", "Makmal Pengaturcaraan Komputer 2", (846, 477), "programming pengaturcaraan komputer 2", (781, 527), []),
    ("F1-41", "Toilet F1 (1)", (88, 565), "tandas bilik air toilet f1 1", (88, 533), []),
    ("F1-42", "Conference Room", (955, 569), "bilik persidangan conf room", (955, 533), []),
    ("F1-43", "Meeting Room", (1009, 564), "bilik mesyuarat meeting room", (1009, 533), []),
    ("F1-44", "Toilet F1 (2)", (1167, 563), "tandas bilik air toilet f1 2", (1167, 533), []),
]

# --- 3. QR points: code used in the URL -> corridor node -----------------
QR_POINTS = {
    "f1_pintu_1": "C4",
    "f1_pintu_2": "C3",
    "f1_pintu_3": "C2",
    "f1_pintu_4": "C1",
}


# Names shown on the posters and in the "Where are you?" list. CHECK these against real signage.
QR_LABELS = {
    "f1_pintu_1": "Pintu 1 / Door 1",
    "f1_pintu_2": "Pintu 2 / Door 2",
    "f1_pintu_3": "Pintu 3 / Door 3",
    "f1_pintu_4": "Pintu 4 / Door 4",
}


def _project(p, a, b):
    """Closest point to p on segment a-b. Returns (point, t in 0..1, distance)."""
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    t = ((p[0] - ax) * dx + (p[1] - ay) * dy) / (dx * dx + dy * dy)
    t = max(0.0, min(1.0, t))
    q = (ax + t * dx, ay + t * dy)
    return q, t, math.hypot(p[0] - q[0], p[1] - q[1])


def build():
    """Returns nodes {id:{x,y,type,name}}, edges [(a,b,weight)], rooms, qr {code: node_id}."""
    nodes, name_to_id = {}, {}

    def add_node(x, y, ntype, name=None):
        nid = len(nodes) + 1
        nodes[nid] = {"x": round(x), "y": round(y), "type": ntype, "name": name}
        return nid

    for name, (x, y) in CORRIDOR_NODES.items():
        name_to_id[name] = add_node(x, y, "junction", name)

    segments = set()
    for line in CORRIDORS:
        for a, b in zip(line, line[1:]):
            segments.add(tuple(sorted((a, b))))
    segments = sorted(segments)

    split_points = {s: [] for s in segments}  # segment -> [(t, node_id)]
    extra_edges, rooms = [], []
    door_nodes = {}  # reuse one door node when rooms share a door

    for code, name, label, aliases, door, via in ROOMS:
        # 1) door node (on the wall)
        key = door
        if key in door_nodes:
            door_id = door_nodes[key]
        else:
            door_id = add_node(door[0], door[1], "door", f"door:{code}")
            door_nodes[key] = door_id
            # 2) link the door to the nearest corridor (a short straight step)
            best = None
            for s in segments:
                q, t, d = _project(door, CORRIDOR_NODES[s[0]], CORRIDOR_NODES[s[1]])
                if best is None or d < best[0]:
                    best = (d, s, q, t)
            _, seg, q, t = best
            if t < 0.02:
                link = name_to_id[seg[0]]
            elif t > 0.98:
                link = name_to_id[seg[1]]
            else:
                link = add_node(q[0], q[1], "junction", f"link:{code}")
                split_points[seg].append((t, link))
            extra_edges.append((link, door_id))
        # 3) door -> waypoints inside -> room
        prev = door_id
        for vx, vy in via:
            v = add_node(vx, vy, "door", f"via:{code}")
            extra_edges.append((prev, v))
            prev = v
        room_id = add_node(label[0], label[1], "room", name)
        extra_edges.append((prev, room_id))
        rooms.append({"code": code, "name": name, "aliases": aliases, "node_id": room_id})

    edges = []
    for s in segments:
        chain = [(0.0, name_to_id[s[0]])] + sorted(split_points[s]) + [(1.0, name_to_id[s[1]])]
        for (_, u), (_, v) in zip(chain, chain[1:]):
            if u != v:
                edges.append((u, v, _dist(nodes, u, v)))
    for u, v in extra_edges:
        if u != v:
            edges.append((u, v, _dist(nodes, u, v)))

    qr = {code: name_to_id[n] for code, n in QR_POINTS.items()}
    return nodes, edges, rooms, qr


def _dist(nodes, a, b):
    return math.hypot(nodes[a]["x"] - nodes[b]["x"], nodes[a]["y"] - nodes[b]["y"])


def _q(s):
    return "'" + str(s).replace("\\", "\\\\").replace("'", "''") + "'"


def write_sql(path="seed.sql"):
    nodes, edges, rooms, qr = build()
    out = [
        "INSERT INTO buildings (id, name) VALUES (1, 'Faculty Building (edit me)');",
        f"INSERT INTO floors (id, building_id, level, name, image_path, width, height) "
        f"VALUES (1, 1, 1, 'Level 1 (Makmal)', 'floor1.svg', {IMG_W}, {IMG_H});",
    ]
    for nid, n in nodes.items():
        out.append(
            f"INSERT INTO nodes (id, floor_id, x, y, type, name) VALUES "
            f"({nid}, 1, {n['x']}, {n['y']}, {_q(n['type'])}, {_q(n['name'])});"
        )
    for a, b, w in edges:
        out.append(f"INSERT INTO edges (node_a, node_b, weight, is_stairs) VALUES ({a}, {b}, {w:.2f}, 0);")
    for r in rooms:
        out.append(
            f"INSERT INTO rooms (code, name, aliases, node_id) VALUES "
            f"({_q(r['code'])}, {_q(r['name'])}, {_q(r['aliases'])}, {r['node_id']});"
        )
    for code, nid in qr.items():
        out.append(f"INSERT INTO qr_points (code, node_id) VALUES ({_q(code)}, {nid});")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    print(f"wrote {path}: {len(nodes)} nodes, {len(edges)} edges, {len(rooms)} rooms")


def write_graph_json(path=None):
    """The website reads this file: no server and no database needed."""
    path = path or os.path.join(os.path.dirname(os.path.abspath(__file__)), "frontend", "public", "graph.json")
    nodes, edges, rooms, qr = build()
    data = {
        "floor": {"id": 1, "name": "Level 1 (Makmal)", "image": "floor1.svg", "width": IMG_W, "height": IMG_H},
        "nodes": {str(i): {"x": n["x"], "y": n["y"], "type": n["type"]} for i, n in nodes.items()},
        "edges": [[a, b, w] for a, b, w in edges],
        "rooms": [{"code": r["code"], "name": r["name"], "aliases": r["aliases"], "node_id": r["node_id"]} for r in rooms],
        "qr": [{"code": c, "label": QR_LABELS[c], "node_id": nid} for c, nid in qr.items()],
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, separators=(",", ":"))
    print(f"wrote {path}: {len(nodes)} nodes, {len(edges)} edges, {len(rooms)} rooms, {len(qr)} QR points")


if __name__ == "__main__":
    # The website data now covers every building, so it is made by build_data.py.
    import build_data
    build_data.main()
