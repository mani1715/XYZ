import { PerspectiveCamera, Vector3 } from 'three'

// Project motes in a shallow volume in front of the camera. Out-of-focus
// highlights diffuse with distance from the focal plane, like a wide lens.
export function mount(canvas: HTMLCanvasElement) {
  const ctx = canvas.getContext('2d')
  if (!ctx) return
  const camera = new PerspectiveCamera(44, 1, 0.1, 16)
  const point = new Vector3()
  const lights = Array.from({ length: 62 }, () => ({
    x: Math.random() * 2 - 1,
    y: Math.random() * 2 - 1,
    z: 2 + Math.random() * 8,
    phase: Math.random() * 2 * Math.PI,
    speed: 0.008 + Math.random() * 0.012,
  }))
  let width = 0,
    height = 0,
    time = 0,
    last = 0,
    frame = 0
  let targetX = 0,
    targetY = 0
  function draw() {
    ctx!.clearRect(0, 0, width, height)
    camera.updateMatrixWorld()
    for (const m of lights) {
      const y = ((m.y + 1 + time * m.speed) % 2) - 1
      const scale = m.z * Math.tan((22 * Math.PI) / 180)
      point.set(m.x * scale * camera.aspect + Math.sin(m.phase + time * 0.33) * 0.075, y * scale, -m.z)
      point.project(camera)
      const x0 = ((point.x + 1) * width) / 2
      const y0 = ((1 - point.y) * height) / 2
      const blur = Math.abs(1 / m.z - 1 / 6)
      const radius = (1.35 + 215 * blur ** 2) * Math.min(2, height / 480 + 0.5)
      const opacity =
        (Math.max(0, 1 - y * y) * (0.6 + 0.4 * Math.sin(m.phase + time * 0.74))) / (2 + 38 * blur)
      const light = ctx!.createRadialGradient(x0, y0, 0, x0, y0, radius)
      light.addColorStop(0, `rgba(255,246,218,${opacity})`)
      light.addColorStop(0.6, `rgba(255,219,168,${opacity * 0.46})`)
      light.addColorStop(1, 'rgba(255,223,179,0)')
      ctx!.fillStyle = light
      ctx!.fillRect(x0 - radius, y0 - radius, radius * 2, radius * 2)
    }
  }
  function resize() {
    const ratio = Math.min(devicePixelRatio, 1.5)
    width = canvas.width = Math.round(canvas.clientWidth * ratio)
    height = canvas.height = Math.round(canvas.clientHeight * ratio)
    camera.aspect = Math.max(1, width) / Math.max(1, height)
    camera.updateProjectionMatrix()
    draw()
  }
  function tick(now: number) {
    frame = requestAnimationFrame(tick)
    if (now - last < 1000 / 30) return
    time += Math.min(0.08, (now - last) / 1000)
    last = now
    camera.position.x += (targetX - camera.position.x) * 0.065
    camera.position.y += (targetY - camera.position.y) * 0.065
    draw()
  }
  function mouse(event: PointerEvent) {
    if (event.pointerType !== 'mouse') return
    const r = canvas.getBoundingClientRect()
    targetX = ((event.clientX - r.left - r.width / 2) / Math.max(1, r.height)) * 0.12
    targetY = (-(event.clientY - r.top - r.height / 2) / Math.max(1, r.height)) * 0.12
  }
  const host = canvas.parentElement!.parentElement!
  const observer = new ResizeObserver(resize)
  observer.observe(canvas)
  host.addEventListener('pointermove', mouse)
  resize()
  frame = requestAnimationFrame(tick)
  return () => {
    observer.disconnect()
    host.removeEventListener('pointermove', mouse)
    cancelAnimationFrame(frame)
  }
}
