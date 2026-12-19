// 3D view of one floor plan. Loaded only when someone switches to 3D, so 2D users never download Three.js.
//
//   const view = createView3D(containerDiv)
//   await view.showFloor(floor)                       // floor = { id, image, width, height, ... }
//   view.setOverlay({ route, start, dest })           // route = [{x, y}, ...], start/dest = { x, y, label }
//   view.dispose()
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import { CSS2DRenderer, CSS2DObject } from 'three/examples/jsm/renderers/CSS2DRenderer.js'
import { parseWalls, buildBoxes, routeSegments, frameFor } from './plan3d.js'

const WALL_H = 7.5           // wall height in plan pixels (stylised "dollhouse" height)
const PARTITION_H = 5.5      // thin partitions and interior details
const TILT = (50 * Math.PI) / 180
const DEFAULT_FIT = 0.70

// Vivid light-mode architectural palette
const BG_COLOR = 0xe6ecf2
const WALL_SHADE = { top: 0x60a5fa, south: 0x2563eb, east: 0x1d4ed8, west: 0x1e40af, north: 0x1e3a8a }
const PART_SHADE = { top: 0xbfdbfe, south: 0x93c5fd, east: 0x60a5fa, west: 0x3b82f6, north: 0x3b82f6 }

const planCache = new Map()

function drawSvgToCanvas(url, floor, maxWidth) {
  return new Promise((resolve, reject) => {
    const img = new Image()
    img.onload = () => {
      const w = Math.min(maxWidth, 4096)
      const canvas = document.createElement('canvas')
      canvas.width = w
      canvas.height = Math.round((w * floor.height) / floor.width)
      const ctx = canvas.getContext('2d')
      ctx.fillStyle = '#ffffff'
      ctx.fillRect(0, 0, canvas.width, canvas.height)
      ctx.drawImage(img, 0, 0, canvas.width, canvas.height)
      resolve(canvas)
    }
    img.onerror = () => reject(new Error('Could not load the floor plan picture'))
    img.src = url
  })
}

async function loadPlan(floor, maxTexture) {
  const key = `${floor.id}:${floor.image}`
  if (planCache.has(key)) return planCache.get(key)
  const url = '/' + floor.image
  const [svgText, canvas] = await Promise.all([
    fetch(url).then((r) => {
      if (!r.ok) throw new Error('Floor plan file not found')
      return r.text()
    }),
    drawSvgToCanvas(url, floor, Math.min(maxTexture, 3072)),
  ])
  const plan = { ...parseWalls(svgText), canvas }
  planCache.set(key, plan)
  return plan
}

function boxMesh(rects, height, shade) {
  const { positions, normals, indices } = buildBoxes(rects, height)
  const colors = new Float32Array(positions.length)
  const c = new THREE.Color()

  for (let i = 0; i < normals.length; i += 3) {
    const nx = normals[i]
    const ny = normals[i + 1]
    const nz = normals[i + 2]
    const hex =
      ny > 0.5 ? shade.top :
      nz > 0.5 ? shade.south :
      nz < -0.5 ? shade.north :
      nx > 0 ? shade.east : shade.west
    c.set(hex)
    colors[i] = c.r
    colors[i + 1] = c.g
    colors[i + 2] = c.b
  }

  const geo = new THREE.BufferGeometry()
  geo.setAttribute('position', new THREE.BufferAttribute(positions, 3))
  geo.setAttribute('normal', new THREE.BufferAttribute(normals, 3))
  geo.setAttribute('color', new THREE.BufferAttribute(colors, 3))
  geo.setIndex(new THREE.BufferAttribute(indices, 1))

  return new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ vertexColors: true }))
}

function label3d(text, x, z, lift, variant = '') {
  const el = document.createElement('div')
  el.className = variant ? `label3d label3d--${variant}` : 'label3d'
  el.textContent = text
  const obj = new CSS2DObject(el)
  obj.position.set(x, lift, z)
  obj.center.set(0.5, 1)
  return obj
}

function sampleRouteAt(points, t) {
  if (!points || points.length === 0) return null
  if (points.length === 1) return { x: points[0].x, y: points[0].y }

  const segLengths = []
  let total = 0
  for (let i = 0; i < points.length - 1; i++) {
    const dx = points[i + 1].x - points[i].x
    const dy = points[i + 1].y - points[i].y
    const len = Math.hypot(dx, dy)
    segLengths.push(len)
    total += len
  }
  if (total === 0) return { x: points[0].x, y: points[0].y }

  let targetDist = (t % 1) * total
  for (let i = 0; i < segLengths.length; i++) {
    const len = segLengths[i]
    if (targetDist <= len || i === segLengths.length - 1) {
      const ratio = len === 0 ? 0 : Math.min(1, Math.max(0, targetDist / len))
      return {
        x: points[i].x + (points[i + 1].x - points[i].x) * ratio,
        y: points[i].y + (points[i + 1].y - points[i].y) * ratio,
      }
    }
    targetDist -= len
  }
  return { x: points[points.length - 1].x, y: points[points.length - 1].y }
}

export function createView3D(container, { fit = DEFAULT_FIT } = {}) {
  const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' })
  renderer.setClearColor(BG_COLOR)
  renderer.outputColorSpace = THREE.SRGBColorSpace
  renderer.domElement.style.display = 'block'
  renderer.domElement.style.width = '100%'
  renderer.domElement.style.height = '100%'
  renderer.domElement.style.touchAction = 'none'

  const labelRenderer = new CSS2DRenderer()
  Object.assign(labelRenderer.domElement.style, {
    position: 'absolute',
    top: '0',
    left: '0',
    width: '100%',
    height: '100%',
    pointerEvents: 'none',
  })

  container.appendChild(renderer.domElement)
  container.appendChild(labelRenderer.domElement)

  const scene = new THREE.Scene()
  const camera = new THREE.PerspectiveCamera(38, 1, 2, 12000)
  const controls = new OrbitControls(camera, renderer.domElement)
  controls.enableDamping = false
  controls.screenSpacePanning = false
  controls.minDistance = 25
  controls.maxDistance = 1600
  controls.zoomSpeed = 1.2
  controls.minPolarAngle = 0.12
  controls.maxPolarAngle = Math.PI * 0.47
  controls.touches = { ONE: THREE.TOUCH.ROTATE, TWO: THREE.TOUCH.DOLLY_PAN }

  let floorGroup = null
  let overlay = null
  let plan = null
  let lastFrameSpec = null
  let loadToken = 0
  let disposed = false
  let raf = 0
  let animRaf = 0
  let activeRoute = null
  let pulseMesh = null
  let destBeacon = null
  const destBaseY = 10.5

  function renderFrame() {
    if (disposed) return
    renderer.render(scene, camera)
    labelRenderer.render(scene, camera)
  }

  function render() {
    raf = 0
    renderFrame()
  }

  const requestRender = () => {
    if (!raf && !disposed) raf = requestAnimationFrame(render)
  }

  function animateOverlay(now) {
    animRaf = 0
    if (disposed || !overlay) return

    const sec = now * 0.001
    if (pulseMesh && activeRoute && activeRoute.length > 1) {
      const pos = sampleRouteAt(activeRoute, (sec * 0.22) % 1)
      if (pos) {
        pulseMesh.position.set(pos.x, 3.6 + Math.sin(sec * 5) * 0.25, pos.y)
      }
    }
    if (destBeacon) {
      destBeacon.position.y = destBaseY + Math.sin(sec * 3.0) * 1.1
    }

    renderFrame()
    if (activeRoute?.length > 1 || destBeacon) {
      animRaf = requestAnimationFrame(animateOverlay)
    }
  }

  function startOverlayAnimation() {
    if (animRaf || disposed) return
    if (activeRoute?.length > 1 || destBeacon) {
      animRaf = requestAnimationFrame(animateOverlay)
    }
  }

  function stopOverlayAnimation() {
    if (animRaf) {
      cancelAnimationFrame(animRaf)
      animRaf = 0
    }
  }

  controls.addEventListener('change', requestRender)

  function applyFrame(spec, customFit = fit) {
    if (!spec) return
    const { cx, cz, size } = spec
    const half = (camera.fov * Math.PI) / 360
    const effAspect = camera.aspect >= 1 ? 1 : Math.max(0.75, camera.aspect)
    const rawDist = ((size / 2) / (Math.tan(half) * effAspect)) * customFit
    const dist = THREE.MathUtils.clamp(rawDist, controls.minDistance, controls.maxDistance)

    controls.target.set(cx, 0, cz)
    camera.position.set(cx, Math.sin(TILT) * dist, cz + Math.cos(TILT) * dist)
    camera.lookAt(controls.target)
    controls.update()
    requestRender()
  }

  function frame(spec, customFit = fit) {
    lastFrameSpec = { spec, customFit }
    applyFrame(spec, customFit)
  }

  function handleDoubleClick() {
    if (!plan) return
    if (activeRoute && activeRoute.length > 1) {
      frame(frameFor(activeRoute, plan.width, plan.height), fit)
    } else {
      frame(frameFor(null, plan.width, plan.height), fit)
    }
  }

  renderer.domElement.addEventListener('dblclick', handleDoubleClick)

  function resize() {
    if (disposed) return
    const w = container.clientWidth
    const h = container.clientHeight
    if (!w || !h) return
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2))
    renderer.setSize(w, h)
    labelRenderer.setSize(w, h)
    camera.aspect = w / h
    camera.updateProjectionMatrix()
    if (lastFrameSpec) {
      applyFrame(lastFrameSpec.spec, lastFrameSpec.customFit)
    }
    requestRender()
  }

  const ro = new ResizeObserver(resize)
  ro.observe(container)
  window.addEventListener('resize', resize)
  if (window.visualViewport) {
    window.visualViewport.addEventListener('resize', resize)
  }

  function disposeObject(obj) {
    obj.traverse((o) => {
      if (o.geometry) o.geometry.dispose()
      if (o.material) {
        const mats = Array.isArray(o.material) ? o.material : [o.material]
        mats.forEach((m) => {
          if (m.map) m.map.dispose()
          m.dispose()
        })
      }
      if (o.element && o.element.parentNode) {
        o.element.parentNode.removeChild(o.element)
      }
    })
  }

  function clearOverlay() {
    stopOverlayAnimation()
    activeRoute = null
    pulseMesh = null
    destBeacon = null
    if (overlay) {
      scene.remove(overlay)
      disposeObject(overlay)
      overlay = null
    }
  }

  function clearFloor() {
    clearOverlay()
    if (floorGroup) {
      scene.remove(floorGroup)
      disposeObject(floorGroup)
      floorGroup = null
    }
  }

  async function showFloor(floor) {
    const token = ++loadToken
    clearFloor()
    const loaded = await loadPlan(floor, renderer.capabilities.maxTextureSize)
    if (disposed || token !== loadToken) return
    plan = loaded
    const { width, height } = plan
    floorGroup = new THREE.Group()

    const tex = new THREE.CanvasTexture(plan.canvas)
    tex.colorSpace = THREE.SRGBColorSpace
    tex.anisotropy = renderer.capabilities.getMaxAnisotropy()

    const ground = new THREE.Mesh(
      new THREE.PlaneGeometry(width, height),
      new THREE.MeshBasicMaterial({ map: tex })
    )
    ground.rotation.x = -Math.PI / 2
    ground.position.set(width / 2, 0.1, height / 2)
    floorGroup.add(ground)

    const slab = new THREE.Mesh(
      new THREE.BoxGeometry(width + 12, 5, height + 12),
      new THREE.MeshBasicMaterial({ color: 0xcbd5e1 })
    )
    slab.position.set(width / 2, -2.55, height / 2)
    floorGroup.add(slab)

    const plinth = new THREE.Mesh(
      new THREE.BoxGeometry(width + 24, 3, height + 24),
      new THREE.MeshBasicMaterial({ color: 0x94a3b8 })
    )
    plinth.position.set(width / 2, -6.6, height / 2)
    floorGroup.add(plinth)

    floorGroup.add(boxMesh(plan.details, PARTITION_H, PART_SHADE))
    floorGroup.add(boxMesh(plan.walls, WALL_H, WALL_SHADE))

    scene.add(floorGroup)
    resize()
    frame(frameFor(null, width, height), fit)
  }

  function setOverlay({ route, start, dest } = {}) {
    if (!plan) return
    clearOverlay()
    overlay = new THREE.Group()
    activeRoute = Array.isArray(route) && route.length > 1 ? route : null

    const yellow = new THREE.MeshBasicMaterial({ color: 0xffc20e })
    const navy = new THREE.MeshBasicMaterial({ color: 0x10263f })
    const white = new THREE.MeshBasicMaterial({ color: 0xffffff })

    if (activeRoute) {
      for (const s of routeSegments(activeRoute)) {
        const edge = new THREE.Mesh(new THREE.BoxGeometry(s.length + 3.2, 1.0, 9.4), navy)
        edge.position.set(s.cx, 0.7, s.cz)
        edge.rotation.y = -s.angle

        const line = new THREE.Mesh(new THREE.BoxGeometry(s.length, 1.0, 5.2), yellow)
        line.position.set(s.cx, 1.8, s.cz)
        line.rotation.y = -s.angle

        overlay.add(edge, line)
      }
      for (const p of activeRoute) {
        const a = new THREE.Mesh(new THREE.CylinderGeometry(4.7, 4.7, 1.0, 18), navy)
        a.position.set(p.x, 0.7, p.y)

        const b = new THREE.Mesh(new THREE.CylinderGeometry(2.6, 2.6, 1.0, 18), yellow)
        b.position.set(p.x, 1.8, p.y)

        overlay.add(a, b)
      }

      pulseMesh = new THREE.Mesh(new THREE.SphereGeometry(4.2, 18, 14), white)
      const firstPt = activeRoute[0]
      pulseMesh.position.set(firstPt.x, 3.6, firstPt.y)
      overlay.add(pulseMesh)
    }

    if (start) {
      const pad = new THREE.Mesh(new THREE.CylinderGeometry(5.5, 6.2, 1.0, 20), navy)
      pad.position.set(start.x, 0.8, start.y)
      const ring = new THREE.Mesh(new THREE.SphereGeometry(6.5, 20, 14), navy)
      ring.position.set(start.x, 8.2, start.y)
      const dot = new THREE.Mesh(new THREE.SphereGeometry(4.6, 20, 14), white)
      dot.position.set(start.x, 8.6, start.y)
      overlay.add(pad, ring, dot, label3d(start.label || 'You are here', start.x, start.y, 23, 'start'))
    }

    if (dest) {
      const pad = new THREE.Mesh(new THREE.CylinderGeometry(7.2, 8.0, 1.0, 20), navy)
      pad.position.set(dest.x, 0.8, dest.y)

      const beaconGroup = new THREE.Group()
      beaconGroup.position.set(dest.x, destBaseY, dest.y)
      const ring = new THREE.Mesh(new THREE.SphereGeometry(9, 20, 14), navy)
      const dot = new THREE.Mesh(new THREE.SphereGeometry(7, 20, 14), yellow)
      dot.position.y = 0.4
      beaconGroup.add(ring, dot)
      destBeacon = beaconGroup

      overlay.add(pad, beaconGroup, label3d(dest.label || '', dest.x, dest.y, 29, 'dest'))
    }

    scene.add(overlay)
    startOverlayAnimation()

    if (activeRoute) frame(frameFor(activeRoute, plan.width, plan.height), fit)
    else if (dest) frame(frameFor([dest], plan.width, plan.height), fit)
    requestRender()
  }

  function dispose() {
    disposed = true
    if (raf) cancelAnimationFrame(raf)
    stopOverlayAnimation()
    ro.disconnect()
    window.removeEventListener('resize', resize)
    if (window.visualViewport) {
      window.visualViewport.removeEventListener('resize', resize)
    }
    renderer.domElement.removeEventListener('dblclick', handleDoubleClick)
    controls.dispose()
    clearFloor()
    renderer.dispose()
    if (renderer.forceContextLoss) renderer.forceContextLoss()
    renderer.domElement.remove()
    labelRenderer.domElement.remove()
  }

  function drawSvgToCanvas(url, floor, maxWidth) {
  return new Promise((resolve, reject) => {
    const img = new Image()
    img.onload = () => {
      const dpr = Math.min(window.devicePixelRatio || 1, 2)
      const w = Math.min(Math.round(maxWidth * dpr), 4096)
      const canvas = document.createElement('canvas')
      canvas.width = w
      canvas.height = Math.round((w * floor.height) / floor.width)
      const ctx = canvas.getContext('2d')
      ctx.imageSmoothingEnabled = true
      ctx.imageSmoothingQuality = 'high'
      ctx.fillStyle = '#ffffff'
      ctx.fillRect(0, 0, canvas.width, canvas.height)
      ctx.drawImage(img, 0, 0, canvas.width, canvas.height)
      resolve(canvas)
    }
    img.onerror = () => reject(new Error('Could not load the floor plan picture'))
    img.src = url
  })
}
  resize()
  return { showFloor, setOverlay, resize, dispose }
}