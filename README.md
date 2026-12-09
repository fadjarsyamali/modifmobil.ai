# modifmobil.ai — toolkit konten Instagram

Toolkit untuk akun Instagram **@modifmobil.ai** (konsep modifikasi mobil hasil AI).
Satu perintah menghasilkan: **carousel 4:5 (1080×1350)**, **caption**, **hashtag**, **alt text**,
dan **prompt AI** untuk membuat gambar before/after yang konsisten di 5 sisi mobil.

![preview](posts/contoh-civic-fd/out/preview.jpg)
*(contoh pakai gambar placeholder — ganti dengan gambar AI kamu)*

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

## Alur kerja satu post
```bash
# 1. buat folder post
python -m modifmobil new civic-fd-stance --make Honda --model "Civic FD" --year 2008 --color "Taffeta White" --style stance

# 2. edit posts/civic-fd-stance/post.yaml (daftar modif, sisi, judul)

# 3. bikin prompt AI per sisi
python -m modifmobil prompts posts/civic-fd-stance      # -> out/prompts.md

# 4. generate gambar di tool AI, simpan ke posts/civic-fd-stance/images/
#    before_depan.jpg, after_depan.jpg, before_depan_samping.jpg, ... (5 sisi)

# 5. render semua
python -m modifmobil build posts/civic-fd-stance        # -> out/slide_01..07.jpg, caption.txt, hashtags.txt
```
Cek `out/preview.jpg`. Kalau mobil kepotong, atur `focus`/`zoom` per sisi di `post.yaml` lalu `render` lagi.
Caption lain: `python -m modifmobil caption posts/<slug> --variant 2`.

**Tips konsistensi gambar AI:** buat BEFORE dulu (atau pakai foto asli), lalu buat AFTER dengan
model *image editing* (upload foto BEFORE + prompt "AFTER (image edit)"). Hasilnya jauh lebih
konsisten — mobil, sudut, background sama — dibanding generate AFTER dari nol.

## Branding
Semua di `brand/brand.yaml`: nama, handle, palet **Carbon & Nitro** (`#0E0E10` / `#FF4D00` / `#E8FF3A`),
font (Bebas Neue, Oswald, Inter — lisensi OFL, ada di `brand/fonts`), nama sisi, gaya modif, bank hashtag.

```bash
python -m modifmobil brandkit    # -> brand/kit/: foto profil, cover highlight, brand sheet
```

## Pakai dengan Claude Code
Repo ini punya project skill `.claude/skills/modifmobil-post` — buka repo di Claude Code lalu cukup bilang
*"buat post modif Avanza gaya offroad"*; Claude akan scaffold, isi spek, bikin prompt, render, dan menulis caption.

## Demo
```bash
python -m modifmobil demo   # posts/contoh-civic-fd dengan gambar placeholder
```
