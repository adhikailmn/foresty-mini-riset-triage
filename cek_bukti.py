#!/usr/bin/env python3
"""
cek_bukti.py — Mini PoC Verifikasi Integritas Foto Bukti Digital (Read-Only)
Mini Riset Level 1 (Digital Forensics) — FORESTY Lab 2026/2027
Penulis: Adhika Ilman Nurhury (103032600223)

Cara pakai:
  1) Catat kondisi awal foto (mode read-only):
     python3 cek_bukti.py catat foto_asli.jpg --out baseline.json
  2) Cek apakah foto masih utuh atau sudah berubah:
     python3 cek_bukti.py cek foto_uji.jpg --baseline baseline.json
"""

import argparse, datetime, hashlib, json, os, subprocess, time
from pathlib import Path

# 6 field metadata EXIF penting yang kita pantau
EXIF_FIELDS = ["Make", "Model", "Artist", "DateTimeOriginal", "GPSLatitude", "Comment"]


def hitung_sha256(path: Path) -> str:
    """Hitung sidik jari SHA-256 file tanpa mengubah isinya."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def baca_exif(path: Path) -> dict:
    """Baca 6 metadata EXIF dari foto memakai exiftool (mode baca saja)."""
    hasil = subprocess.run(["exiftool", "-j", "-n", str(path)], capture_output=True, text=True, check=True)
    semua_tag = json.loads(hasil.stdout)[0]
    return {k: semua_tag[k] for k in EXIF_FIELDS if k in semua_tag and semua_tag[k] not in ("", None)}


def catat_baseline(foto: Path, out_json: Path, kunci_readonly: bool = True) -> dict:
    mulai = time.perf_counter()
    if kunci_readonly:
        os.chmod(foto, 0o444)  # Kunci izin file jadi read-only

    hash_sebelum = hitung_sha256(foto)
    exif_awal = baca_exif(foto)
    hash_sesudah = hitung_sha256(foto)
    durasi_ms = round((time.perf_counter() - mulai) * 1000, 2)

    data = {
        "waktu_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "nama_file": foto.name,
        "ukuran_byte": foto.stat().st_size,
        "sha256_sebelum": hash_sebelum,
        "sha256_sesudah": hash_sesudah,
        "aman_saat_baca": hash_sebelum == hash_sesudah,
        "exif": exif_awal,
        "jumlah_exif": len(exif_awal),
        "durasi_ms": durasi_ms,
    }
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


def cek_foto(foto: Path, baseline_json: Path) -> dict:
    awal = json.loads(baseline_json.read_text(encoding="utf-8"))
    hash_kini = hitung_sha256(foto)
    exif_kini = baca_exif(foto)
    ukuran_kini = foto.stat().st_size

    hash_sama = hash_kini == awal["sha256_sebelum"]
    exif_hilang = [k for k, v in awal["exif"].items() if exif_kini.get(k) != v]
    exif_tersisa = awal["jumlah_exif"] - len(exif_hilang)
    persen_exif = round((exif_tersisa / awal["jumlah_exif"]) * 100, 1) if awal["jumlah_exif"] else 100.0
    status = "INTACT" if (hash_sama and len(exif_hilang) == 0) else "TAMPERED"

    return {
        "file_diuji": foto.name,
        "status": status,
        "hash_sama": hash_sama,
        "ukuran_awal": awal["ukuran_byte"],
        "ukuran_kini": ukuran_kini,
        "exif_tersisa": f"{exif_tersisa}/{awal['jumlah_exif']}",
        "persen_exif": persen_exif,
        "exif_hilang": exif_hilang,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Mini PoC Verifikasi Hash SHA-256 & Metadata EXIF Foto")
    sub = p.add_subparsers(dest="mode", required=True)

    p1 = sub.add_parser("catat", help="Catat SHA-256 & EXIF awal ke file JSON (read-only)")
    p1.add_argument("foto", type=Path)
    p1.add_argument("--out", type=Path, required=True)
    p1.add_argument("--no-lock", action="store_true")

    p2 = sub.add_parser("cek", help="Bandingkan foto uji terhadap file baseline JSON")
    p2.add_argument("foto", type=Path)
    p2.add_argument("--baseline", type=Path, required=True)

    args = p.parse_args()
    if args.mode == "catat":
        d = catat_baseline(args.foto, args.out, kunci_readonly=not args.no_lock)
        print(f"[CATAT SELESAI] {d['nama_file']} ({d['ukuran_byte']} byte) dalam {d['durasi_ms']} ms")
        print(f"  SHA-256 : {d['sha256_sebelum']}")
        print(f"  EXIF    : {d['jumlah_exif']}/6 field | Aman saat baca: {d['aman_saat_baca']}")
    else:
        r = cek_foto(args.foto, args.baseline)
        print(f"[HASIL CEK] {r['file_diuji']} -> STATUS: {r['status']}")
        print(f"  SHA-256 : {'MATCH' if r['hash_sama'] else 'MISMATCH'}")
        print(f"  Ukuran  : {r['ukuran_awal']} -> {r['ukuran_kini']} byte")
        print(f"  EXIF    : {r['exif_tersisa']} ({r['persen_exif']}%) | Hilang: {r['exif_hilang'] or 'Tidak ada'}")
