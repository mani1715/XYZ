import { useEffect, useRef, useState } from 'react'

export type SceneName = 'maternity' | 'ultrasound' | 'nursery' | 'doctor-scene' | 'admin-scene'
const modulePath = '/static/nursery.js'
const preference = 'bondam-motion'
const reduced = '(prefers-reduced-motion: reduce)'

function initiallyPaused() {
  if (matchMedia(reduced).matches) return true
  try {
    return localStorage.getItem(preference) === 'paused'
  } catch {
    return false
  }
}

export function useScene(scene: SceneName, suspended: boolean) {
  const host = useRef<HTMLDivElement>(null)
  const canvas = useRef<HTMLCanvasElement>(null)
  const [paused, pause] = useState(initiallyPaused)
  const [visible, setVisible] = useState(false)
  const [playing, setPlaying] = useState<SceneName>()
  const [errors, setErrors] = useState<SceneName[]>([])
  const failed = errors.includes(scene)
  const active = visible && !suspended && !paused && !failed
  const moving = active && playing === scene

  useEffect(() => {
    const motion = matchMedia(reduced)
    let onScreen = typeof IntersectionObserver === 'undefined'
    const update = () => setVisible(onScreen && !document.hidden)
    const observer = onScreen
      ? null
      : new IntersectionObserver(([entry]) => {
          onScreen = entry.isIntersecting
          update()
        })
    observer?.observe(host.current!)
    update()
    const change = () => pause(initiallyPaused())
    const sync = (e: StorageEvent) => {
      if (e.key === preference || e.key === null) change()
    }
    document.addEventListener('visibilitychange', update)
    motion.addEventListener('change', change)
    window.addEventListener('storage', sync)
    return () => {
      observer?.disconnect()
      document.removeEventListener('visibilitychange', update)
      motion.removeEventListener('change', change)
      window.removeEventListener('storage', sync)
    }
  }, [])

  useEffect(() => {
    if (!active) return
    const video = host.current!.querySelector<HTMLVideoElement>('video[data-active="true"]')!
    let cancelled = false
    const fail = () => {
      if (!cancelled) setErrors((prev) => (prev.includes(scene) ? prev : [...prev, scene]))
    }
    const start = () => setPlaying(scene)
    const stop = () => setPlaying(undefined)
    video.addEventListener('playing', start)
    video.addEventListener('waiting', stop)
    video.addEventListener('pause', stop)
    video.addEventListener('error', fail)
    video.muted = true
    if (!video.src) video.src = '/static/' + scene + '.webm'
    video.play().catch((err: DOMException) => {
      if (cancelled) return
      if (err.name === 'NotAllowedError' || err.name === 'AbortError') pause(true)
      else fail()
    })
    return () => {
      cancelled = true
      video.removeEventListener('playing', start)
      video.removeEventListener('waiting', stop)
      video.removeEventListener('pause', stop)
      video.removeEventListener('error', fail)
      video.pause()
      stop()
    }
  }, [active, scene])

  useEffect(() => {
    if (!moving || scene === 'ultrasound') return
    let cancelled = false
    let dispose: (() => void) | undefined
    import(modulePath)
      .then((m: typeof import('./nursery')) => {
        if (!cancelled) dispose = m.mount(canvas.current!)
      })
      .catch(() => {
        /* The film can play without the light layer. */
      })
    return () => {
      cancelled = true
      dispose?.()
    }
  }, [moving, scene])

  function toggle() {
    try {
      localStorage.setItem(preference, paused ? 'playing' : 'paused')
    } catch {}
    pause(!paused)
  }
  return { host, canvas, paused, moving, failed, toggle }
}
