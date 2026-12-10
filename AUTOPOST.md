# Auto-post Instagram @modifmobil.ai

Alur otomatis, 3x sehari (07:17, 12:17, 19:17 WIB) lewat GitHub Actions:

| # | Langkah | Dikerjakan oleh |
|---|---|---|
| 1 | Cari mobil yang lagi tren | Google Trends Indonesia (7 hari) membandingkan daftar mobil di `auto/auto.yaml`. Mobil yang sudah diposting < 21 hari dilewati. Kalau Trends gagal → rotasi |
| 2–3 | Cari foto stok per sisi (depan, depan serong kiri, samping, belakang, belakang serong kiri) | Serper.dev / Google Custom Search → semua kandidat dicek Gemini: mobilnya benar, masih standar, sisinya cocok, tanpa watermark |
| 4–6 | Edit jadi versi widebody | Gemini (image editing) + prompt kamu, per sisi — `auto/prompts/widebody.yaml` |
| 7 | Carousel + caption + hashtag | Renderer toolkit ini. Gemini mencari posisi mobil & part untuk crop dan slide detail. Maks 10 slide (batas API Instagram) |
| 8 | Posting | Upload slide ke Cloudinary → Instagram Graph API |

Setiap run menyimpan slide, caption dan prompt sebagai **artifact** di GitHub Actions (30 hari), dan riwayat di `state/history.json`.

---

## Tanpa billing Gemini (edit manual di aplikasi Gemini)
Butuh `SERPER_API_KEY`; `GEMINI_API_KEY` opsional (tier gratis cukup untuk cek foto & crop otomatis).
```bash
python -m modifmobil auto prepare                 # mobil tren -> foto stok + prompt per sisi
#   buka posts\auto\<folder>\untuk_gemini\CARA_EDIT.txt, edit tiap foto di gemini.google.com,
#   simpan hasilnya di posts\auto\<folder>\hasil\ sebagai depan.jpg, depan_samping.jpg, ...
python -m modifmobil auto finish posts\auto\<folder>   # -> carousel + caption di out\
```
Kuota Gemini gratis habis? `prepare --no-check` (pilih foto teratas tanpa dicek, cadangan di `kandidat\`)
dan `finish --no-detect` (tanpa crop otomatis & slide detail). Posting manual dari HP, atau `auto publish`.

---

## Yang perlu disiapkan (sekali saja)

### 1. Gemini API key
1. Buka **aistudio.google.com** → *Get API key* → buat key.
2. Model edit gambar biasanya butuh **billing aktif** di Google Cloud. Cek harga terbaru di ai.google.dev/pricing.
   Perkiraan kasar per post: 5 gambar edit + ±80 cek foto kecil.
3. Kalau ada model gambar yang lebih baru, ganti `gemini.edit_model` di `auto/auto.yaml`.

### 2. Pencarian gambar — Serper (disarankan)
1. Daftar di **serper.dev** → salin API key (ada kuota gratis untuk awal).
2. Alternatif: Google Custom Search JSON API (`search.provider: google_cse`, butuh `GOOGLE_CSE_KEY` + `GOOGLE_CSE_CX`).

### 3. Cloudinary (hosting gambar sementara)
Instagram hanya menerima gambar dari URL publik.
Daftar gratis di **cloudinary.com** → Dashboard → catat *Cloud name*, *API Key*, *API Secret*.

### 4. Instagram Graph API
1. Ubah akun Instagram ke **Professional (Business/Creator)** dan hubungkan ke **Facebook Page**.
2. Di **developers.facebook.com** buat App → tambahkan produk *Instagram* (Graph API).
3. Izin yang dibutuhkan: `instagram_basic`, `instagram_content_publish`, `pages_show_list`, `pages_read_engagement`.
4. Ambil **Instagram User ID** (bukan username) dan **access token**:
   - Token biasa kedaluwarsa ±60 hari → harus diperbarui.
   - Lebih awet: buat *System User* di Meta Business Suite dan generate token dari situ.
5. Kalau pakai *Instagram Login* (tanpa Facebook Page), ganti `instagram.api_base` ke `https://graph.instagram.com/v21.0`.

### 5. Masukkan ke GitHub
Repo → **Settings → Secrets and variables → Actions**:

**Secrets** (tab *Secrets*):

| Nama | Isi |
|---|---|
| `GEMINI_API_KEY` | dari langkah 1 |
| `SERPER_API_KEY` | dari langkah 2 |
| `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET` | dari langkah 3 |
| `IG_USER_ID`, `IG_ACCESS_TOKEN` | dari langkah 4 |

**Variable** (tab *Variables*): `AUTOPOST_ENABLED` = `true` → jadwal 3x sehari mulai jalan.
Hapus/ubah jadi `false` untuk menghentikan.

> Jadwal GitHub Actions hanya berjalan dari **branch default** repo.

---

## Uji coba dulu (disarankan 1 minggu)
1. GitHub → tab **Actions** → *autopost* → **Run workflow** → biarkan *dry_run* tercentang.
2. Setelah selesai, buka run-nya → download artifact `post-…` → cek `out/preview.jpg`, `caption.txt`, `prompts.txt`.
3. Kalau sudah yakin, set `AUTOPOST_ENABLED = true`.

## Jalankan dari laptop (opsional)
```bash
pip install -r requirements.txt -r requirements-auto.txt
```
Set environment variable (Windows PowerShell: `$env:GEMINI_API_KEY="..."`), lalu:
```bash
python -m modifmobil auto trends                      # lihat ranking mobil
python -m modifmobil auto generate --car "Toyota Avanza"   # bikin post tanpa posting
python -m modifmobil auto publish posts/auto/<folder>      # posting yang sudah dicek
python -m modifmobil auto run --dry-run               # satu slot lengkap tanpa posting
```
Tes tanpa API sama sekali: `python -m modifmobil auto run --offline --images <folder before_<sisi>.jpg>`.

## Mengubah isi
- **Daftar mobil & badge**: `auto/auto.yaml` → `trends.candidates`
- **Jam posting**: `.github/workflows/autopost.yml` → `cron` (UTC = WIB − 7)
- **Prompt / warna / gaya modif**: `auto/prompts/widebody.yaml` (prompt per bagian + daftar spek yang tampil di slide & caption)

## Catatan penting
- **Hak cipta foto**: foto stok dari hasil pencarian milik pemiliknya (produsen, media, dll.) dan ikut tampil sebagai slide BEFORE.
  Risiko klaim/takedown tetap ada; pertimbangkan memakai foto sendiri atau yang lisensinya jelas.
- **Hasil AI tidak selalu benar** (bentuk mobil berubah, logo aneh). Itulah gunanya masa uji *dry_run*.
- **Label AI**: slide & caption sudah menyebut konsep AI; Instagram juga bisa menandai otomatis.
- **Google Trends** tidak punya API resmi yang stabil; library `pytrends` kadang diblokir → otomatis pindah ke rotasi.
