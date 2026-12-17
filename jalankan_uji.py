#!/usr/bin/env python3
"""
jalankan_uji.py — Uji Coba 4 Kondisi Foto Dummy (K1 sampai K4)
100% lokal di /tmp/uji_foto_forensik memakai foto dummy sintetis.
"""

import csv, json, os, shutil, struct, subprocess, zlib
from pathlib import Path
from cek_bukti import catat_baseline, cek_foto

TEST_DIR = Path("/tmp/uji_foto_forensik")
OUT_DIR = Path(__file__).parent / "hasil"


def buat_foto_dummy(path_jpg: Path) -> None:
    """Buat foto JPEG dummy sintetis (640x400) + 6 metadata EXIF dummy."""
    w, h = 640, 400
    rows = []
    for y in range(h):
        row = bytearray([0])
        for x in range(w):
            row.extend([(x + 40) % 256, (y + 80) % 256, 150])
        rows.append(bytes(row))

    def chunk(ct, data):
        return struct.pack(">I", len(data)) + ct + data + struct.pack(">I", zlib.crc32(ct + data) & 0xFFFFFFFF)

    tmp_png = path_jpg.with_suffix(".png")
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    tmp_png.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(b"".join(rows))) + chunk(b"IEND", b""))

    subprocess.run(["sips", "-s", "format", "jpeg", str(tmp_png), "--out", str(path_jpg)], capture_output=True, check=True)
    tmp_png.unlink()

    subprocess.run([
        "exiftool", "-overwrite_original",
        "-Make=DummyCamera",
        "-Model=LabCam-01",
        "-Artist=AdhikaDummy",
        "-DateTimeOriginal=2026:12:01 09:30:00",
        "-GPSLatitude=6.9733", "-GPSLatitudeRef=S",
        "-GPSLongitude=107.6303", "-GPSLongitudeRef=E",
        "-Comment=BUKTI-DUMMY-001 | Uji Lab FORESTY",
        str(path_jpg),
    ], capture_output=True, check=True)


def bersihkan_folder(p: Path):
    if p.exists():
        for f in p.rglob("*"):
            if f.is_file():
                os.chmod(f, 0o644)
        shutil.rmtree(p)


def main():
    bersihkan_folder(TEST_DIR)
    TEST_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # Buat foto sumber dummy
    foto_sumber = TEST_DIR / "foto_sumber.jpg"
    buat_foto_dummy(foto_sumber)

    # Siapkan 4 kondisi uji (K1 - K4)
    k1 = TEST_DIR / "K1_readonly.jpg"
    k2 = TEST_DIR / "K2_copy_biasa.jpg"
    k3 = TEST_DIR / "K3_kompres_chat.jpg"
    k4 = TEST_DIR / "K4_hapus_exif.jpg"

    shutil.copy2(foto_sumber, k1)
    subprocess.run(["cp", str(foto_sumber), str(k2)], check=True)
    shutil.copy2(foto_sumber, k3)
    shutil.copy2(foto_sumber, k4)

    # K1: Catat baseline memakai alur read-only (kunci 0444 + pre/post SHA-256 + baca EXIF)
    baseline_path = OUT_DIR / "baseline.json"
    base_info = catat_baseline(k1, baseline_path, kunci_readonly=True)

    # K3: Simulasi kirim foto lewat aplikasi chat (kompres quality 75 + resize lebar 320px + buang GPS & Comment)
    subprocess.run(["sips", "-Z", "320", "-s", "format", "jpeg", "-s", "formatOptions", "75", str(k3), "--out", str(k3)], capture_output=True, check=True)
    subprocess.run(["exiftool", "-overwrite_original", "-GPS:all=", "-Comment=", str(k3)], capture_output=True, check=True)

    # K4: Hapus seluruh metadata EXIF (tampilan foto tetap sama, tapi metadata = 0)
    subprocess.run(["exiftool", "-overwrite_original", "-all=", str(k4)], capture_output=True, check=True)

    # Jalankan verifikasi untuk K1 sampai K4
    daftar = [
        ("K1 - Read-Only Triage", k1),
        ("K2 - Standard Copy (cp)", k2),
        ("K3 - Chat Re-encode & Resize", k3),
        ("K4 - EXIF Metadata Stripping", k4),
    ]

    hasil_semua = []
    print("\n=== HASIL UJI 4 KONDISI FOTO DUMMY ===\n")
    for label, path_uji in daftar:
        r = cek_foto(path_uji, baseline_path)
        row = {"kondisi": label, **r, "exif_hilang": ", ".join(r["exif_hilang"]) if r["exif_hilang"] else "Tidak ada"}
        hasil_semua.append(row)
        print(
            f"{label:<32} | Status: {r['status']:<7} | SHA-256: {'MATCH' if r['hash_sama'] else 'MISMATCH':<7} "
            f"| Ukuran: {r['ukuran_awal']}->{r['ukuran_kini']} B | EXIF: {r['exif_tersisa']} ({r['persen_exif']}%) | Hilang: {row['exif_hilang']}"
        )

    csv_path = OUT_DIR / "hasil_uji.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as cf:
        w = csv.DictWriter(cf, fieldnames=list(hasil_semua[0].keys()))
        w.writeheader()
        w.writerows(hasil_semua)

    print(f"\nWaktu proses catat baseline (K1): {base_info['durasi_ms']} ms")
    print(f"Baseline SHA-256: {base_info['sha256_sebelum']}")
    print(f"Hasil CSV tersimpan di: {csv_path}")


if __name__ == "__main__":
    main()
