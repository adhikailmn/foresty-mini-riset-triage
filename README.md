# Image Evidence Integrity Check

Mini PoC untuk Mini Riset Open Recruitment Study Group FORESTY Lab 2026/2027 (Level 1, Digital Forensics).

Penulis: Adhika Ilman Nurhury (S1 Teknologi Informasi, Telkom University, angkatan 2026)

Script ini mengecek apakah sebuah foto bukti masih asli, dengan membandingkan SHA-256 hash dan 6 tag metadata EXIF terhadap catatan awal (`baseline.json`).

## Isi
- `cek_bukti.py`: mode `catat` (lock read-only, Pre-Read SHA-256, extract EXIF, Post-Read SHA-256, simpan baseline.json) dan mode `cek` (bandingkan foto uji, hasil `INTACT` atau `TAMPERED`).
- `jalankan_uji.py`: bikin 1 foto dummy lalu menguji 4 skenario K1 sampai K4.
- `hasil/`: `hasil_uji.csv` dan `baseline.json` dari satu kali run.
- `figures/`: diagram alur dan grafik hasil.

## Cara menjalankan
Butuh Python 3, ExifTool, dan `sips` (bawaan macOS).

```bash
python3 jalankan_uji.py
python3 cek_bukti.py cek /tmp/uji_foto_forensik/K4_hapus_exif.jpg --baseline hasil/baseline.json
```

## Hasil (foto dummy 19.465 byte, 6 tag EXIF)
| Skenario | SHA-256 | Ukuran | EXIF tersisa | Status |
|---|---|---|---|---|
| K1 Read-Only Triage | MATCH | 19.465 B | 6/6 | INTACT |
| K2 Standard Copy (cp) | MATCH | 19.465 B | 6/6 | INTACT |
| K3 Chat Re-encode & Resize | MISMATCH | 9.431 B | 4/6 | TAMPERED |
| K4 EXIF Metadata Stripping | MISMATCH | 19.046 B | 0/6 | TAMPERED |

## Keamanan dan keterbatasan
- Semua uji jalan lokal di `/tmp/uji_foto_forensik` memakai foto dummy buatan script, tanpa data pribadi dan tanpa menyentuh server publik.
- `chmod 0444` hanya proteksi level software, bukan pengganti hardware write-blocker.
- Belum mengecek file timestamp OS, dan sampel baru 1 foto JPEG di macOS.
