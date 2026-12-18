"""Fungsi perhitungan dan visualisasi untuk NanoSize.

Semua logika ada di sini, sedangkan app.py hanya mengurus tampilan.
Semua ukuran di file ini dalam satuan nanometer (nm).
"""
import re

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

# Faktor konversi satuan input ke nm
FAKTOR_KE_NM = {"nm": 1.0, "µm": 1000.0}

# Ambang klasifikasi (boleh kamu ubah sesuai referensi dosen/jurnal)
AMBANG_NANO_PENUH = 90.0   # % partikel di bawah batas nano -> "skala nano"
AMBANG_NANO_SEBAGIAN = 50.0  # % partikel di bawah batas nano -> "sebagian besar nano"


def parse_teks(teks):
    """Ubah teks tempelan menjadi list angka.

    Pemisah: spasi, baris baru, atau titik koma. Koma dianggap desimal
    (contoh: 85,3 dibaca 85.3).
    Return: (daftar_angka, daftar_token_gagal)
    """
    token = re.split(r"[\s;]+", teks.strip())
    angka, gagal = [], []
    for t in token:
        if not t:
            continue
        try:
            angka.append(float(t.replace(",", ".")))
        except ValueError:
            gagal.append(t)
    return angka, gagal


def validasi_data(data, min_n=3):
    """Cek data layak dihitung. Return: (ok, pesan)."""
    x = np.asarray(data, dtype=float)
    if x.size < min_n:
        return False, f"Data terlalu sedikit (n = {x.size}). Minimal {min_n} data."
    if not np.all(np.isfinite(x)):
        return False, "Ada nilai kosong atau tak hingga (NaN/inf) dalam data."
    if np.any(x <= 0):
        return False, "Ukuran partikel harus lebih besar dari 0."
    return True, ""


def hitung_statistik(data_nm, batas_nm=100.0):
    """Hitung statistik deskriptif distribusi ukuran partikel (nm)."""
    x = np.asarray(data_nm, dtype=float)
    n = x.size
    rata2 = float(x.mean())
    sd = float(x.std(ddof=1))  # SD sampel (n-1)
    pdi = (sd / rata2) ** 2    # PDI = (SD / rata-rata)^2
    d10, d50, d90 = (float(v) for v in np.percentile(x, [10, 50, 90]))
    span = (d90 - d10) / d50
    persen_nano = float(np.mean(x < batas_nm) * 100)
    return {
        "n": int(n),
        "rata2": rata2,
        "sd": sd,
        "pdi": float(pdi),
        "median": float(np.median(x)),
        "d10": d10,
        "d50": d50,
        "d90": d90,
        "span": float(span),
        "min": float(x.min()),
        "max": float(x.max()),
        "persen_nano": persen_nano,
    }


def klasifikasi_pdi(pdi):
    """Kategori keseragaman ukuran berdasarkan PDI (acuan umum)."""
    if pdi < 0.1:
        return "Sangat seragam (monodispers)"
    if pdi < 0.3:
        return "Seragam (baik)"
    if pdi < 0.5:
        return "Cukup beragam"
    return "Sangat lebar (polidispers)"


def klasifikasi_nano(persen_nano):
    """Kategori skala nano berdasarkan persentase partikel di bawah batas."""
    if persen_nano >= AMBANG_NANO_PENUH:
        return "Skala nano"
    if persen_nano >= AMBANG_NANO_SEBAGIAN:
        return "Sebagian besar skala nano"
    return "Belum skala nano"


def buat_kesimpulan(nama, stat, batas_nm):
    """Kalimat kesimpulan otomatis. Return: (teks, tingkat) dengan
    tingkat in {"sukses", "peringatan", "galat"} untuk pewarnaan di UI."""
    kat_nano = klasifikasi_nano(stat["persen_nano"])
    kat_pdi = klasifikasi_pdi(stat["pdi"])
    teks = (
        f"Sampel **{nama}**: {kat_nano.lower()} "
        f"({stat['persen_nano']:.1f}% partikel < {batas_nm:g} nm, "
        f"rata-rata {stat['rata2']:.1f} nm). "
        f"Distribusi: {kat_pdi.lower()} (PDI {stat['pdi']:.3f})."
    )
    if kat_nano == "Skala nano" and stat["pdi"] < 0.3:
        tingkat = "sukses"
    elif kat_nano == "Belum skala nano":
        tingkat = "galat"
    else:
        tingkat = "peringatan"
    return teks, tingkat


def buat_histogram(data_nm, bins, batas_nm, skala_log=False, nama="Sampel"):
    """Buat histogram distribusi + garis rata-rata, D50, dan batas nano."""
    x = np.asarray(data_nm, dtype=float)
    fig, ax = plt.subplots(figsize=(8, 4.5))

    if skala_log:
        tepi = np.logspace(np.log10(x.min()), np.log10(x.max()), bins + 1)
        ax.set_xscale("log")
    else:
        tepi = bins

    ax.hist(x, bins=tepi, color="#1D9E75", edgecolor="white", alpha=0.9)
    ax.axvline(x.mean(), color="#185FA5", linestyle="--", linewidth=1.5,
               label=f"Rata-rata ({x.mean():.1f} nm)")
    ax.axvline(np.median(x), color="#854F0B", linestyle=":", linewidth=1.5,
               label=f"D50 ({np.median(x):.1f} nm)")
    ax.axvline(batas_nm, color="#A32D2D", linestyle="-", linewidth=1.5,
               label=f"Batas nano ({batas_nm:g} nm)")

    ax.set_xlabel("Ukuran partikel (nm)")
    ax.set_ylabel("Jumlah partikel")
    ax.set_title(f"Distribusi ukuran partikel - {nama}")
    ax.legend()
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    return fig
