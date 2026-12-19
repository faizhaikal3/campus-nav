// Turns a floor-plan SVG into 3D wall geometry. No Three.js in here, so it can be tested on its own.
//
// The SVG groups called "walls..." (walls, walls-grey) hold the straight wall bars as <rect> elements.
// Thick bars become real walls. 1 px bars (furniture lines, thin details) become low "fins" so they still show.

export const MIN_WALL = 3          // thinnest a real wall is drawn in 3D (plan pixels)
export const MIN_PARTITION = 2     // thinnest a partition / thin line is drawn

// reads attributes in any order, so a re-saved SVG still works
function attrs(tag) {
  const out = {}
  tag.replace(/([\w:-]+)="([^"]*)"/g, (_, k, v) => { out[k] = v })
  return out
}

export function parseWalls(svgText) {
  const vb = /viewBox="([\d.\s-]+)"/.exec(svgText)
  const [, , width, height] = vb ? vb[1].trim().split(/\s+/).map(Number) : [0, 0, 0, 0]
  const walls = []
  const details = []
  const groupRe = /<g\b([^>]*)>([\s\S]*?)<\/g>/g
  let g
  while ((g = groupRe.exec(svgText))) {
    const id = attrs(g[1]).id || ''
    if (!id.startsWith('walls')) continue
    const rectRe = /<rect\b([^>]*)\/?>/g
    let r
    while ((r = rectRe.exec(g[2]))) {
      const a = attrs(r[1])
      const x = Number(a.x), y = Number(a.y), w = Number(a.width), h = Number(a.height)
      if (![x, y, w, h].every(Number.isFinite)) continue
      const thick = Math.min(w, h), long = Math.max(w, h)
      if (long < 5) continue                       // specks
      // 1 px drawn lines are partitions and details: show them lower and slimmer, and skip the tiny ones
      if (thick < 2 && long < 14) continue
      const want = thick >= 2 ? MIN_WALL : MIN_PARTITION
      const fat = (pos, size) => (size < want ? [pos - (want - size) / 2, want] : [pos, size])
      // thicken across the short side so walls look solid, not like hairlines
      const [fx, fw] = w <= h ? fat(x, w) : [x, w]
      const [fy, fh] = w <= h ? [y, h] : fat(y, h)
      ;(thick >= 2 ? walls : details).push({ x: fx, y: fy, w: fw, h: fh })
    }
  }
  return { width, height, walls, details }
}

// One merged mesh for many boxes (no bottom faces: nobody sees them).
// Plan x -> world X, plan y -> world Z, up is Y.
export function buildBoxes(rects, height, baseY = 0) {
  const n = rects.length
  const positions = new Float32Array(n * 20 * 3)
  const normals = new Float32Array(n * 20 * 3)
  const indices = new Uint32Array(n * 30)
  let p = 0, i = 0, v = 0
  const face = (pts, nx, ny, nz) => {
    for (const q of pts) {
      positions[p] = q[0]; positions[p + 1] = q[1]; positions[p + 2] = q[2]
      normals[p] = nx; normals[p + 1] = ny; normals[p + 2] = nz
      p += 3
    }
    indices[i++] = v; indices[i++] = v + 1; indices[i++] = v + 2
    indices[i++] = v; indices[i++] = v + 2; indices[i++] = v + 3
    v += 4
  }
  for (const { x, y, w, h } of rects) {
    const x0 = x, x1 = x + w, z0 = y, z1 = y + h, y0 = baseY, y1 = baseY + height
    face([[x0, y1, z0], [x0, y1, z1], [x1, y1, z1], [x1, y1, z0]], 0, 1, 0)     // top
    face([[x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], 0, 0, 1)     // front (+z)
    face([[x1, y0, z0], [x0, y0, z0], [x0, y1, z0], [x1, y1, z0]], 0, 0, -1)    // back (-z)
    face([[x1, y0, z1], [x1, y0, z0], [x1, y1, z0], [x1, y1, z1]], 1, 0, 0)     // right (+x)
    face([[x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0]], -1, 0, 0)    // left (-x)
  }
  return { positions, normals, indices }
}

// a flat ribbon of boxes along a route: returns rects-like segments {cx, cz, length, angle}
export function routeSegments(points) {
  const out = []
  for (let k = 1; k < points.length; k++) {
    const a = points[k - 1], b = points[k]
    const dx = b.x - a.x, dz = b.y - a.y
    const length = Math.hypot(dx, dz)
    if (length < 0.5) continue
    out.push({ cx: (a.x + b.x) / 2, cz: (a.y + b.y) / 2, length, angle: Math.atan2(dz, dx) })
  }
  return out
}

// where to point the camera so a set of plan points fits on screen
export function frameFor(points, planW, planH) {
  if (!points || !points.length) return { cx: planW / 2, cz: planH / 2, size: Math.max(planW, planH) }
  let x0 = Infinity, x1 = -Infinity, z0 = Infinity, z1 = -Infinity
  for (const p of points) { x0 = Math.min(x0, p.x); x1 = Math.max(x1, p.x); z0 = Math.min(z0, p.y); z1 = Math.max(z1, p.y) }
  const size = Math.max(x1 - x0, z1 - z0) * 1.35 + 90      // a little room around the route
  return { cx: (x0 + x1) / 2, cz: (z0 + z1) / 2, size }
}
