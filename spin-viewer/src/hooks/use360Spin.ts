import { useCallback, useEffect, useRef, useState } from 'react'
import type { KeyboardEvent, PointerEvent } from 'react'

export interface Use360SpinOptions {
  frameCount: number
  /** horizontal px of drag per frame */
  pxPerFrame: number
  /** auto-spin speed, frames per second */
  autoSpinFps: number
  /** inertia velocity half-life in ms */
  inertiaHalfLifeMs: number
  /** called whenever the visible frame changes (draw to canvas here, no React render) */
  onFrame: (frame: number) => void
  /** disable interaction (e.g. while preloading) */
  enabled?: boolean
}

const MIN_VELOCITY = 0.0015 // frames per ms; below this inertia stops
const VELOCITY_WINDOW_MS = 90 // pointer samples used to measure release speed

const mod = (n: number, m: number) => ((n % m) + m) % m

/**
 * Image-sequence spin logic: drag / swipe, momentum, auto-spin, keyboard.
 * Position is kept in a ref (float, unbounded) so dragging never re-renders React;
 * only `onFrame` runs, and only when the integer frame actually changes.
 */
export function use360Spin({
  frameCount,
  pxPerFrame,
  autoSpinFps,
  inertiaHalfLifeMs,
  onFrame,
  enabled = true,
}: Use360SpinOptions) {
  const [isDragging, setIsDragging] = useState(false)
  const [autoSpin, setAutoSpin] = useState(false)

  const pos = useRef(0) // float frame position
  const shown = useRef(-1) // last frame passed to onFrame
  const velocity = useRef(0) // frames per ms (inertia)
  const raf = useRef<number | null>(null)
  const lastTick = useRef(0)
  const drag = useRef<{ id: number; startX: number; startPos: number; samples: { t: number; x: number }[] } | null>(
    null,
  )
  const autoSpinRef = useRef(autoSpin)
  autoSpinRef.current = autoSpin
  const onFrameRef = useRef(onFrame)
  onFrameRef.current = onFrame

  const reducedMotion = useRef(false)
  useEffect(() => {
    const mq = window.matchMedia('(prefers-reduced-motion: reduce)')
    reducedMotion.current = mq.matches
    const h = (e: MediaQueryListEvent) => (reducedMotion.current = e.matches)
    mq.addEventListener('change', h)
    return () => mq.removeEventListener('change', h)
  }, [])

  const render = useCallback(
    (force = false) => {
      const f = mod(Math.round(pos.current), frameCount)
      if (force || f !== shown.current) {
        shown.current = f
        onFrameRef.current(f)
      }
    },
    [frameCount],
  )

  // ---- animation loop: inertia + auto-spin share one rAF ----
  const tick = useCallback(
    (now: number) => {
      const dt = Math.min(64, now - lastTick.current) // clamp after tab switches
      lastTick.current = now
      let active = false

      if (!drag.current && Math.abs(velocity.current) > MIN_VELOCITY) {
        pos.current += velocity.current * dt
        velocity.current *= Math.pow(0.5, dt / inertiaHalfLifeMs)
        active = true
      } else {
        velocity.current = 0
        if (autoSpinRef.current && !drag.current) {
          pos.current += (autoSpinFps * dt) / 1000
          active = true
        }
      }
      render()
      raf.current = active ? requestAnimationFrame(tick) : null
    },
    [autoSpinFps, inertiaHalfLifeMs, render],
  )

  const startLoop = useCallback(() => {
    if (raf.current != null) return
    lastTick.current = performance.now()
    raf.current = requestAnimationFrame(tick)
  }, [tick])

  const stopLoop = useCallback(() => {
    if (raf.current != null) cancelAnimationFrame(raf.current)
    raf.current = null
  }, [])

  useEffect(() => {
    if (autoSpin && enabled) startLoop()
  }, [autoSpin, enabled, startLoop])

  useEffect(() => stopLoop, [stopLoop])

  // ---- pointer handlers (mouse, touch and pen through Pointer Events) ----
  const onPointerDown = useCallback(
    (e: PointerEvent<HTMLElement>) => {
      if (!enabled || drag.current) return
      if (e.pointerType === 'mouse' && e.button !== 0) return
      e.currentTarget.setPointerCapture(e.pointerId)
      velocity.current = 0
      stopLoop()
      setAutoSpin(false)
      drag.current = { id: e.pointerId, startX: e.clientX, startPos: pos.current, samples: [{ t: e.timeStamp, x: e.clientX }] }
      setIsDragging(true)
    },
    [enabled, stopLoop],
  )

  const onPointerMove = useCallback(
    (e: PointerEvent<HTMLElement>) => {
      const d = drag.current
      if (!d || e.pointerId !== d.id) return
      // dragging right turns the near side of the car to the right
      pos.current = d.startPos + (e.clientX - d.startX) / pxPerFrame
      d.samples.push({ t: e.timeStamp, x: e.clientX })
      while (d.samples.length > 2 && e.timeStamp - d.samples[0].t > VELOCITY_WINDOW_MS) d.samples.shift()
      render()
    },
    [pxPerFrame, render],
  )

  const endDrag = useCallback(
    (e: PointerEvent<HTMLElement>, withInertia: boolean) => {
      const d = drag.current
      if (!d || e.pointerId !== d.id) return
      drag.current = null
      setIsDragging(false)
      if (e.currentTarget.hasPointerCapture(e.pointerId)) e.currentTarget.releasePointerCapture(e.pointerId)

      const first = d.samples[0]
      const age = e.timeStamp - (d.samples[d.samples.length - 1]?.t ?? e.timeStamp)
      const span = e.timeStamp - first.t
      // no momentum if the finger rested before lifting
      if (withInertia && !reducedMotion.current && span > 0 && age < 60) {
        velocity.current = (e.clientX - first.x) / span / pxPerFrame
        if (Math.abs(velocity.current) > MIN_VELOCITY) startLoop()
      }
    },
    [pxPerFrame, startLoop],
  )

  const onPointerUp = useCallback((e: PointerEvent<HTMLElement>) => endDrag(e, true), [endDrag])
  const onPointerCancel = useCallback((e: PointerEvent<HTMLElement>) => endDrag(e, false), [endDrag])

  const onKeyDown = useCallback(
    (e: KeyboardEvent<HTMLElement>) => {
      if (!enabled) return
      if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return
      e.preventDefault()
      setAutoSpin(false)
      velocity.current = 0
      pos.current = Math.round(pos.current) + (e.key === 'ArrowRight' ? 1 : -1)
      render()
    },
    [enabled, render],
  )

  /** jump to a frame (e.g. reset) */
  const setFrame = useCallback(
    (f: number) => {
      velocity.current = 0
      pos.current = f
      render(true)
    },
    [render],
  )

  /** redraw the current frame (after resize, zoom or image-set change) */
  const redraw = useCallback(() => render(true), [render])

  return {
    bind: { onPointerDown, onPointerMove, onPointerUp, onPointerCancel, onKeyDown },
    isDragging,
    autoSpin,
    setAutoSpin,
    setFrame,
    redraw,
    getFrame: () => mod(Math.round(pos.current), frameCount),
  }
}
