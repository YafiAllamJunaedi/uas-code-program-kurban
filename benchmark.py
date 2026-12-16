#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
benchmark.py - Satu program untuk membandingkan SEMUA pendekatan pada kasus kurban (stok terbatas):
  Brute Force, Backtracking (branch and bound), Divide and Conquer (membagi katalog jadi dua),
  Integer Linear Programming (scipy, opsional), Dynamic Programming, dan Greedy.
DP dan Greedy dipanggil langsung dari kurban_dp.py dan kurban_greedy.py (kode yang sama dengan program demo).

Pakai : python benchmark.py            (lengkap, sekitar 1-3 menit)
        python benchmark.py --cepat    (versi singkat untuk demo, sekitar 20-40 detik)
Data acak memakai seed tetap, jadi jumlah benar/salah dapat diulang. Waktu bergantung pada komputer.
Graph tidak dibandingkan karena masalah ini tidak memiliki simpul dan sisi yang bermakna.
"""
import itertools
import os
import random
import statistics
import sys
import time
from bisect import bisect_right

import kurban_dp as dp_mod
import kurban_greedy as gr_mod

try:
    import numpy as np
    from scipy.optimize import milp, LinearConstraint, Bounds
    ADA_ILP = True
except Exception:          # scipy tidak terpasang: ILP dilewati
    ADA_ILP = False

BATAS_DETIK = 2.0          # satu pemanggilan yang lebih lama dari ini dianggap "terlalu lambat"


class TerlaluLambat(Exception):
    pass


def cek(deadline, hitung):
    if hitung % 2048 == 0 and time.perf_counter() > deadline:
        raise TerlaluLambat


# ------------------------------------------------------------------ data acak
def acak_katalog(rng, jenis):
    kat = []
    for i in range(jenis):
        if rng.random() < 0.3:
            h = rng.randrange(170, 301) * 100_000
            kat.append((f"S{i}", "sapi", h, int(h / 1e6 * rng.uniform(11.5, 15.5)), rng.randint(1, 3)))
        else:
            h = rng.randrange(25, 56) * 100_000
            kat.append((f"K{i}", "kambing", h, int(h / 1e6 * rng.uniform(7, 11)), rng.randint(1, 4)))
    return kat


def acak_katalog_sulit(rng, jenis):
    """Katalog uji tekanan: bobot persis sebanding dengan harga (6 kg per Rp500 ribu, kg per juta sama untuk semua)."""
    kat = []
    for i in range(jenis):
        h = rng.randrange(7, 70) * 500_000
        kat.append((f"X{i}", "kambing" if h < 10_000_000 else "sapi", h, h // 500_000 * 6, rng.randint(1, 3)))
    return kat


def total_harga(kat):
    return sum(h * s for _, _, h, _, s in kat)


def uang_untuk(kat, persen):
    return max(500_000, round(total_harga(kat) * persen / 500_000) * 500_000)


# ------------------------------------------------------------------ algoritma pembanding
def brute_force(kat, uang, deadline):
    best, n = 0, 0
    for jml in itertools.product(*[range(s + 1) for *_, s in kat]):
        n += 1
        cek(deadline, n)
        harga = sum(j * k[2] for j, k in zip(jml, kat))
        if harga <= uang:
            bobot = sum(j * k[3] for j, k in zip(jml, kat))
            if bobot > best:
                best = bobot
    return best


def backtracking(kat, uang, deadline):
    urut = sorted(kat, key=lambda k: k[3] / k[2], reverse=True)
    best = [0]
    cnt = [0]

    def batas_atas(i, sisa, bobot):          # relaksasi pecahan: batas atas bobot yang masih mungkin
        for _, _, h, b, s in urut[i:]:
            if h * s <= sisa:
                sisa -= h * s
                bobot += b * s
            else:
                return bobot + b * sisa / h
        return bobot

    def cari(i, sisa, bobot):
        cnt[0] += 1
        cek(deadline, cnt[0])
        if bobot > best[0]:
            best[0] = bobot
        if i == len(urut) or batas_atas(i, sisa, bobot) <= best[0]:
            return
        _, _, h, b, s = urut[i]
        for n in range(min(s, sisa // h), -1, -1):
            cari(i + 1, sisa - n * h, bobot + n * b)

    cari(0, uang, 0)
    return best[0]


def divide_conquer(kat, uang, deadline):
    def semua(bagian):                      # semua kombinasi (harga, bobot) dari satu bagian katalog
        hasil, n = [(0, 0)], 0
        for _, _, h, b, s in bagian:
            baru = []
            for c, w in hasil:
                for j in range(s + 1):
                    n += 1
                    cek(deadline, n)
                    if c + j * h <= uang:
                        baru.append((c + j * h, w + j * b))
            hasil = baru
        return hasil

    tengah = len(kat) // 2
    kiri, kanan = semua(kat[:tengah]), sorted(semua(kat[tengah:]))
    harga_kanan = [c for c, _ in kanan]
    maks_awal, m = [], 0
    for _, w in kanan:                      # bobot terbesar untuk semua harga <= sebuah batas
        m = max(m, w)
        maks_awal.append(m)
    best = 0
    for c, w in kiri:
        i = bisect_right(harga_kanan, uang - c) - 1
        if i >= 0:
            best = max(best, w + maks_awal[i])
    return best


def ilp(kat, uang, deadline):
    c = -np.array([k[3] for k in kat], dtype=float)
    A = np.array([[k[2] for k in kat]], dtype=float)
    sunyi = os.open(os.devnull, os.O_WRONLY)      # solver kadang mencetak pesan internal; disembunyikan
    simpan = os.dup(1)
    sys.stdout.flush()
    os.dup2(sunyi, 1)
    try:
        hasil = milp(c, constraints=LinearConstraint(A, -np.inf, uang), integrality=np.ones(len(kat)),
                     bounds=Bounds(np.zeros(len(kat)), np.array([k[4] for k in kat], dtype=float)))
    finally:
        os.dup2(simpan, 1)
        os.close(simpan)
        os.close(sunyi)
    return int(round(-hasil.fun))


def dp(kat, uang, deadline):
    dp_mod.KATALOG[:] = kat
    tabel = dp_mod.hitung_dp(uang, uang)
    return max(w for c, (w, d) in tabel.items() if c <= uang)


def greedy(kat, uang, deadline):
    gr_mod.KATALOG[:] = kat
    return sum(h[3] for h in gr_mod.greedy(uang))


ALGO = [("Brute Force", brute_force), ("Backtracking", backtracking), ("Divide & Conquer", divide_conquer)]
if ADA_ILP:
    ALGO.append(("ILP (scipy)", ilp))
ALGO += [("Dynamic Prog.", dp), ("Greedy", greedy)]


def waktu(fungsi, kat, uang, ulang=3):
    """Waktu terbaik (ms) dari beberapa kali jalan; None bila lebih lama dari BATAS_DETIK."""
    terbaik = None
    for _ in range(ulang):
        t0 = time.perf_counter()
        try:
            fungsi(kat, uang, t0 + BATAS_DETIK)
        except TerlaluLambat:
            return None
        dt = (time.perf_counter() - t0) * 1000
        if dt > BATAS_DETIK * 1000:
            return None
        terbaik = dt if terbaik is None or dt < terbaik else terbaik
        if dt > 300:
            break
    return terbaik


def fmt(x):
    if x is None:
        return f">{int(BATAS_DETIK * 1000)}"
    return f"{x:.3f}" if x < 1 else f"{x:.1f}"


# ------------------------------------------------------------------ percobaan
def main():
    cepat = "--cepat" in sys.argv
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    print("=" * 84)
    print(" BENCHMARK KURBAN (stok terbatas) - seed tetap" + ("  [mode cepat]" if cepat else ""))
    print("=" * 84)
    if not ADA_ILP:
        print(" Catatan: scipy tidak terpasang, ILP dilewati (pip install scipy untuk menyertakannya).")

    # [A] kebenaran dan mutu terhadap Brute Force
    N = 100 if cepat else 300
    rng = random.Random(2026)
    benar = {nama: 0 for nama, _ in ALGO}
    rasio = []
    for _ in range(N):
        kat = acak_katalog(rng, rng.randint(3, 6))
        uang = uang_untuk(kat, rng.uniform(0.1, 0.9))
        acuan = brute_force(kat, uang, float("inf"))
        for nama, f in ALGO:
            nilai = f(kat, uang, float("inf"))
            benar[nama] += (nilai == acuan)
            if nama == "Greedy" and nilai < acuan:
                rasio.append(nilai / acuan)
    print(f"\n[A] Kebenaran pada {N} skenario acak (3 sampai 6 jenis hewan, stok 1 sampai 4, uang 10% sampai 90% dari total stok)")
    print(f"    {'Algoritma':<18}{'Bobot sama dengan Brute Force':>32}")
    for nama, _ in ALGO:
        print(f"    {nama:<18}{benar[nama]:>20} dari {N}")
    if rasio:
        print(f"    Greedy kurang optimal: {len(rasio)} dari {N} ({100 * len(rasio) / N:.1f}%); "
              f"bobot rata-rata {statistics.mean(rasio):.3f} dari optimal, terendah {min(rasio):.3f}")

    # [B] waktu terhadap jumlah jenis hewan (data acak biasa) dan [D] katalog sulit
    ukuran = (4, 8, 12, 16, 24) if cepat else (4, 6, 8, 10, 12, 14, 16, 20, 24, 32, 48)
    ulang = 3 if cepat else 5

    def tabel_ukuran(kode, judul, generator, seed, tambah=0):
        print(f"\n[{kode}] {judul} (milidetik, median dari {ulang} katalog acak, uang = 40% total stok)")
        print(f"    {'Jenis':>5} " + "".join(f"{nama:>18}" for nama, _ in ALGO))
        rng = random.Random(seed)
        menyerah = set()
        for n in ukuran:
            kats = [generator(rng, n) for _ in range(ulang)]
            baris = f"    {n:>5} "
            for nama, f in ALGO:
                if nama in menyerah:
                    baris += f"{'-':>18}"
                    continue
                hasil = [waktu(f, k, uang_untuk(k, 0.4) + tambah) for k in kats]
                if any(h is None for h in hasil):
                    menyerah.add(nama)
                    baris += f"{'>' + str(int(BATAS_DETIK * 1000)):>18}"
                else:
                    baris += f"{fmt(statistics.median(hasil)):>18}"
            print(baris)
        print("    (tanda '-' = tidak dijalankan karena ukuran sebelumnya sudah terlalu lambat)")

    tabel_ukuran("B", "Waktu terhadap jumlah jenis hewan, data acak biasa", acak_katalog, 11)

    # [C] waktu terhadap besar uang
    n = 12 if cepat else 16
    print(f"\n[C] Waktu terhadap besar uang pada {n} jenis hewan (milidetik; uang sebagai persen total stok)")
    print(f"    {'Uang':>6}{'Catatan DP':>12} " + "".join(f"{nama:>18}" for nama, _ in ALGO))
    kat = acak_katalog(random.Random(5), n)
    for persen in (0.1, 0.25, 0.5, 0.75, 1.0):
        uang = uang_untuk(kat, persen)
        dp_mod.KATALOG[:] = kat
        catatan = len(dp_mod.hitung_dp(uang, uang))
        baris = f"    {int(persen * 100):>5}%{catatan:>12} "
        for nama, f in ALGO:
            baris += f"{fmt(waktu(f, kat, uang)):>18}"
        print(baris)
    tabel_ukuran("D", "Uji tekanan: katalog sulit, bobot persis sebanding harga", acak_katalog_sulit, 13, tambah=250_000)
    print("\nCatatan: 'Catatan DP' = jumlah total harga berbeda yang disimpan DP (S pada analisis kompleksitas).")
    print("         Kolom ILP memakai library scipy (kotak hitam), sedangkan lainnya ditulis sendiri.")


if __name__ == "__main__":
    main()
