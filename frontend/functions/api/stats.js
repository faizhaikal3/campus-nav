// GET /api/stats?key=YOUR_SECRET  ->  the numbers you show to UTeM. Only you can open it.
// Set the secret in Cloudflare as ADMIN_TOKEN (use a long random text, 20+ characters).
const headers = { 'Content-Type': 'application/json', 'Cache-Control': 'no-store', 'X-Robots-Tag': 'noindex' }
const json = (body, status = 200) => new Response(JSON.stringify(body, null, 2), { status, headers })

function same(a, b) {            // compares without stopping at the first difference
  if (a.length !== b.length) return false
  let diff = 0
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i)
  return diff === 0
}

export async function onRequestGet({ request, env }) {
  if (!env.ADMIN_TOKEN || env.ADMIN_TOKEN.length < 16) return json({ error: 'Stats are not set up yet' }, 503)
  const key = new URL(request.url).searchParams.get('key') || ''
  if (!same(key, env.ADMIN_TOKEN)) return json({ error: 'Not allowed' }, 401)

  const q = (sql) => env.DB.prepare(sql)
  const totals = await q('SELECT COUNT(DISTINCT sid) AS users, COUNT(*) AS events FROM events').first()
  const daily = await q(
    "SELECT date(created_at) AS day, COUNT(DISTINCT sid) AS users, SUM(type = 'route') AS routes " +
    'FROM events GROUP BY day ORDER BY day DESC LIMIT 30').all()
  const topRooms = await q(
    "SELECT detail AS room, COUNT(*) AS searches FROM events WHERE type = 'route' " +
    'GROUP BY detail ORDER BY searches DESC LIMIT 15').all()
  const scans = await q(
    "SELECT detail AS qr_point, COUNT(*) AS scans FROM events WHERE type = 'qr_scan' " +
    'GROUP BY detail ORDER BY scans DESC').all()
  const fb = await q('SELECT COUNT(*) AS total, SUM(helpful) AS helpful FROM feedback').first()
  const comments = await q(
    "SELECT created_at, helpful, room, start_point, comment FROM feedback WHERE comment != '' " +
    'ORDER BY id DESC LIMIT 30').all()

  return json({
    uniqueUsers: totals?.users ?? 0,
    totalEvents: totals?.events ?? 0,
    perDay: daily.results,
    mostSearchedRooms: topRooms.results,
    qrScansPerPoint: scans.results,
    feedback: {
      answers: fb?.total ?? 0,
      helpfulPercent: fb?.total ? Math.round((100 * (fb.helpful ?? 0)) / fb.total) : null,
      latestComments: comments.results,
    },
  })
}
