import { useCallback, useEffect, useRef, useState, type ReactNode } from 'react'
import { Pause, Play, RotateCcw, ZoomIn, ZoomOut } from 'lucide-react'
import { use360Spin } from '../hooks/use360Spin'
import { preloadFrames, type FrameSet } from '../lib/preloadFrames'
import {
  AUTO_SPIN_FPS,
  COLORWAYS,
  FRAME_COUNT,
  INERTIA_HALF_LIFE_MS,
  PX_PER_FRAME,
  ZOOM,
  frameUrl,
} from '../config/spin'

type Progress = { loaded: number; total: number }

export default function SpinViewer() {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const stageRef = useRef<HTMLDivElement>(null)

  const [colorId, setColorId] = useState(COLORWAYS[0].id)
  const [ready, setReady] = useState(false) // first set loaded
  const [progress, setProgress] = useState<Progress | null>({ loaded: 0, total: FRAME_COUNT })
  const [usedFallback, setUsedFallback] = useState(false)
  const [zoom, setZoom] = useState(1)

  const sets = useRef(new Map<string, Promise<FrameSet>>())
  const setProgressById = useRef(new Map<string, Progress>())
  const activeId = useRef(colorId)
  const current = useRef<FrameSet | null>(null)
  const zoomRef = useRef(zoom)
  zoomRef.current = zoom

  // ---------- drawing ----------
  const draw = useCallback((frame: number) => {
    const canvas = canvasRef.current
    const set = current.current
    if (!canvas || !set) return
    const img = set.images[frame]
    const ctx = canvas.getContext('2d')
    if (!ctx || !img) return
    const cw = canvas.width
    const ch = canvas.height
    ctx.setTransform(1, 0, 0, 1, 0, 0)
    ctx.fillStyle = '#FFFFFF'
    ctx.fillRect(0, 0, cw, ch)
    // object-fit: contain, then zoom around the centre
    const fit = Math.min(cw / img.naturalWidth, ch / img.naturalHeight) * zoomRef.current
    const w = img.naturalWidth * fit
    const h = img.naturalHeight * fit
    ctx.imageSmoothingEnabled = true
    ctx.imageSmoothingQuality = 'high'
    ctx.drawImage(img, (cw - w) / 2, (ch - h) / 2, w, h)
  }, [])

  const spin = use360Spin({
    frameCount: FRAME_COUNT,
    pxPerFrame: PX_PER_FRAME,
    autoSpinFps: AUTO_SPIN_FPS,
    inertiaHalfLifeMs: INERTIA_HALF_LIFE_MS,
    onFrame: draw,
    enabled: ready,
  })
  const { redraw } = spin

  // keep the canvas backing store matched to its CSS size × devicePixelRatio
  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ro = new ResizeObserver(() => {
      const dpr = Math.min(window.devicePixelRatio || 1, 2)
      const { width, height } = canvas.getBoundingClientRect()
      canvas.width = Math.round(width * dpr)
      canvas.height = Math.round(height * dpr)
      redraw()
    })
    ro.observe(canvas)
    return () => ro.disconnect()
  }, [redraw])

  useEffect(() => redraw(), [zoom, redraw])

  // ---------- preloading ----------
  const ensureSet = useCallback((id: string) => {
    let p = sets.current.get(id)
    if (!p) {
      const cw = COLORWAYS.find((c) => c.id === id) ?? COLORWAYS[0]
      const urls = Array.from({ length: FRAME_COUNT }, (_, i) => frameUrl(id, i))
      p = preloadFrames(urls, cw.swatch, (loaded, total) => {
        setProgressById.current.set(id, { loaded, total })
        if (activeId.current === id) setProgress(loaded < total ? { loaded, total } : null)
      })
      sets.current.set(id, p)
    }
    return p
  }, [])

  useEffect(() => {
    activeId.current = colorId
    let cancelled = false
    const known = setProgressById.current.get(colorId)
    setProgress(known && known.loaded >= known.total ? null : (known ?? { loaded: 0, total: FRAME_COUNT }))
    ensureSet(colorId).then((set) => {
      if (cancelled || activeId.current !== colorId) return
      current.current = set
      setUsedFallback(set.usedFallback)
      setProgress(null)
      setReady(true)
      redraw()
    })
    return () => {
      cancelled = true
    }
  }, [colorId, ensureSet, redraw])

  // ---------- controls ----------
  const changeZoom = (delta: number) =>
    setZoom((z) => Math.min(ZOOM.max, Math.max(ZOOM.min, +(z + delta).toFixed(2))))
  const reset = () => {
    spin.setAutoSpin(false)
    setZoom(1)
    spin.setFrame(0)
  }

  const loadingFirst = !ready
  const pct = progress ? Math.round((progress.loaded / progress.total) * 100) : 100

  return (
    <section className="relative flex min-h-[calc(100dvh-72px)] flex-col items-center justify-center overflow-hidden bg-white px-4 pb-28 pt-6 sm:pb-24">
      <div
        ref={stageRef}
        {...spin.bind}
        tabIndex={0}
        aria-label="360° exterior view. Drag, swipe or use the left and right arrow keys to rotate."
        aria-roledescription="360 degree viewer"
        className={[
          'relative aspect-[16/9] w-full max-w-[1200px] select-none outline-none',
          'touch-pan-y focus-visible:ring-2 focus-visible:ring-brand/40 rounded-lg',
          ready ? (spin.isDragging ? 'cursor-grabbing' : 'cursor-grab') : 'cursor-progress',
        ].join(' ')}
        style={{ touchAction: 'pan-y', WebkitUserSelect: 'none' }}
      >
        <canvas
          ref={canvasRef}
          className={`absolute inset-0 h-full w-full transition-opacity duration-500 ${
            loadingFirst ? 'opacity-0' : progress ? 'opacity-40' : 'opacity-100'
          }`}
        />

        {progress && (
          <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center gap-3">
            <div
              className="h-[3px] w-48 overflow-hidden rounded-full bg-gray-200"
              role="progressbar"
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={pct}
              aria-label="Loading frames"
            >
              <div className="h-full rounded-full bg-brand transition-[width] duration-150" style={{ width: `${pct}%` }} />
            </div>
            <span className="text-xs font-medium tracking-widest text-gray-400 tabular-nums">
              LOADING {progress.loaded}/{progress.total}
            </span>
          </div>
        )}

        {usedFallback && (
          <span className="pointer-events-none absolute left-2 top-2 rounded bg-gray-100 px-2 py-1 text-[10px] font-semibold tracking-widest text-gray-500">
            DEMO FRAMES
          </span>
        )}
      </div>

      <p
        className={`mt-3 text-sm text-[#6B7280] transition-opacity duration-300 ${
          spin.isDragging ? 'opacity-30' : ready ? 'opacity-100' : 'opacity-0'
        }`}
      >
        Click and drag to spin
      </p>

      {/* controls */}
      <div className="absolute inset-x-0 bottom-0 flex items-end justify-between gap-4 p-4 sm:p-6">
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2" role="radiogroup" aria-label="Paint colour">
            {COLORWAYS.map((c) => {
              const active = c.id === colorId
              return (
                <button
                  key={c.id}
                  type="button"
                  role="radio"
                  aria-checked={active}
                  aria-label={c.label}
                  title={c.label}
                  onClick={() => setColorId(c.id)}
                  onPointerEnter={() => ready && ensureSet(c.id)}
                  onFocus={() => ready && ensureSet(c.id)}
                  className={`h-7 w-7 rounded-full border border-black/10 transition-transform hover:scale-110 focus-visible:outline-none ${
                    active ? 'ring-2 ring-gray-900 ring-offset-2' : 'focus-visible:ring-2 focus-visible:ring-gray-400 focus-visible:ring-offset-2'
                  }`}
                  style={{ backgroundColor: c.swatch }}
                />
              )
            })}
          </div>
          <span className="hidden text-xs font-medium uppercase tracking-widest text-gray-500 md:inline">
            {COLORWAYS.find((c) => c.id === colorId)?.label}
          </span>
        </div>

        <div className="flex items-center gap-1.5">
          <IconButton
            label={spin.autoSpin ? 'Pause auto-spin' : 'Play auto-spin'}
            onClick={() => spin.setAutoSpin(!spin.autoSpin)}
            disabled={!ready}
            active={spin.autoSpin}
          >
            {spin.autoSpin ? <Pause size={16} /> : <Play size={16} />}
          </IconButton>
          <IconButton label="Zoom out" onClick={() => changeZoom(-ZOOM.step)} disabled={!ready || zoom <= ZOOM.min}>
            <ZoomOut size={16} />
          </IconButton>
          <IconButton label="Zoom in" onClick={() => changeZoom(ZOOM.step)} disabled={!ready || zoom >= ZOOM.max}>
            <ZoomIn size={16} />
          </IconButton>
          <IconButton label="Reset view" onClick={reset} disabled={!ready}>
            <RotateCcw size={16} />
          </IconButton>
        </div>
      </div>
    </section>
  )
}

function IconButton({
  label,
  onClick,
  disabled,
  active,
  children,
}: {
  label: string
  onClick: () => void
  disabled?: boolean
  active?: boolean
  children: ReactNode
}) {
  return (
    <button
      type="button"
      aria-label={label}
      title={label}
      onClick={onClick}
      disabled={disabled}
      aria-pressed={active}
      className={`flex h-9 w-9 items-center justify-center rounded-full border transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-gray-400 disabled:cursor-not-allowed disabled:opacity-40 ${
        active
          ? 'border-gray-900 bg-gray-900 text-white'
          : 'border-gray-200 bg-white text-gray-700 hover:border-gray-300 hover:bg-gray-50'
      }`}
    >
      {children}
    </button>
  )
}
