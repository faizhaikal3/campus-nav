// POST /api/event  ->  counts a QR scan or a route request (anonymous).
const TYPES = new Set(['qr_scan', 'route'])
const SID = /^[0-9a-f]{16}$/
const json = (body, status = 200) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' },
  })

export async function onRequestPost({ request, env }) {
  const text = await request.text()
  if (text.length > 2000) return json({ error: 'Too large' }, 413)
  let body
  try { body = JSON.parse(text) } catch { return json({ error: 'Invalid JSON' }, 400) }
  if (!body || typeof body !== 'object') return json({ error: 'Invalid event' }, 400)

  const type = String(body.type ?? '')
  const sid = String(body.sid ?? '')
  const detail = String(body.detail ?? '').replace(/[^\w.\-]/g, '').slice(0, 50)
  if (!TYPES.has(type) || !SID.test(sid)) return json({ error: 'Invalid event' }, 400)

  // basic spam guard: at most 30 events per minute per browser
  const recent = await env.DB
    .prepare("SELECT COUNT(*) AS n FROM events WHERE sid = ? AND created_at > datetime('now', '-1 minute')")
    .bind(sid).first()
  if (recent && recent.n >= 30) return json({ error: 'Too many requests' }, 429)

  await env.DB.prepare('INSERT INTO events (type, detail, sid) VALUES (?, ?, ?)').bind(type, detail, sid).run()
  return json({ ok: true })
}
