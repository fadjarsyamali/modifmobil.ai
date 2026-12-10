import { renderDummyCarSvg } from './dummyCar'

export interface FrameSet {
  images: HTMLImageElement[]
  /** true when one or more files were missing and generated dummy frames were used */
  usedFallback: boolean
}

function loadImage(src: string): Promise<HTMLImageElement> {
  return new Promise((resolve, reject) => {
    const img = new Image()
    img.decoding = 'async'
    img.onload = () => {
      // decode up front so the first draw of every frame is instant (no flicker)
      img.decode().then(() => resolve(img), () => resolve(img))
    }
    img.onerror = () => reject(new Error(`Failed to load ${src}`))
    img.src = src
  })
}

function dummyFrame(index: number, count: number, color: string) {
  const angle = Math.round((index * 360) / count)
  const svg = renderDummyCarSvg({ angle, bodyColor: color, frameIndex: index, frameCount: count })
  return loadImage(`data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`)
}

/**
 * Load every frame of a set before the viewer becomes interactive.
 * Missing files fall back to a generated dummy frame, so the viewer always works.
 */
export async function preloadFrames(
  urls: string[],
  fallbackColor: string,
  onProgress: (loaded: number, total: number) => void,
  signal?: AbortSignal,
): Promise<FrameSet> {
  let loaded = 0
  let usedFallback = false
  const total = urls.length
  onProgress(0, total)

  const images = await Promise.all(
    urls.map(async (url, i) => {
      let img: HTMLImageElement
      try {
        img = await loadImage(url)
      } catch {
        usedFallback = true
        img = await dummyFrame(i, total, fallbackColor)
      }
      if (!signal?.aborted) onProgress(++loaded, total)
      return img
    }),
  )
  return { images, usedFallback }
}
