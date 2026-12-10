# modifmobil.ai — toolkit carousel Instagram

Toolkit untuk akun Instagram **@modifmobil.ai**. Kamu siapkan gambar **before** & **after**,
toolkit ini menyusun **carousel 4:5 (1080×1350)**, **caption**, **hashtag** dan **alt text**.

![preview](posts/contoh-civic-fd/out/preview.jpg)
*(contoh pakai gambar placeholder)*

## Struktur carousel
| Slide | Isi |
|---|---|
| 1 | **Teaser**: collage BEFORE (atas) vs AFTER (bawah), judul besar, "GESER →" |
| 2.. | **Per sisi yang ada fotonya**: depan, depan samping, samping, belakang, belakang samping — foto AFTER full + thumbnail BEFORE + poin modif bernomor |
| (detail) | **Slide detail** setelah tiap sisi: crop zoom dari foto yang sama (mis. lampu, bumper, spoiler, knalpot) — BEFORE atas, AFTER bawah |
| terakhir | **Spek lengkap + CTA** (DM foto mobilmu, save, follow) |

Cuma punya foto depan & belakang? Cukup — dengan slide detail jadinya tetap ±8 slide.

## Instalasi
```bash
pip install -r requirements.txt
```

## Gambar yang dibutuhkan (maks 10)
Satu pasang before/after untuk tiap sisi: **depan, depan samping, samping, belakang, belakang samping**.
Sisi yang tidak ada fotonya otomatis dilewati. Format: JPG, PNG atau WEBP.

Beri nama file yang mengandung **before/after** (atau sebelum/sesudah, stock/modif) dan **sisinya**
(depan/front, depan samping/front 3-4, samping/side, belakang/rear, belakang samping/rear 3-4), misalnya:
`before depan.jpg`, `after-front.jpg`, `sesudah belakang samping.png`.

## Alur kerja satu post
```bash
# 1. masukkan folder gambar kamu (dinamai & disalin otomatis ke posts/<slug>/images)
python -m modifmobil import ~/Downloads/civic civic-fd-stance --make Honda --model "Civic FD" --year 2008 --color "Taffeta White"

# 2. edit posts/civic-fd-stance/post.yaml: judul + daftar modif & di sisi mana terlihat

# 3. render slide + caption + hashtag
python -m modifmobil build posts/civic-fd-stance        # -> out/slide_01..07.jpg, caption.txt, hashtags.txt
```
Cek `out/preview.jpg`. Kalau mobil kepotong, atur `focus`/`zoom` per sisi di `post.yaml` lalu
`python -m modifmobil render posts/<slug>`. Caption lain: `python -m modifmobil caption posts/<slug> --variant 2`.

## Crop & percantik foto
Diatur di `post.yaml`:

| Opsi | Fungsi |
|---|---|
| `enhance: punchy` | Auto-percantik: kontras, warna, ketajaman, vignette. Pilihan `off`, `natural`, `punchy`, `cinematic` |
| `angles.<sisi>.focus` + `zoom` | Zoom ke titik tertentu (`focus: [x, y]` 0..1, `zoom` ≥ 1) |
| `angles.<sisi>.box` | Crop area persis: `[x0, y0, x1, y1]` (0..1) |
| `angles.<sisi>.fit: contain` | Seluruh foto tampil dengan latar blur — mobil tidak terpotong |
| `details:` | Slide detail: `from` (sisi), `label`, `box`, `mods` (nama part), opsional `before_box`, `note` |

Untuk mencari angka `box`, jalankan `python -m modifmobil grid posts/<slug>` lalu buka `out/grid/*.jpg`:
foto diberi garis koordinat 0.1–0.9 (x di atas, y di kiri). Contoh: lampu kiri di x 0.1–0.4, y 0.4–0.6 → `box: [0.1, 0.4, 0.4, 0.6]`.
Foto kecil (mis. dari WhatsApp) otomatis dipertajam setelah diperbesar, tapi kirim versi resolusi tertinggi kalau bisa
(WhatsApp: kirim sebagai *Dokumen* agar tidak dikompres).

## Branding
Semua di `brand/brand.yaml`: nama, handle, palet **Carbon & Nitro** (`#0E0E10` / `#FF4D00` / `#E8FF3A`),
font (Bebas Neue, Oswald, Inter — lisensi OFL, ada di `brand/fonts`), nama sisi, gaya modif, bank hashtag.

```bash
python -m modifmobil brandkit    # -> brand/kit/: foto profil, cover highlight, brand sheet
```

## Auto-post (tren → gambar AI → Instagram, 3x sehari)
Lihat **[AUTOPOST.md](AUTOPOST.md)**: cari mobil yang lagi tren, ambil foto stok per sisi, edit dengan Gemini
pakai prompt di `auto/prompts/widebody.yaml`, render carousel + caption, lalu posting lewat Instagram Graph API
terjadwal di GitHub Actions.

## Pakai dengan Claude Code
Repo ini punya project skill `.claude/skills/modifmobil-post`. Kirim gambar-gambarmu ke Claude Code dan bilang
*"buatkan post carousel dari gambar ini"* — Claude akan memilah before/after per sisi, mengisi spek modif dari
gambar, me-render slide, dan menulis caption.

## Demo
```bash
python -m modifmobil demo   # posts/contoh-civic-fd dengan gambar placeholder
```

## Garasi 3D (prototipe)
Web 3D untuk memodif mobil di browser (cat, velg, suspensi, decal), lalu ekspor foto before/after 5 sisi
yang langsung bisa di-`import` ke toolkit ini. Lihat [garasi/README.md](garasi/README.md).
```bash
cd garasi && python3 -m http.server 8000   # buka http://localhost:8000
```
