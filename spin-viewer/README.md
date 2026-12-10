# AUTO360 — 360° Exterior Spin Viewer

Viewer 360° berbasis **image sequence** (36 frame), dibuat dengan Vite + React + TypeScript + Tailwind CSS v4 + Lucide.

## Menjalankan

```bash
cd spin-viewer
npm install
npm run dev        # http://localhost:5173
npm run build      # hasil produksi di dist/
```

## Struktur

```
spin-viewer/
├─ public/assets/car-360/<warna>/frame_01.webp … frame_36.webp   ← frame (sekarang dummy)
├─ scripts/generate-dummy-frames.ts   ← generator frame dummy (npm run gen:frames)
└─ src/
   ├─ config/spin.ts          ← SATU-SATUNYA file yang perlu diubah untuk foto asli
   ├─ hooks/use360Spin.ts     ← drag/swipe, momentum, auto-spin, keyboard
   ├─ lib/preloadFrames.ts    ← preloader + progress, fallback dummy kalau file hilang
   ├─ lib/dummyCar.ts         ← mobil 3D sederhana → SVG (dipakai generator & fallback)
   ├─ components/Navbar.tsx
   ├─ components/SpinViewer.tsx
   └─ App.tsx
```

## Fitur

- Drag mouse / swipe sentuh (Pointer Events): setiap 15 px horizontal = 1 frame, berputar terus tanpa batas (36 → 1 → 36).
- Momentum: kalau dilepas dengan cepat, putaran melambat pelan-pelan. Tidak aktif kalau sistem diset *reduce motion*.
- Preloader: semua frame dimuat dan di-decode dulu, dengan progress bar. Setelah itu digambar ke `<canvas>` tanpa kedip.
- Auto-spin (play/pause), zoom in/out (1×–2,5×), reset, pilihan warna (tiap warna = satu folder frame).
- `touch-action: pan-y`: geser horizontal memutar mobil, geser vertikal tetap menggulir halaman.
- Keyboard: fokus ke viewer, lalu tekan ← / →.

## Mengganti frame dummy dengan foto asli

1. **Siapkan foto.** Foto diambil berurutan mengelilingi mobil dengan arah yang sama. Ukuran, posisi kamera dan latar harus sama untuk semua foto. Disarankan 1600×900 atau lebih, format WebP, dan latar putih supaya menyatu dengan halaman.
2. **Beri nama `frame_01.webp` … `frame_36.webp`.** Frame 01 adalah sudut awal. Urutan frame menentukan arah putar: drag ke kanan berarti nomor frame naik.
3. **Taruh per warna**, contoh: `public/assets/car-360/merah/frame_01.webp …`
4. **Edit `src/config/spin.ts`:**
   ```ts
   export const FRAME_COUNT = 36        // jumlah foto per warna (mis. 24, 36, 72)
   export const FRAME_EXT = 'webp'      // atau 'jpg' / 'png'
   export const COLORWAYS = [
     { id: 'merah', label: 'Merah Ferrari', swatch: '#C1121F' },  // id = nama folder
   ]
   ```
   Kalau cuma satu warna, isi satu entri saja. Pilihan warna tetap tampil satu.
5. Kalau ada file yang tidak ditemukan, viewer otomatis memakai frame dummy dan menampilkan label **DEMO FRAMES**. Label ini muncul kalau nama atau folder fotonya salah.
6. Folder dummy (`orange`, `silver`, `black`, `blue`) boleh dihapus.

Konversi JPG ke WebP sekaligus (butuh `cwebp`, atau pakai `npx sharp-cli`):

```bash
for f in *.jpg; do cwebp -q 82 "$f" -o "${f%.jpg}.webp"; done
```

Pengaturan lain di `spin.ts`: `PX_PER_FRAME` (sensitivitas drag), `AUTO_SPIN_FPS` (kecepatan auto-spin), `INERTIA_HALF_LIFE_MS` (lamanya momentum), `ZOOM`.
