/**
 * Generates dummy 360° frames for every colorway:
 *   public/assets/car-360/<colorway>/frame_01.webp … frame_36.webp
 * Run: npm run gen:frames
 */
import { mkdir, writeFile } from 'node:fs/promises'
import { join } from 'node:path'
import sharp from 'sharp'
import { renderDummyCarSvg } from '../src/lib/dummyCar.ts'
import { BASE_PATH, COLORWAYS, FRAME_COUNT, frameUrl } from '../src/config/spin.ts'

const root = join(import.meta.dirname, '..', 'public')

for (const cw of COLORWAYS) {
  await mkdir(join(root, BASE_PATH, cw.id), { recursive: true })
  const jobs = Array.from({ length: FRAME_COUNT }, async (_, i) => {
    const angle = Math.round((i * 360) / FRAME_COUNT)
    const svg = renderDummyCarSvg({ angle, bodyColor: cw.swatch, frameIndex: i, frameCount: FRAME_COUNT })
    const webp = await sharp(Buffer.from(svg)).webp({ quality: 82 }).toBuffer()
    await writeFile(join(root, frameUrl(cw.id, i)), webp)
  })
  await Promise.all(jobs)
  console.log(`✓ ${cw.id}: ${FRAME_COUNT} frames`)
}
