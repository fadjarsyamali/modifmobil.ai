---
name: modifmobil-post
description: Buat post carousel Instagram @modifmobil.ai (konsep modifikasi mobil hasil AI) — dari ide mobil sampai prompt gambar AI, slide 4:5, caption dan hashtag. Pakai saat user minta "buat post", "konten baru", "modif <mobil>", "caption", "hashtag", "render carousel", atau ubah branding akun modifmobil.ai.
---

# Post carousel @modifmobil.ai

Toolkit ada di repo ini (`python -m modifmobil ...`, butuh `pip install -r requirements.txt`).
Brand kit (warna, font, nama sisi, gaya modif, bank hashtag) ada di `brand/brand.yaml` —
selalu baca file itu, jangan hardcode warna atau hashtag.

## Struktur carousel (jangan diubah tanpa diminta)
1. Slide 1 — teaser collage: BEFORE (atas, desaturasi) vs AFTER (bawah), sambungan miring oranye, judul besar.
2. Slide 2–6 — zoom fokus per sisi: depan, depan_samping, samping, belakang, belakang_samping.
   Foto AFTER full + thumbnail BEFORE, label sisi, maks 4 poin modif bernomor.
3. Slide terakhir — spek lengkap + CTA (DM / save / follow).

## Alur kerja
1. **Ide**: tanyakan/tentukan mobil (merk, model, tahun, warna) dan gaya (`stance, jdm, offroad, widebody, luxury, rally, racing, retro`).
   Mobil populer di Indonesia + gaya yang masuk akal = engagement tinggi.
2. **Scaffold**: `python -m modifmobil new <slug> --make X --model Y --year Z --color "..." --style jdm`
3. **Isi `posts/<slug>/post.yaml`**: 5–8 modif. Tiap modif punya `part` + `detail` (Indonesia, pendek — muat 1 baris di slide),
   `prompt` (Inggris, untuk AI gambar) dan `angles` (sisi mana modif itu terlihat). Pastikan tiap sisi punya 1–4 modif.
4. **Prompt AI**: `python -m modifmobil prompts posts/<slug>` → `out/prompts.md`. User generate gambar di tool AI-nya,
   simpan sebagai `images/before_<sisi>.jpg` & `images/after_<sisi>.jpg`.
5. **Build**: `python -m modifmobil build posts/<slug>` → `out/slide_XX.jpg`, `out/preview.jpg`, `out/caption.txt`, `out/hashtags.txt`.
6. **Cek visual**: buka `out/preview.jpg`. Kalau mobil terpotong/terlalu kecil, atur `angles.<sisi>.focus` dan `zoom` di post.yaml lalu `render` ulang.
7. **Caption**: hasil template sudah siap pakai. Kalau user minta versi lebih kreatif, tulis ulang dengan aturan:
   hook ≤ 1 baris di awal, bahasa santai anak otomotif Indonesia, daftar spek, ajakan geser, pertanyaan untuk komentar,
   CTA (DM/save/follow), disclaimer "konsep visual hasil AI", lalu hashtag dari `out/hashtags.txt` (patuhi `max_hashtags`).
   `--variant N` memberi variasi hook/CTA lain.

## Aturan konten
- Selalu tandai sebagai konten AI (label di slide + disclaimer di caption). Aktifkan juga label "AI info" saat upload di Instagram.
- Jangan pakai logo/merek dagang aftermarket sebagai klaim produk asli; sebut tipe part (mis. "velg 6-spoke bronze").
- Foto mobil milik follower: pakai hanya kalau mereka kirim sendiri / izin, dan kredit di caption.
