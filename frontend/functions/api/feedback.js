// POST /api/feedback  ->  saves "did this help?" and an optional comment (anonymous).
const SID = /^[0-9a-f]{16}$/
const json = (body, status = 200) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' },
  })

// People sometimes type their email or phone number. Remove them before saving.
function scrub(text) {
  return text
    .replace(/[^\s@]+@[^\s@]+\.[^\s@]+/g, '[removed]')
    .replace(/\+?\d[\d\s\-()]{6,}\d/g, '[removed]')
}

export async function onRequestPost({ request, env }) {
  const text = await request.text()
  if (text.length > 4000) return json({ error: 'Too large' }, 413)
  let body
  try { body = JSON.parse(text) } catch { return json({ error: 'Invalid JSON' }, 400) }
  if (!body || typeof body !== 'object') return json({ error: 'Invalid feedback' }, 400)

  const sid = String(body.sid ?? '')
  if (!SID.test(sid) || typeof body.helpful !== 'boolean') return json({ error: 'Invalid feedback' }, 400)
  const helpful = body.helpful ? 1 : 0
  const comment = scrub(String(body.comment ?? '').trim().slice(0, 500))
  const room = String(body.room ?? '').replace(/[^\w.\-]/g, '').slice(0, 30)
  const startPoint = String(body.start ?? '').replace(/[^\w.\-]/g, '').slice(0, 50)

  // at most 5 feedback messages per minute per browser
  const recent = await env.DB
    .prepare("SELECT COUNT(*) AS n FROM feedback WHERE sid = ? AND created_at > datetime('now', '-1 minute')")
    .bind(sid).first()
  if (recent && recent.n >= 5) return json({ error: 'Too many requests' }, 429)

  await env.DB
    .prepare('INSERT INTO feedback (sid, helpful, comment, room, start_point) VALUES (?, ?, ?, ?, ?)')
    .bind(sid, helpful, comment, room, startPoint).run()
  return json({ ok: true })
}
