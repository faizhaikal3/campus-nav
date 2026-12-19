-- Cloudflare D1 (SQLite). Anonymous only: a random per-browser id, no names, no IP, no location.

CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  type TEXT NOT NULL,                 -- 'qr_scan' or 'route'
  detail TEXT NOT NULL DEFAULT '',    -- QR point code, or room code
  sid TEXT NOT NULL,                  -- random id made in the browser (counts unique users)
  created_at TEXT NOT NULL DEFAULT (datetime('now'))   -- UTC
);
CREATE INDEX IF NOT EXISTS idx_events_sid_time ON events (sid, created_at);
CREATE INDEX IF NOT EXISTS idx_events_type ON events (type, detail);

CREATE TABLE IF NOT EXISTS feedback (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  sid TEXT NOT NULL,
  helpful INTEGER NOT NULL CHECK (helpful IN (0, 1)),   -- "Did this help you find the room?"
  comment TEXT NOT NULL DEFAULT '',                      -- optional, emails and phone numbers are removed
  room TEXT NOT NULL DEFAULT '',                         -- room code they were looking for
  start_point TEXT NOT NULL DEFAULT '',                  -- QR point they started from
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_feedback_sid_time ON feedback (sid, created_at);
