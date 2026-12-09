---
name: modifmobil-post
description: Buat post carousel Instagram @modifmobil.ai dari gambar before/after milik user — susun slide 4:5, caption dan hashtag. Pakai saat user mengirim/menyebut gambar mobil, minta "buat post", "bikin carousel", "caption", "hashtag", atau ubah branding akun modifmobil.ai.
---

# Post carousel @modifmobil.ai

**Gambar selalu dari user.** Tugasmu hanya menyusun carousel, caption dan hashtag.
Jangan membuat, meminta, atau menulis prompt gambar AI kecuali user memintanya.

Toolkit: `python -m modifmobil ...` (butuh `pip install -r requirements.txt`).
Brand kit (warna, font, nama sisi, gaya, bank hashtag) di `brand/brand.yaml` — jangan hardcode.

## Struktur carousel (jangan diubah tanpa diminta)
1. Slide 1 — teaser collage: BEFORE (atas) vs AFTER (bawah), sambungan miring oranye, judul besar.
2. Per sisi yang ada fotonya (depan, depan_samping, samping, belakang, belakang_samping),
   masing-masing diikuti slide DETAIL (crop zoom dari foto yang sama: BEFORE atas, AFTER bawah).
3. Slide terakhir — spek lengkap + CTA. Maksimal 20 slide.

## Alur kerja
1. **Masukkan gambar user**:
   `python -m modifmobil import <folder-gambar> <slug> --make X --model Y --year Z --color "..." --style <gaya>`
   Nama file dikenali otomatis (before/sebelum/stock, after/sesudah/modif + depan/front, samping/side, dst).
   File yang tidak dikenali (mis. `IMG_2031.jpg`) → **buka gambarnya**, tentukan sendiri before/after dan sisinya,
   lalu salin ke `posts/<slug>/images/<before|after>_<sisi>.<ext>`. Kalau ragu, tanya user.
   Sisi yang tidak ada fotonya dilewati otomatis; sampaikan ke user.
2. **Lihat gambar AFTER** untuk mengenali mobil & modifnya, lalu isi `posts/<slug>/post.yaml`:
   `car`, `style` (`stance, jdm, offroad, widebody, luxury, rally, racing, retro`), `title`,
   dan `mods` — hanya modif yang **benar-benar terlihat** di gambar. Tiap modif: `part` + `detail`
   (Indonesia, pendek, muat 1 baris) + `angles` (sisi tempat modif terlihat, 1–4 per sisi).
   Jangan mengarang merek part; sebut tipenya (mis. "velg 6-spoke bronze"). Kalau user memberi spek, pakai spek itu.
   **Slide detail** (`details:` di post.yaml) — wajib kalau fotonya sedikit (mis. cuma depan & belakang):
   jalankan `python -m modifmobil grid posts/<slug>`, **lihat** `out/grid/after_<sisi>.jpg`, lalu isi `box`
   [x0, y0, x1, y1] tepat di sekitar part yang dimodif (lampu, grille/bumper, velg, spoiler, knalpot/diffuser).
   Cek juga grid BEFORE; kalau posisinya beda, isi `before_box`. 2–3 detail per sisi sudah cukup.
   Hapus contoh detail dari template yang tidak sesuai foto.
   **Percantik**: `enhance: punchy` (default). Foto sudah bagus/gelap → `natural`; mood malam → `cinematic`.
3. **Build**: `python -m modifmobil build posts/<slug>` → `out/slide_XX.jpg`, `out/preview.jpg`, `out/caption.txt`, `out/hashtags.txt`.
4. **Cek visual** `out/preview.jpg` (dan slide yang meragukan). Kalau mobil terpotong/terlalu kecil, atur
   `angles.<sisi>.focus` [x, y 0..1] dan `zoom` (≥1), atau `box`, atau `fit: contain`, lalu `render` ulang.
   Kalau crop detail meleset dari part-nya, perbaiki `box` dan render ulang sampai pas.
   Kalau cover kurang pas, ganti `cover.angle`.
5. **Caption**: hasil template sudah siap pakai; `--variant N` memberi variasi lain. Kalau user minta lebih kreatif,
   tulis ulang: hook 1 baris, bahasa santai anak otomotif Indonesia, daftar spek, ajakan geser, pertanyaan untuk
   komentar, CTA (DM/save/follow), disclaimer konsep AI, lalu hashtag dari `out/hashtags.txt` (patuhi `max_hashtags`).
6. Kirim `out/preview.jpg` ke user dan sebutkan folder `out/` berisi slide yang siap upload berurutan.

## Aturan konten
- Kalau gambarnya hasil AI, tetap beri label (sudah ada di slide + disclaimer caption); sarankan label "AI info" saat upload.
- Foto mobil milik follower: pakai hanya kalau mereka kirim sendiri / izin, dan kredit di caption.
