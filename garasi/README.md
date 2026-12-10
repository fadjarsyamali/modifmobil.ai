# Garasi 3D — prototipe MVP

Web 3D untuk memodif mobil langsung di browser. Mobilnya dibangun dari bentuk dasar
(tanpa file model), jadi aplikasinya bisa jalan tanpa aset berlisensi.

Mobil yang tersedia:
- **Suzuki Ertiga** (default) dalam kondisi standar pabrik, dengan proporsi asli: panjang 4,40 m, tinggi 1,69 m,
  jarak sumbu roda 2,74 m, velg alloy 15", putih, atap sewarna bodi.
- **Sedan sport**, bentuk bebas (bukan model tertentu).

## Menjalankan
Tidak perlu build atau `npm install`; Three.js sudah ada di `vendor/`.
Cukup jalankan server statis apa saja (karena memakai ES module, file tidak bisa dibuka lewat `file://`):

```bash
cd garasi && python3 -m http.server 8000
```

Lalu buka http://localhost:8000.

## Fitur
| Tab | Isi |
|---|---|
| **Mobil** | Pilih model. Ganti mobil = mulai dari kondisi standar pabrik model itu |
| **Cat** | 12 warna preset + color picker, finish (glossy, metalik, pearl, satin, doff, chrome), atap sewarna/hitam/karbon, kegelapan kaca film |
| **Velg** | 7 model (dop kaleng, alloy standar, lima palang, split 6, mesh, deep dish, turbofan), ukuran 14–20", lebar 6–10.5J, warna velg, warna kaliper |
| **Suspensi** | Preset standar/ceper/stance/offroad, lalu atur manual ketinggian (±10 cm), camber dan lebar track |
| **Decal** | Racing stripe, nomor balap, logo modifmobil.ai, teks bebas, upload gambar sendiri. Klik di bodi untuk menempel, atur ukuran/putaran, cerminkan ke sisi lain, pindahkan, hapus |
| **Foto** | 5 sudut kamera (sama dengan sisi di carousel), putar otomatis, latar gelap/terang, foto PNG, ekspor zip before/after |

- Tombol **BEFORE** (atau tahan tombol `B`) menampilkan versi standar mobil yang dipilih untuk dibandingkan.
- Build tersimpan otomatis di browser. **Salin link** membuat URL berisi build tersebut
  (decal dari gambar upload tidak ikut di link karena ukurannya besar).

## Dari garasi ke carousel Instagram
**Ekspor before/after 5 sisi** mengunduh `garasi-build.zip` yang berisi 10 foto 1080×1350
(`before_depan.jpg` … `after_belakang_samping.jpg`). Nama filenya langsung dikenali importer toolkit:

```bash
unzip garasi-build.zip -d ~/Downloads/garasi-build
python -m modifmobil import ~/Downloads/garasi-build ertiga-garasi --make Suzuki --model Ertiga
python -m modifmobil build posts/ertiga-garasi
```

## Struktur
| File | Isi |
|---|---|
| `index.html`, `style.css` | UI (palet "Carbon & Nitro" dari `brand/brand.yaml`) |
| `main.js` | scene, kamera, state/konfigurasi, UI, ekspor |
| `models.js` | definisi tiap mobil: profil samping, lebar & lengkung, posisi roda, detail, kondisi standar |
| `car.js` | membangun mobil dari definisi model, velg prosedural, material cat, decal (`DecalGeometry`) |
| `zip.js` | penulis ZIP kecil untuk ekspor |
| `vendor/three.bundle.min.js` | Three.js r187 + OrbitControls, DecalGeometry, RoomEnvironment, BufferGeometryUtils (MIT) |
| `assets/` | font Bebas Neue (OFL) |

Konfigurasi build berupa JSON kecil (`paint`, `roof`, `tint`, `wheel`, `stance`, `decals`), sehingga mudah
disimpan ke server atau dipakai untuk merender ulang nanti.

## Menambah mobil
Tambahkan entri baru di `MODELS` (`models.js`): profil samping (`body.shape`), kabin kaca, atap,
posisi roda (`wheelX`, `halfTrack`, `arch`), detail lampu/gril, dan `stock` (warna, velg, tinggi standar).
Mobil baru otomatis muncul di tab **Mobil**.

### Ertiga dari foto
Bentuk Ertiga dijiplak dari foto resmi di `ref/` (samping & belakang) dengan
`tools/trace_ertiga.py` (butuh numpy, pillow, scipy):

```
python garasi/tools/trace_ertiga.py
```

Skrip ini memisahkan mobil dari latar, mengukur kontur atap, muka depan/belakang, garis jendela
dan lebar bodi per ketinggian, lalu menulis `ertiga_trace.js` yang dipakai `models.js`.
Skala: 1 px = 5,8 mm (panjang ≈ 4,27 m, tinggi ≈ 1,69 m, jarak sumbu roda ≈ 2,82 m).

## Langkah berikutnya
- Ganti mobil bentuk dasar dengan model GLB berlisensi (part sebagai node terpisah: bumper, spoiler, dll.)
- Tab **Part**: bumper, spoiler, side skirt, knalpot
- Galeri komunitas & simpan build di server
