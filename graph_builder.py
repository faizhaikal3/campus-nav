"""Builds the walking graph for ONE building from its corridors, rooms and doors.
Used for Factory 2 (and any building after it). Factory 1 has its own older file with the same logic."""
import math


def _project(p, a, b):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    t = ((p[0] - ax) * dx + (p[1] - ay) * dy) / (dx * dx + dy * dy)
    t = max(0.0, min(1.0, t))
    q = (ax + t * dx, ay + t * dy)
    return q, t, math.hypot(p[0] - q[0], p[1] - q[1])


def build_floor(floor_id, id_offset, corridor_nodes, corridors, rooms_def, qr_points,
                door_symbols=None, snap_radius=12):
    """Returns nodes, edges, rooms, qr, report.  Node ids start at id_offset + 1."""
    nodes, name_to_id = {}, {}

    def add_node(x, y, ntype, name=None):
        nid = id_offset + len(nodes) + 1
        nodes[nid] = {"x": round(x), "y": round(y), "type": ntype, "name": name, "floor": floor_id}
        return nid

    for name, (x, y) in corridor_nodes.items():
        name_to_id[name] = add_node(x, y, "junction", name)

    segments = set()
    for line in corridors:
        for a, b in zip(line, line[1:]):
            segments.add(tuple(sorted((a, b))))
    segments = sorted(segments)

    split_points = {s: [] for s in segments}
    extra_edges, rooms, report = [], [], []
    door_nodes = {}

    for code, name, label, aliases, door, via in rooms_def:
        snapped = None
        if door_symbols:
            best = min(door_symbols, key=lambda s: math.hypot(s[0] - door[0], s[1] - door[1]))
            d = math.hypot(best[0] - door[0], best[1] - door[1])
            if d <= snap_radius:
                snapped = (best[0], best[1])
        door_pt = snapped or door
        report.append((code, name, bool(snapped), door, door_pt))
        if door_pt in door_nodes:
            door_id = door_nodes[door_pt]
        else:
            door_id = add_node(door_pt[0], door_pt[1], "door", f"door:{code}")
            door_nodes[door_pt] = door_id
            best = None
            for s in segments:
                q, t, d = _project(door_pt, corridor_nodes[s[0]], corridor_nodes[s[1]])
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
        prev = door_id
        for vx, vy in via:
            v = add_node(vx, vy, "door", f"via:{code}")
            extra_edges.append((prev, v))
            prev = v
        room_id = add_node(label[0], label[1], "room", name)
        extra_edges.append((prev, room_id))
        rooms.append({"code": code, "name": name, "aliases": aliases, "node_id": room_id, "floor": floor_id})

    def dist(a, b):
        return math.hypot(nodes[a]["x"] - nodes[b]["x"], nodes[a]["y"] - nodes[b]["y"])

    edges = []
    for s in segments:
        chain = [(0.0, name_to_id[s[0]])] + sorted(split_points[s]) + [(1.0, name_to_id[s[1]])]
        for (_, u), (_, v) in zip(chain, chain[1:]):
            if u != v:
                edges.append((u, v, dist(u, v)))
    for u, v in extra_edges:
        if u != v:
            edges.append((u, v, dist(u, v)))

    qr = {code: name_to_id[n] for code, n in qr_points.items()}
    return nodes, edges, rooms, qr, report
