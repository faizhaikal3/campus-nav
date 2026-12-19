"""Builds the data file the website reads (frontend/public/graph.json) from ALL buildings.

    python build_data.py

Add a building: write seed_floorN.py like seed_floor2.py, then add it to FLOORS below.
"""
import json
import os

import routing
import seed_floor
import seed_floor2
import seed_floor3

HERE = os.path.dirname(os.path.abspath(__file__))


def build_all():
    n1, e1, r1, q1 = seed_floor.build()
    for n in n1.values():
        n["floor"] = "f1"
    for r in r1:
        r["floor"] = "f1"
    floors = [{"id": "f1", "name": "Factory 1", "image": "floor1.svg", "width": seed_floor.IMG_W,
               "height": seed_floor.IMG_H, "metersPerPx": routing.METERS_PER_PX}]
    nodes, edges, rooms = dict(n1), list(e1), list(r1)
    qr = [{"code": c, "label": seed_floor.QR_LABELS[c], "node_id": nid, "floor": "f1"} for c, nid in q1.items()]
    report = {}
    for mod in (seed_floor2, seed_floor3):          # add a building: write seed_floorN.py and list it here
        n, e, r, q, rep = mod.build()
        floors.append({"id": mod.FLOOR_ID, "name": mod.FLOOR_NAME, "image": mod.IMAGE, "width": mod.IMG_W,
                       "height": mod.IMG_H, "metersPerPx": routing.METERS_PER_PX})
        nodes.update(n)
        edges += e
        rooms += r
        qr += [{"code": c, "label": mod.QR_LABELS[c], "node_id": nid, "floor": mod.FLOOR_ID} for c, nid in q.items()]
        report[mod.FLOOR_ID] = (mod.FLOOR_NAME, rep)
    report2 = report
    return floors, nodes, edges, rooms, qr, report2


def main():
    floors, nodes, edges, rooms, qr, report2 = build_all()
    data = {
        "floors": floors,
        "walkSpeedMps": routing.WALK_SPEED_MPS,
        "nodes": {str(i): {"x": n["x"], "y": n["y"], "type": n["type"], "floor": n["floor"]} for i, n in nodes.items()},
        "edges": [[a, b, w] for a, b, w in edges],
        "rooms": [{"code": r["code"], "name": r["name"], "aliases": r["aliases"], "node_id": r["node_id"], "floor": r["floor"]}
                  for r in rooms],
        "qr": qr,
    }
    out = os.path.join(HERE, "frontend", "public", "graph.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(data, f, separators=(",", ":"))
    print(f"wrote {out}")
    for fl in floors:
        print(f"  {fl['name']}: {sum(1 for n in nodes.values() if n['floor'] == fl['id'])} points, "
              f"{sum(1 for r in rooms if r['floor'] == fl['id'])} rooms, {sum(1 for q in qr if q['floor'] == fl['id'])} QR points")

    # doors that were NOT matched to a real door symbol on the plan: worth checking on site
    total = 0
    with open(os.path.join(HERE, "doors_to_check.txt"), "w", encoding="utf-8") as f:
        f.write("Doors I could not match to a real door symbol on the plan.\n"
                "Their position is my best estimate. If a route enters one of these rooms through a wall, tell me the room.\n")
        for fid, (fname, rep) in report2.items():
            todo = [r for r in rep if not r[2]]
            total += len(todo)
            f.write(f"\n{fname}: {len(todo)} of {len(rep)} doors\n")
            for code, name, _, door, _ in todo:
                f.write(f"  {code}  {name}   estimated door at plan point {door}\n")
    print(f"  doors to double-check: {total} (see doors_to_check.txt)")


if __name__ == "__main__":
    main()
