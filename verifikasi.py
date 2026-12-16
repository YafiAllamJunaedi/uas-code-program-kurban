#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
verifikasi.py - Bukti kebenaran paket (bukan hanya bobot) pada 300 skenario acak, kasus selisih Greedy
terbesar, validasi ILP, dan saran tambahan anggaran pada katalog contoh.

Pakai : python verifikasi.py            (sekitar 1 menit; ILP dilewati bila scipy tidak terpasang)
Keluaran: layar + additional/verifikasi-paket.csv + additional/saran-anggaran.csv
Skenario memakai generator dan seed yang sama dengan benchmark.py bagian [A] (seed 2026, 300 skenario).
"""
import csv
import itertools
import os
import random
import statistics as st
import sys

import benchmark as b
import kurban_dp as dp_mod
import kurban_greedy as gr_mod
import uji

DIR = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(DIR, "additional")
os.makedirs(OUT, exist_ok=True)


def brute_paket(kat, uang):
    """Semua paket (vektor jumlah per kode). Hasil: bobot maksimum, biaya minimum di antara paket
    berbobot maksimum, dan banyaknya paket berbobot maksimum."""
    best, cost, banyak = -1, None, 0
    for jml in itertools.product(*[range(k[4] + 1) for k in kat]):
        c = sum(j * k[2] for j, k in zip(jml, kat))
        if c > uang:
            continue
        w = sum(j * k[3] for j, k in zip(jml, kat))
        if w > best:
            best, cost, banyak = w, c, 1
        elif w == best:
            banyak += 1
            cost = min(cost, c)
    return best, cost, banyak


def cek_paket(paket, kat, uang):
    """paket = daftar (kode, jenis, harga, bobot) satu entri per ekor. Hasil: (biaya, bobot, layak)."""
    stok = {k[0]: k[4] for k in kat}
    harga = {k[0]: k[2] for k in kat}
    bobot = {k[0]: k[3] for k in kat}
    hitung = {}
    for e in paket:
        hitung[e[0]] = hitung.get(e[0], 0) + 1
    biaya = sum(harga[kd] * n for kd, n in hitung.items())
    w = sum(bobot[kd] * n for kd, n in hitung.items())
    layak = biaya <= uang and all(n <= stok[kd] for kd, n in hitung.items())
    # biaya dan bobot yang tercatat pada paket sendiri harus sama dengan katalog
    layak = layak and sum(e[2] for e in paket) == biaya and sum(e[3] for e in paket) == w
    return biaya, w, layak


def pilih_dp(kat, uang):
    """Sama dengan pemilihan akhir pada kurban_dp.main(): bobot terbesar, seri -> biaya terkecil."""
    dp_mod.KATALOG[:] = kat
    tabel = dp_mod.hitung_dp(uang, uang)
    w, _, c = max((w, -c, c) for c, (w, d) in tabel.items() if c <= uang)
    return c, w, tabel[c][1]


def ilp_detail(kat, uang, rel_gap=None):
    """Formulasi ILP yang sama dengan benchmark.ilp, tetapi mengembalikan status solver dan solusinya."""
    import numpy as np
    from scipy.optimize import milp, LinearConstraint, Bounds
    opsi = {} if rel_gap is None else {"mip_rel_gap": rel_gap}
    saved = os.dup(1)
    nul = os.open(os.devnull, os.O_WRONLY)
    sys.stdout.flush()
    os.dup2(nul, 1)
    try:
        r = milp(-np.array([k[3] for k in kat], float),
                 constraints=LinearConstraint(np.array([[k[2] for k in kat]], float), -np.inf, uang),
                 integrality=np.ones(len(kat)),
                 bounds=Bounds(np.zeros(len(kat)), np.array([k[4] for k in kat], float)), options=opsi)
    finally:
        os.dup2(saved, 1)
        os.close(saved)
        os.close(nul)
    return r


def main():
    ada_ilp = b.ADA_ILP
    rng = random.Random(2026)
    baris, gaps = [], []
    maks = None
    n_bobot_bt = n_bobot_dc = n_bobot_ilp = 0
    ilp_status = {}
    ilp_dev, ilp_layak, ilp_sama, ilp0_sama = 0.0, 0, 0, 0
    jumlah_opt_ganda = 0
    for sk in range(300):
        kat = b.acak_katalog(rng, rng.randint(3, 6))
        uang = b.uang_untuk(kat, rng.uniform(0.1, 0.9))
        bw, bc, banyak = brute_paket(kat, uang)
        jumlah_opt_ganda += banyak > 1
        c, w, paket = pilih_dp(kat, uang)
        biaya, w2, layak = cek_paket(paket, kat, uang)
        dp_ok = (layak and biaya == c and w2 == w and w == bw)
        tie_ok = (c == bc)           # biaya DP = biaya terkecil di antara paket berbobot maksimum
        gr_mod.KATALOG[:] = kat
        gp = gr_mod.greedy(uang)
        gb, gw, glayak = cek_paket(gp, kat, uang)
        gap = 0 if bw == 0 else (bw - gw) / bw * 100
        gaps.append(gap)
        bt = b.backtracking(kat, uang, float("inf")) == bw
        dc = b.divide_conquer(kat, uang, float("inf")) == bw
        n_bobot_bt += bt
        n_bobot_dc += dc
        il = ""
        if ada_ilp:
            r = ilp_detail(kat, uang)
            ilp_status[r.status] = ilp_status.get(r.status, 0) + 1
            x = r.x
            dev = max(abs(v - round(v)) for v in x)
            ilp_dev = max(ilp_dev, dev)
            xr = [int(round(v)) for v in x]
            lay = sum(a * k[2] for a, k in zip(xr, kat)) <= uang and all(0 <= a <= k[4] for a, k in zip(xr, kat))
            wr = sum(a * k[3] for a, k in zip(xr, kat))
            ilp_layak += lay
            ilp_sama += (lay and wr == bw)
            r0 = ilp_detail(kat, uang, rel_gap=0.0)
            ilp0_sama += int(round(-r0.fun)) == bw
            il = int(lay and wr == bw)
        n_bobot_bt += 0
        baris.append([sk, len(kat), sum(k[4] for k in kat), uang, bw, bc, banyak, w, c, int(dp_ok), int(tie_ok),
                      gw, gb, int(glayak), f"{gap:.4f}", int(bt), int(dc), il])
        if maks is None or gap > maks[0]:
            maks = (gap, sk, kat, uang, bw, bc, paket, gp, gw, gb)
    with open(os.path.join(OUT, "verifikasi-paket.csv"), "w", newline="") as f:
        wtr = csv.writer(f)
        wtr.writerow(["skenario", "jenis", "ekor", "anggaran", "bf_bobot", "bf_biaya_min", "bf_paket_optimal",
                      "dp_bobot", "dp_biaya", "dp_paket_valid_dan_optimal", "dp_biaya_min_seri",
                      "greedy_bobot", "greedy_biaya", "greedy_layak", "gap_persen", "backtracking_sama",
                      "dc_sama", "ilp_sama_setelah_pembulatan"])
        wtr.writerows(baris)

    n = len(baris)
    sub = [g for g in gaps if g > 0]
    q = st.quantiles(gaps, n=100, method="inclusive")
    print("=" * 74)
    print(" VERIFIKASI PAKET - 300 skenario (seed 2026, generator benchmark.py bagian [A])")
    print("=" * 74)
    print(f" DP: paket layak (biaya <= anggaran, stok terpenuhi, biaya dan bobot dihitung ulang) dan bobot = Brute Force : {sum(r[9] for r in baris)} dari {n}")
    print(f" DP: biaya = biaya terkecil di antara paket berbobot maksimum (tie-breaking)                        : {sum(r[10] for r in baris)} dari {n}")
    print(f" Skenario dengan lebih dari satu paket berbobot maksimum                                            : {jumlah_opt_ganda} dari {n}")
    print(f" Greedy: paket layak                                                                                  : {sum(r[13] for r in baris)} dari {n}")
    print(f" Backtracking = Brute Force (bobot)                                                                  : {n_bobot_bt} dari {n}")
    print(f" Divide and Conquer = Brute Force (bobot)                                                            : {n_bobot_dc} dari {n}")
    if ada_ilp:
        print(f" ILP: status solver {ilp_status} (0 = optimal), simpangan maksimum dari bilangan bulat {ilp_dev:.2e}")
        print(f" ILP: layak setelah pembulatan {ilp_layak} dari {n}; bobot = Brute Force {ilp_sama} dari {n}; dengan mip_rel_gap=0: {ilp0_sama} dari {n}")
    print(f" Greedy optimal: {n - len(sub)} dari {n} ({(n - len(sub)) / n * 100:.2f}%), kurang optimal: {len(sub)} ({len(sub) / n * 100:.2f}%)")
    print(f" Selisih Greedy: rata-rata {st.mean(gaps):.2f}%, rata-rata pada yang kurang optimal {st.mean(sub):.2f}%, median {st.median(gaps):.2f}%, "
          f"SD {st.stdev(gaps):.2f}%, P75 {q[74]:.2f}%, P90 {q[89]:.2f}%, P95 {q[94]:.2f}%, maks {max(gaps):.2f}%")

    gap, sk, kat, uang, bw, bc, paket, gp, gw, gb = maks
    print("\n KASUS SELISIH TERBESAR")
    print(f" skenario ke-{sk}, anggaran {gr_mod.rp(uang)}, selisih {gap:.2f}%")
    for k in kat:
        print(f"   {k[0]:<4}{k[1]:<8}harga {gr_mod.rp(k[2]):>14}  bobot {k[3]:>4} kg  stok {k[4]}  ({k[3] / (k[2] / 1e6):.2f} kg/juta)")
    ring = lambda p: ", ".join(f"{kd} x{sum(1 for e in p if e[0] == kd)}" for kd in dict.fromkeys(e[0] for e in p)) or "-"
    print(f"   Optimum (DP)  : {ring(paket)}  biaya {gr_mod.rp(sum(e[2] for e in paket))}  bobot {sum(e[3] for e in paket)} kg")
    print(f"   Greedy        : {ring(gp)}  biaya {gr_mod.rp(gb)}  bobot {gw} kg")

    # ------------------------------------------------------------------ saran tambahan anggaran, katalog contoh
    print("\n" + "=" * 74)
    print(" SARAN TAMBAHAN ANGGARAN (keluaran program asli dibandingkan dengan enumerasi 1.500 kombinasi)")
    print("=" * 74)
    kat0 = [("S1", "sapi", 21_000_000, 300, 2), ("S2", "sapi", 24_000_000, 360, 3), ("K1", "kambing", 3_000_000, 28, 4),
            ("K2", "kambing", 3_500_000, 35, 4), ("K3", "kambing", 4_000_000, 38, 4)]
    kat_ini = kat0
    hasil_saran, semua_cocok = [], True
    for jt in (28, 50, 100, 125):
        uang = jt * 1_000_000
        acuan = saran_acuan_dp(kat_ini, uang)
        for nama, prog in (("DP", "kurban_dp.py"), ("Greedy", "kurban_greedy.py")):
            out = uji.jalankan(DIR, prog, f"{jt}jt\n")[0]
            h = uji.baca(out)
            got = [(t, c, p, w) for t, c, p, w in h["nanggung"]]
            ref = acuan if nama == "DP" else saran_acuan_greedy(kat_ini, uang)
            ok = [(t, c, w) for t, c, p, w in got] == [(t, c, w) for t, c, w in ref[:3]]
            # paket yang dicetak harus benar-benar bernilai harga dan bobot yang dicetak
            for t, c, p, w in got:
                bc_, bw_ = hitung_ringkas(p, kat_ini)
                ok = ok and bc_ == c and bw_ == w
            semua_cocok = semua_cocok and ok
            print(f" Rp{jt} juta - {nama}: {'COCOK' if ok else 'BEDA'}")
            for t, c, p, w in got:
                bc_, bw_ = hitung_ringkas(p, kat_ini)
                print(f"     tambah {gr_mod.rp(t):>14} -> total {gr_mod.rp(c):>16}  {p:<28} biaya aktual {gr_mod.rp(bc_)}, {bw_} kg")
                hasil_saran.append([jt, nama, t, c, p, bc_, bw_, int(ok)])
    with open(os.path.join(OUT, "saran-anggaran.csv"), "w", newline="") as f:
        wtr = csv.writer(f)
        wtr.writerow(["anggaran_juta", "algoritma", "tambahan", "total", "paket", "biaya_aktual", "bobot", "cocok_enumerasi"])
        wtr.writerows(hasil_saran)
    print(f"\n Semua saran cocok dengan enumerasi: {'YA' if semua_cocok else 'TIDAK'}")


def hitung_ringkas(teks, kat):
    harga = {k[0]: k[2] for k in kat}
    bobot = {k[0]: k[3] for k in kat}
    c = w = 0
    for tok in teks.split(" + "):
        kd, *x = tok.split(" x")
        n = int(x[0]) if x else 1
        c += harga[kd] * n
        w += bobot[kd] * n
    return c, w


def saran_acuan_dp(kat, uang, toleransi=5_000_000):
    """Titik peningkatan berurutan hasil optimum, dihitung dengan enumerasi (tanpa memakai DP)."""
    terbaik_pada = {}
    for jml in itertools.product(*[range(k[4] + 1) for k in kat]):
        c = sum(j * k[2] for j, k in zip(jml, kat))
        if c <= uang + toleransi:
            w = sum(j * k[3] for j, k in zip(jml, kat))
            if w > terbaik_pada.get(c, -1):
                terbaik_pada[c] = w
    dasar = max(w for c, w in terbaik_pada.items() if c <= uang)
    hasil, terbaik = [], dasar
    for c in sorted(c for c in terbaik_pada if c > uang):
        if terbaik_pada[c] > terbaik:
            terbaik = terbaik_pada[c]
            hasil.append((c - uang, c, terbaik))
    return hasil


def greedy_acuan(kat, uang):
    sisa, w = uang, 0
    for _, _, h, bb, s in sorted(kat, key=lambda k: k[3] / k[2], reverse=True):
        n = min(s, sisa // h)
        sisa -= n * h
        w += n * bb
    return w


def saran_acuan_greedy(kat, uang, toleransi=5_000_000):
    from functools import reduce
    from math import gcd
    langkah = max(reduce(gcd, (k[2] for k in kat)), 5_000)
    terbaik, hasil = greedy_acuan(kat, uang), []
    for a in range((uang // langkah + 1) * langkah, uang + toleransi + 1, langkah):
        w = greedy_acuan(kat, a)
        if w > terbaik:
            terbaik = w
            hasil.append((a - uang, a, w))
    return hasil


if __name__ == "__main__":
    main()
