"""Routing logic: graph + Dijkstra + text directions. No database or Flask in here."""
import heapq
import math

# Placeholder scale. Measure one known distance on the plan and fix this.
METERS_PER_PX = 0.08
WALK_SPEED_MPS = 1.3


class Graph:
    def __init__(self, nodes, edges, rooms):
        # nodes: {id: {"x":, "y":, "type":}}, edges: [(a, b, weight)], rooms: [{...}]
        self.nodes = nodes
        self.rooms = {r["code"]: r for r in rooms}
        self.adj = {n: [] for n in nodes}
        for a, b, w in edges:
            self.adj[a].append((b, w))
            self.adj[b].append((a, w))

    def shortest_path(self, start, goal):
        dist = {start: 0.0}
        prev = {}
        heap = [(0.0, start)]
        while heap:
            d, u = heapq.heappop(heap)
            if u == goal:
                break
            if d > dist.get(u, math.inf):
                continue
            for v, w in self.adj[u]:
                nd = d + w
                if nd < dist.get(v, math.inf):
                    dist[v] = nd
                    prev[v] = u
                    heapq.heappush(heap, (nd, v))
        if goal not in dist:
            return None, None
        path = [goal]
        while path[-1] != start:
            path.append(prev[path[-1]])
        return path[::-1], dist[goal]

    def nearest_room_name(self, node_id, max_px=90):
        n = self.nodes[node_id]
        best, best_d = None, max_px
        floor = n.get("floor")
        for r in self.rooms.values():
            if floor is not None and r.get("floor") != floor:
                continue                      # only landmarks in the same building
            rn = self.nodes[r["node_id"]]
            d = math.hypot(rn["x"] - n["x"], rn["y"] - n["y"])
            if d < best_d:
                best, best_d = r["name"], d
        return best

    def directions(self, path, dest_name):
        """Turn a node path into readable steps."""
        pts = [(self.nodes[n]["x"], self.nodes[n]["y"]) for n in path]
        steps = []
        run = 0.0  # pixels walked since last turn
        for i in range(1, len(pts)):
            seg = math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])
            run += seg
            if i == len(pts) - 1:
                break
            a = (pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])
            b = (pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1])
            if math.hypot(*a) < 1e-6 or math.hypot(*b) < 1e-6:
                continue
            ang = math.degrees(math.atan2(a[0] * b[1] - a[1] * b[0], a[0] * b[0] + a[1] * b[1]))
            if abs(ang) < 30:  # basically straight, keep walking
                continue
            # image y axis points down, so positive angle = clockwise = right turn
            turn = "right" if ang > 0 else "left"
            if abs(ang) > 150:
                turn = "around"
            steps.append(self._walk_text(run))
            landmark = self.nearest_room_name(path[i])
            at = f" near {landmark}" if landmark else ""
            steps.append("Turn around" + at if turn == "around" else f"Turn {turn}{at}")
            run = 0.0
        steps.append(self._walk_text(run))
        steps.append(f"You have arrived at {dest_name}")
        return [s for s in steps if s]

    @staticmethod
    def _walk_text(px):
        m = px * METERS_PER_PX
        if m < 3:
            return ""
        return f"Walk about {int(round(m / 5.0) * 5) or 5} m"

    def route(self, start_node, room_code):
        room = self.rooms[room_code]
        path, d = self.shortest_path(start_node, room["node_id"])
        if path is None:
            return None
        meters = d * METERS_PER_PX
        return {
            "to": {"code": room["code"], "name": room["name"]},
            "path": [{"node": n, "x": self.nodes[n]["x"], "y": self.nodes[n]["y"]} for n in path],
            "distance_m": round(meters),
            "minutes": max(1, round(meters / WALK_SPEED_MPS / 60)),
            "steps": self.directions(path, room["name"]),
        }
