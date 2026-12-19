// Routing and room search, running in the browser. No server needed.
// This is a port of routing.py (+ the search in app.py). graph.json is made by seed_floor.py.

const STOP_WORDS = new Set(['makmal', 'bilik', 'lab'])

// Python's round() rounds halves to the nearest EVEN number; Math.round() does not.
// We copy Python so the routes match the tested Python version exactly.
function pyRound(x) {
  const f = Math.floor(x)
  const diff = x - f
  if (diff < 0.5) return f
  if (diff > 0.5) return f + 1
  return f % 2 === 0 ? f : f + 1
}

// Small priority queue ordered by (distance, node id) so ties break the same way as Python's heapq.
class MinHeap {
  constructor() { this.a = [] }
  get size() { return this.a.length }
  less(i, j) {
    const [d1, n1] = this.a[i], [d2, n2] = this.a[j]
    return d1 < d2 || (d1 === d2 && n1 < n2)
  }
  push(item) {
    const a = this.a
    a.push(item)
    let i = a.length - 1
    while (i > 0) {
      const p = (i - 1) >> 1
      if (!this.less(i, p)) break
      ;[a[i], a[p]] = [a[p], a[i]]
      i = p
    }
  }
  pop() {
    const a = this.a
    const top = a[0]
    const last = a.pop()
    if (a.length) {
      a[0] = last
      let i = 0
      for (;;) {
        const l = 2 * i + 1, r = l + 1
        let m = i
        if (l < a.length && this.less(l, m)) m = l
        if (r < a.length && this.less(r, m)) m = r
        if (m === i) break
        ;[a[i], a[m]] = [a[m], a[i]]
        i = m
      }
    }
    return top
  }
}

function normalise(text) {
  return text
    .toLowerCase()
    .replace(/[^a-z0-9 ]/g, ' ')
    .split(/\s+/)
    .filter((w) => w && !STOP_WORDS.has(w))   // students rarely type "makmal" or "bilik"
}

export function createGraph(data) {
  const SPEED = data.walkSpeedMps
  const floors = data.floors
  const floorById = new Map(floors.map((f) => [f.id, f]))

  const nodes = new Map(Object.entries(data.nodes).map(([id, n]) => [Number(id), n]))
  const adj = new Map([...nodes.keys()].map((id) => [id, []]))
  for (const [a, b, w] of data.edges) {
    adj.get(a).push([b, w])
    adj.get(b).push([a, w])
  }
  const rooms = new Map(data.rooms.map((r) => [r.code, r]))
  const qr = new Map(data.qr.map((q) => [q.code, q]))
  const haystacks = new Map(
    data.rooms.map((r) => [r.code, normalise(`${r.name} ${r.aliases} ${r.code}`).join(' ')]),
  )

  function shortestPath(start, goal) {
    const dist = new Map([[start, 0]])
    const prev = new Map()
    const heap = new MinHeap()
    heap.push([0, start])
    while (heap.size) {
      const [d, u] = heap.pop()
      if (u === goal) break
      if (d > (dist.has(u) ? dist.get(u) : Infinity)) continue
      for (const [v, w] of adj.get(u)) {
        const nd = d + w
        if (nd < (dist.has(v) ? dist.get(v) : Infinity)) {
          dist.set(v, nd)
          prev.set(v, u)
          heap.push([nd, v])
        }
      }
    }
    if (!dist.has(goal)) return [null, null]
    const path = [goal]
    while (path[path.length - 1] !== start) path.push(prev.get(path[path.length - 1]))
    return [path.reverse(), dist.get(goal)]
  }

  function nearestRoomName(nodeId, maxPx = 90) {
    const n = nodes.get(nodeId)
    let best = null
    let bestD = maxPx
    for (const r of rooms.values()) {
      if (r.floor !== n.floor) continue          // only landmarks in the same building
      const rn = nodes.get(r.node_id)
      const d = Math.hypot(rn.x - n.x, rn.y - n.y)
      if (d < bestD) { best = r.name; bestD = d }
    }
    return best
  }

  function walkText(px, mpp) {
    const m = px * mpp
    if (m < 3) return ''
    return `Walk about ${(pyRound(m / 5.0) * 5) || 5} m`
  }

  function directions(path, destName, mpp) {
    const pts = path.map((id) => [nodes.get(id).x, nodes.get(id).y])
    const steps = []
    let run = 0
    for (let i = 1; i < pts.length; i++) {
      run += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])
      if (i === pts.length - 1) break
      const a = [pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]]
      const b = [pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]]
      if (Math.hypot(...a) < 1e-6 || Math.hypot(...b) < 1e-6) continue
      const ang = (Math.atan2(a[0] * b[1] - a[1] * b[0], a[0] * b[0] + a[1] * b[1]) * 180) / Math.PI
      if (Math.abs(ang) < 30) continue            // basically straight, keep walking
      // the plan's y axis points down, so a positive angle is clockwise = a right turn
      let turn = ang > 0 ? 'right' : 'left'
      if (Math.abs(ang) > 150) turn = 'around'
      steps.push(walkText(run, mpp))
      const landmark = nearestRoomName(path[i])
      const at = landmark ? ` near ${landmark}` : ''
      steps.push(turn === 'around' ? `Turn around${at}` : `Turn ${turn}${at}`)
      run = 0
    }
    steps.push(walkText(run, mpp))
    steps.push(`You have arrived at ${destName}`)
    return steps.filter(Boolean)
  }

  const floorName = (id) => floorById.get(id).name

  return {
    floors,

    startPoints() {
      return data.qr.map((q) => {
        const n = nodes.get(q.node_id)
        return { code: q.code, label: q.label, floor: q.floor, floorName: floorName(q.floor), x: n.x, y: n.y }
      })
    },

    // where a room is (used to show it on its own floor plan)
    roomInfo(code) {
      const r = rooms.get(code)
      if (!r) return null
      const n = nodes.get(r.node_id)
      return { code: r.code, name: r.name, floor: r.floor, floorName: floorName(r.floor), x: n.x, y: n.y }
    },

    startFloor(code) {
      const q = qr.get(code)
      return q ? q.floor : null
    },

    searchRooms(q, limit = 8) {
      const words = normalise(q)
      if (!words.length) return []
      const found = []
      for (const r of rooms.values()) {
        const hay = haystacks.get(r.code)
        if (words.every((w) => hay.includes(w))) found.push([hay.length, r])
      }
      found.sort((x, y) => x[0] - y[0])         // shorter names first = closer match
      return found.slice(0, limit).map(([, r]) => ({ code: r.code, name: r.name, floor: r.floor, floorName: floorName(r.floor) }))
    },

    // Only works inside one building. Returns null if the room is in another building or unreachable.
    route(startCode, roomCode) {
      const start = qr.get(startCode)
      const room = rooms.get(roomCode)
      if (!start || !room || start.floor !== room.floor) return null
      const mpp = floorById.get(room.floor).metersPerPx
      const [path, d] = shortestPath(start.node_id, room.node_id)
      if (!path) return null
      const meters = d * mpp
      return {
        floor: room.floor,
        to: { code: room.code, name: room.name },
        path: path.map((id) => ({ node: id, x: nodes.get(id).x, y: nodes.get(id).y })),
        distance_m: pyRound(meters),
        minutes: Math.max(1, pyRound(meters / SPEED / 60)),
        steps: directions(path, room.name, mpp),
      }
    },
  }
}
