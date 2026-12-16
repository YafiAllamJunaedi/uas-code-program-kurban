#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""bench_saran.py - Biaya rekomendasi tambahan (saran anggaran) yang dikecualikan dari bench30.py.
Untuk katalog acak biasa (seed 11, anggaran 40% stok) pada beberapa ukuran: waktu pemilihan paket saja
dibandingkan dengan pemilihan paket + pencarian tiga saran (logika sama dengan kurban_dp.main dan kurban_greedy.main,
tanpa cetak). Keluaran: additional/bench-saran.csv (median ms dari 5 katalog x 6 pengulangan) dan layar."""
import csv, os, random, statistics as st, time
from functools import reduce
from math import gcd
import benchmark as b
import kurban_dp as D
import kurban_greedy as G
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "additional", "bench-saran.csv")

def dp_pilih(kat, u):
    D.KATALOG[:] = kat
    t = D.hitung_dp(u, u)
    return max((w, -c) for c, (w, d) in t.items() if c <= u)

def dp_saran(kat, u):
    D.KATALOG[:] = kat
    t = D.hitung_dp(u + D.TOLERANSI, u)
    w0, nc = max((w, -c) for c, (w, d) in t.items() if c <= u)
    terbaik, opsi = w0, []
    for c in sorted(c for c in t if c > u):
        if t[c][0] > terbaik:
            terbaik = t[c][0]; opsi.append(c)
            if len(opsi) == 3: break          # (program asli memindai semua, lalu memotong 3; ini batas bawah biaya)
    return opsi

def gr_pilih(kat, u):
    G.KATALOG[:] = kat
    return sum(h[3] for h in G.greedy(u))

def gr_saran(kat, u):
    G.KATALOG[:] = kat
    w0 = sum(h[3] for h in G.greedy(u))
    langkah = max(reduce(gcd, (h[2] for h in kat)), 5_000)
    terbaik, opsi = w0, []
    for a in range((u // langkah + 1) * langkah, u + G.TOLERANSI + 1, langkah):
        w = sum(h[3] for h in G.greedy(a))
        if w > terbaik:
            terbaik = w; opsi.append(a)
    return opsi

def ukur(f, kat, u):
    f(kat, u)
    xs = []
    for _ in range(6):
        t = time.perf_counter(); f(kat, u); xs.append((time.perf_counter() - t) * 1000)
    return xs

rng = random.Random(11); rows = []
print(f"{'jenis':>5} {'DP pilih':>10} {'DP+saran':>10} {'Greedy pilih':>13} {'Greedy+saran':>13}   (median ms)")
for n in (8, 16, 24, 48):
    kats = [b.acak_katalog(rng, n) for _ in range(5)]
    res = {k: [] for k in ("dp_pilih", "dp_saran", "gr_pilih", "gr_saran")}
    for kat in kats:
        u = b.uang_untuk(kat, .4)
        for nama, f in (("dp_pilih", dp_pilih), ("dp_saran", dp_saran), ("gr_pilih", gr_pilih), ("gr_saran", gr_saran)):
            res[nama] += ukur(f, kat, u)
    med = {k: st.median(v) for k, v in res.items()}
    rows.append([n] + [f"{med[k]:.4f}" for k in res])
    print(f"{n:>5} {med['dp_pilih']:>10.3f} {med['dp_saran']:>10.3f} {med['gr_pilih']:>13.4f} {med['gr_saran']:>13.3f}")
w = csv.writer(open(OUT, "w", newline=""))
w.writerow(["jenis", "dp_pilih_ms", "dp_pilih_dan_saran_ms", "greedy_pilih_ms", "greedy_pilih_dan_saran_ms"]); w.writerows(rows)
