# modifmobil.ai — toolkit carousel Instagram

Toolkit untuk akun Instagram **@modifmobil.ai**. Kamu siapkan gambar **before** & **after**,
toolkit ini menyusun **carousel 4:5 (1080×1350)**, **caption**, **hashtag** dan **alt text**.

![preview](posts/contoh-civic-fd/out/preview.jpg)
*(contoh pakai gambar placeholder)*

## Struktur carousel
| Slide | Isi |
|---|---|
| 1 | **Teaser**: collage BEFORE (atas) vs AFTER (bawah), judul besar, "GESER →" |
| 2–6 | **Zoom fokus per sisi**: depan, depan samping, samping, belakang, belakang samping — foto AFTER full + thumbnail BEFORE + poin modif bernomor |
| 7 | **Spek lengkap + CTA** (DM foto mobilmu, save, follow) |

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
python -m modifmobil import ~/Downloads/civic civic-fd-stance --make Honda --model "Civic FD" --year 2008 --color "Taffeta White" --style stance

# 2. edit posts/civic-fd-stance/post.yaml: judul + daftar modif & di sisi mana terlihat

# 3. render slide + caption + hashtag
python -m modifmobil build posts/civic-fd-stance        # -> out/slide_01..07.jpg, caption.txt, hashtags.txt
```
Cek `out/preview.jpg`. Kalau mobil kepotong, atur `focus`/`zoom` per sisi di `post.yaml` lalu
`python -m modifmobil render posts/<slug>`. Caption lain: `python -m modifmobil caption posts/<slug> --variant 2`.

## Branding
Semua di `brand/brand.yaml`: nama, handle, palet **Carbon & Nitro** (`#0E0E10` / `#FF4D00` / `#E8FF3A`),
font (Bebas Neue, Oswald, Inter — lisensi OFL, ada di `brand/fonts`), nama sisi, gaya modif, bank hashtag.

```bash
python -m modifmobil brandkit    # -> brand/kit/: foto profil, cover highlight, brand sheet
```

## Pakai dengan Claude Code
Repo ini punya project skill `.claude/skills/modifmobil-post`. Kirim gambar-gambarmu ke Claude Code dan bilang
*"buatkan post carousel dari gambar ini"* — Claude akan memilah before/after per sisi, mengisi spek modif dari
gambar, me-render slide, dan menulis caption.

## Demo
```bash
python -m modifmobil demo   # posts/contoh-civic-fd dengan gambar placeholder
```
