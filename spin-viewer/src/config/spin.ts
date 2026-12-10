/**
 * Spin configuration. To use real photos, change this file only:
 * - put frames in public/assets/car-360/<colorway id>/frame_01.webp … frame_NN.webp
 * - set FRAME_COUNT / FRAME_EXT to match
 * - edit COLORWAYS (one entry per folder)
 */
export const FRAME_COUNT = 36
export const FRAME_EXT = 'webp'
export const BASE_PATH = '/assets/car-360'

/** Horizontal drag distance (px) needed to advance one frame. */
export const PX_PER_FRAME = 15
/** Auto-spin speed in frames per second. */
export const AUTO_SPIN_FPS = 8
/** Inertia: velocity half-life in ms (bigger = longer glide). */
export const INERTIA_HALF_LIFE_MS = 220

export const ZOOM = { min: 1, max: 2.5, step: 0.25 }

export interface Colorway {
  id: string // folder name
  label: string
  swatch: string // swatch color shown in the UI
}

export const COLORWAYS: Colorway[] = [
  { id: 'orange', label: 'Sunset Orange', swatch: '#E87A24' },
  { id: 'silver', label: 'Lunar Silver', swatch: '#C9CDD2' },
  { id: 'black', label: 'Obsidian Black', swatch: '#1F2125' },
  { id: 'blue', label: 'Pastel Sky Blue', swatch: '#8EC5E8' },
]

const pad = (n: number) => String(n).padStart(2, '0')

export function frameUrl(colorId: string, index: number): string {
  return `${BASE_PATH}/${colorId}/frame_${pad(index + 1)}.${FRAME_EXT}`
}
