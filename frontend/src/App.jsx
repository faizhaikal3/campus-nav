import { useEffect, useRef, useState } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { createGraph } from './routing.js'

const INK = '#10263F'
const SIGNAL = '#FFC20E'

// Random id per browser, so you can count unique users. No name, no location.
function getSessionId() {
  try {
    let id = localStorage.getItem('sid')
    if (!id) {
      id = Array.from(crypto.getRandomValues(new Uint8Array(8)))
        .map((b) => b.toString(16).padStart(2, '0'))
        .join('')
      localStorage.setItem('sid', id)
    }
    return id
  } catch {
    return ''
  }
}
const SID = getSessionId()

// Counting must never break the app, so errors here are ignored.
function track(type, detail) {
  if (!SID) return
  try {
    fetch('/api/event', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ type, detail, sid: SID }),
      keepalive: true,
    }).catch(() => {})
  } catch {
    /* ignore */
  }
}

async function sendFeedback(helpful, comment, room, start) {
  try {
    const res = await fetch('/api/feedback', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ sid: SID, helpful, comment, room, start }),
    })
    return res.ok
  } catch {
    return false
  }
}

// The floor data is one small file. After it loads, routing and search all run on the phone.
async function loadGraph() {
  let res
  try {
    res = await fetch('/graph.json')
  } catch {
    throw new Error("Can't load the floor data. Check your connection and try again.")
  }
  if (!res.ok) throw new Error("Can't load the floor data. Try again later.")
  return createGraph(await res.json())
}

export default function App() {
  const [graph, setGraph] = useState(null)
  const [floors, setFloors] = useState([])
  const [viewId, setViewId] = useState('')
  const [startPoints, setStartPoints] = useState([])
  const [start, setStart] = useState('')
  const [query, setQuery] = useState('')
  const [results, setResults] = useState([])
  const [selected, setSelected] = useState(null)
  const [route, setRoute] = useState(null)
  const [fb, setFb] = useState({ stage: 'idle', text: '' })
  const [error, setError] = useState('')
  const [mapReady, setMapReady] = useState(false)
  const [mode, setMode] = useState('2d')              // '2d' or '3d'
  const [view3d, setView3d] = useState(null)
  const [view3dReady, setView3dReady] = useState(false)

  const floor = floors.find((f) => f.id === viewId) || null   // the building whose plan is on screen

  const mapEl = useRef(null)
  const threeEl = useRef(null)
  const mapRef = useRef(null)
  const layerRef = useRef(null)

  // 1. Load the floor data; read ?from= from the QR link
  useEffect(() => {
    loadGraph()
      .then((g) => {
        const points = g.startPoints()
        setGraph(g)
        setFloors(g.floors)
        setViewId(g.floors[0].id)
        setStartPoints(points)
        const from = new URLSearchParams(window.location.search).get('from')
        const point = points.find((p) => p.code === from)
        if (point) {
          setStart(from)
          setViewId(point.floor)          // show the building the QR code is in
          track('qr_scan', from)
        }
      })
      .catch((e) => setError(e.message))
  }, [])

  // 2. Create the map once the floor plan info is here
  useEffect(() => {
    if (mode !== '2d' || !floor || !mapEl.current) return
    const map = L.map(mapEl.current, {
      crs: L.CRS.Simple,
      minZoom: -2,
      maxZoom: 2,
      zoomSnap: 0.25,
      attributionControl: false,
    })
    const bounds = [[0, 0], [floor.height, floor.width]]
    L.imageOverlay(`/${floor.image}`, bounds).addTo(map)
    map.fitBounds(bounds)
    map.setMaxBounds([[-150, -150], [floor.height + 150, floor.width + 150]])
    layerRef.current = L.layerGroup().addTo(map)
    mapRef.current = map
    setMapReady(true)
    return () => {
      map.remove()
      mapRef.current = null
      setMapReady(false)
    }
  }, [floor, mode])

  // 2b. 3D view. Three.js is only downloaded when someone switches to 3D.
  useEffect(() => {
    if (mode !== '3d' || !threeEl.current) return
    let cancelled = false
    let view = null
    import('./view3d.js')
      .then(({ createView3D }) => {
        if (cancelled) return
        view = createView3D(threeEl.current)
        setView3d(view)
      })
      .catch(() => {
        if (cancelled) return
        setError('3D view is not available on this device. Showing the 2D map instead.')
        setMode('2d')
      })
    return () => {
      cancelled = true
      if (view) view.dispose()
      setView3d(null)
      setView3dReady(false)
    }
  }, [mode])

  // 2c. Build the 3D model of the floor that is on screen
  useEffect(() => {
    if (!view3d || !floor) return
    let cancelled = false
    setView3dReady(false)
    view3d.showFloor(floor)
      .then(() => { if (!cancelled) setView3dReady(true) })
      .catch(() => { if (!cancelled) setError("Couldn't load the 3D model of this floor.") })
    return () => { cancelled = true }
  }, [view3d, floor])

  // 3. Search as the person types (instant, it runs on the phone)
  useEffect(() => {
    const q = query.trim()
    setResults(graph && q.length >= 2 ? graph.searchRooms(q) : [])
  }, [query, graph])

  // 4a. Show the building the person is standing in when they choose a start point
  useEffect(() => {
    if (graph && start) setViewId(graph.startFloor(start))
  }, [graph, start])

  // 4b. Work out the route whenever the start or the destination changes
  useEffect(() => {
    setFb({ stage: 'idle', text: '' })
    if (!graph || !start || !selected) {
      setRoute(null)
      return
    }
    setError('')
    if (graph.startFloor(start) !== selected.floor) {
      // different building: no route yet, just show where the room is
      setRoute(null)
      setViewId(selected.floor)
      return
    }
    const r = graph.route(start, selected.code)
    if (r) {
      setRoute(r)
      setViewId(r.floor)
      track('route', selected.code)
    } else {
      setRoute(null)
      setError('No walkable route found from here. Try a different starting point.')
    }
  }, [graph, start, selected])

  async function submitFeedback(helpful, comment = '') {
    setFb({ stage: 'sending', text: comment })
    const ok = await sendFeedback(helpful, comment, selected.code, start)
    setFb({ stage: ok ? 'sent' : 'failed', text: comment })
  }

  // 5. Draw the route (or just the start point) on the map
  const startPoint = startPoints.find((p) => p.code === start)
  const otherBuilding = Boolean(graph && start && selected && graph.startFloor(start) !== selected.floor)
  useEffect(() => {
    const map = mapRef.current
    const layer = layerRef.current
    if (!map || !layer || !floor) return
    layer.clearLayers()
    const toLatLng = (p) => [floor.height - p.y, p.x]
    const dot = (latlng, fill, radius) =>
      L.circleMarker(latlng, { radius, color: INK, weight: 3, fillColor: fill, fillOpacity: 1 }).addTo(layer)

    if (route && route.floor === floor.id) {
      const pts = route.path.map(toLatLng)
      L.polyline(pts, { color: INK, weight: 10, lineCap: 'round', lineJoin: 'round' }).addTo(layer)
      const line = L.polyline(pts, { color: SIGNAL, weight: 5, lineCap: 'round', lineJoin: 'round' }).addTo(layer)
      dot(pts[0], '#fff', 8).bindTooltip('You are here', {
        permanent: true, direction: 'bottom', className: 'map-label',
      })
      dot(pts[pts.length - 1], SIGNAL, 10).bindTooltip(route.to.name, {
        permanent: true, direction: 'top', className: 'map-label',
      })
      map.fitBounds(line.getBounds(), { padding: [60, 60], maxZoom: 1 })
    } else {
      if (startPoint && startPoint.floor === floor.id) {
        dot(toLatLng(startPoint), '#fff', 8).bindTooltip('You are here', {
          permanent: true, direction: 'bottom', className: 'map-label',
        })
      }
      // a room in the other building: mark where it is on its own plan
      const info = selected && graph ? graph.roomInfo(selected.code) : null
      if (otherBuilding && info && info.floor === floor.id) {
        dot(toLatLng(info), SIGNAL, 10).bindTooltip(info.name, {
          permanent: true, direction: 'top', className: 'map-label',
        })
      }
    }
  }, [route, startPoint, floor, mapReady, selected, otherBuilding, graph])

  // 5b. The same route, drawn in the 3D model
  useEffect(() => {
    if (mode !== '3d' || !view3d || !view3dReady || !floor) return
    const info = selected && graph ? graph.roomInfo(selected.code) : null
    if (route && route.floor === floor.id) {
      const p = route.path
      view3d.setOverlay({
        route: p,
        start: { x: p[0].x, y: p[0].y, label: 'You are here' },
        dest: { x: p[p.length - 1].x, y: p[p.length - 1].y, label: route.to.name },
      })
    } else {
      view3d.setOverlay({
        start: startPoint && startPoint.floor === floor.id ? { x: startPoint.x, y: startPoint.y, label: 'You are here' } : null,
        dest: otherBuilding && info && info.floor === floor.id ? { x: info.x, y: info.y, label: info.name } : null,
      })
    }
  }, [mode, view3d, view3dReady, floor, route, startPoint, selected, otherBuilding, graph])

  function pickRoom(room) {
    setSelected(room)
    setQuery('')
    setResults([])
  }

  const needStart = selected && !start

  return (
    <div className="app">
      <header className="top">
        <h1>Find a room</h1>
        <p>{floor ? floor.name : 'Loading floor plan'}</p>
      </header>

      <section className="inputs" aria-label="Where are you and where to">
        <label>
          <span>Where are you?</span>
          <select value={start} onChange={(e) => setStart(e.target.value)}>
            <option value="">Choose a spot near you</option>
            {floors.map((f) => (
              <optgroup key={f.id} label={f.name}>
                {startPoints.filter((p) => p.floor === f.id).map((p) => (
                  <option key={p.code} value={p.code}>{p.label}</option>
                ))}
              </optgroup>
            ))}
          </select>
        </label>
        {!start && <p className="hint">Scanning a QR code at an entrance sets this for you.</p>}

        <label>
          <span>Where do you want to go?</span>
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Room name, like plastic or toilet"
            autoComplete="off"
          />
        </label>

        {results.length > 0 && (
          <ul className="results">
            {results.map((r) => (
              <li key={r.code}>
                <button type="button" onClick={() => pickRoom(r)}>
                  <strong>{r.name}</strong>
                  <small>{r.floorName}, {r.code}</small>
                </button>
              </li>
            ))}
          </ul>
        )}
        {query.trim().length >= 2 && results.length === 0 && (
          <p className="hint">No room matches “{query.trim()}”. Try a shorter word.</p>
        )}
      </section>

      <div className="mapwrap">
        <div className="map-toolbar">
          {floors.length > 1 && (
            <div className="floor-tabs" role="group" aria-label="Choose a building">
              {floors.map((f) => (
                <button key={f.id} type="button" aria-pressed={f.id === viewId} onClick={() => setViewId(f.id)}>
                  {f.name}
                </button>
              ))}
            </div>
          )}
          <div className="view-toggle" role="group" aria-label="Choose 2D or 3D view">
            <button type="button" aria-pressed={mode === '2d'} onClick={() => setMode('2d')}>2D</button>
            <button type="button" aria-pressed={mode === '3d'} onClick={() => setMode('3d')}>3D</button>
          </div>
        </div>
        {mode === '3d' && (
          <p className="hint three-hint">Drag to turn the model. Pinch or scroll to zoom. Use two fingers to move it.</p>
        )}
        {mode === '2d' ? (
          <div ref={mapEl} className="map" role="img" aria-label="Floor plan with your route" />
        ) : (
          <div ref={threeEl} className="map map3d" role="img" aria-label="3D model of the floor with your route" />
        )}
      </div>

      <section className="details" aria-live="polite">
        {error && <p className="error" role="alert">{error}</p>}
        {!selected && !error && (
          <p className="empty">Pick where you are, then search for a room. Your route shows on the map.</p>
        )}
        {needStart && <p className="empty">Choose where you are to see the route to {selected.name}.</p>}
        {otherBuilding && (
          <>
            <h2>{selected.name}</h2>
            <p className="empty">
              This room is in {selected.floorName}, and you are in {startPoint.floorName}. Walk to {selected.floorName}
              and scan a QR code there, or pick a starting point in {selected.floorName}:
            </p>
            <div className="start-choices">
              {startPoints.filter((p) => p.floor === selected.floor).map((p) => (
                <button key={p.code} type="button" onClick={() => setStart(p.code)}>{p.label}</button>
              ))}
            </div>
          </>
        )}
        {route && (
          <>
            <h2>{route.to.name}</h2>
            <p className="summary">{route.distance_m} m, about {route.minutes} min walk</p>

            <div className="feedback">
              {fb.stage === 'idle' && (
                <>
                  <p className="fb-q">Did this help you find the room?</p>
                  <div className="fb-buttons">
                    <button type="button" onClick={() => submitFeedback(true)}>Yes</button>
                    <button type="button" onClick={() => setFb({ stage: 'why', text: '' })}>No</button>
                  </div>
                </>
              )}
              {fb.stage === 'why' && (
                <>
                  <label className="fb-q" htmlFor="fb-text">Sorry about that. What went wrong? (optional)</label>
                  <textarea
                    id="fb-text"
                    maxLength={500}
                    value={fb.text}
                    onChange={(e) => setFb({ stage: 'why', text: e.target.value })}
                  />
                  <p className="hint">Please don't write your name or phone number.</p>
                  <button type="button" className="fb-send" onClick={() => submitFeedback(false, fb.text)}>
                    Send
                  </button>
                </>
              )}
              {fb.stage === 'sending' && <p className="hint">Sending</p>}
              {fb.stage === 'sent' && <p className="fb-thanks">Thank you. This helps us fix the map.</p>}
              {fb.stage === 'failed' && (
                <>
                  <p className="error" role="alert">Couldn't send your answer. Check your connection.</p>
                  <button type="button" onClick={() => setFb({ stage: 'idle', text: fb.text })}>Try again</button>
                </>
              )}
            </div>
          </>
        )}
      </section>
    </div>
  )
}
