#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""grafik.py - Membuat Gambar median waktu (data biasa dan katalog sulit) langsung dari additional/bench-ringkas.csv.
Semua titik pada CSV digambar, termasuk ukuran yang tidak ditampilkan pada tabel artikel. Titik berongga dan segitiga = sebagian katalog melampaui 2.000 ms (median hanya dari pengukuran yang selesai).
Pakai: python grafik.py   (memerlukan matplotlib)"""
import csv, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

DIR = os.path.dirname(os.path.abspath(__file__))
UK = (4, 6, 8, 10, 12, 14, 16, 20, 24, 32, 48)
NAMA = ("Brute Force", "Backtracking", "Divide & Conquer", "ILP (scipy)", "Dynamic Prog.", "Greedy")
M = {(r["data"], int(r["jenis_atau_state"]), r["algoritma"]): r for r in csv.DictReader(open(os.path.join(DIR, "additional", "bench-ringkas.csv")))}
fig, ax = plt.subplots(1, 2, figsize=(7.2, 3.1), sharey=True)
for a, data, judul in zip(ax, ("biasa", "sulit"), ("(a) Data acak biasa", "(b) Katalog sulit")):
    for (nama, mk), col in zip(zip(NAMA, "o^sDx*"), ["#1f77b4", "#2ca02c", "#d62728", "#8c564b", "#e377c2", "#7f7f7f"]):
        pts = [(n, float(M[data, n, nama]["median"]), int(M[data, n, nama]["timeout"])) for n in UK
               if (data, n, nama) in M and int(M[data, n, nama]["n"]) > 0]
        if pts:
            l, = a.plot([p[0] for p in pts], [p[1] for p in pts], marker=mk, ms=3, label=nama, color=col)
            for n, y, cens in pts:
                if cens:                      # sebagian katalog melampaui 2.000 ms: titik berongga + segitiga di 2.000
                    a.plot(n, y, mk, ms=6, mfc="white", mec=col)
                    a.plot(n, 2000, "v", c=col, ms=6)
        for n in UK:                          # tidak ada satu pun pengukuran sukses
            if (data, n, nama) in M and int(M[data, n, nama]["n"]) == 0 and a.lines:
                a.plot(n, 2000, "v", c=col, ms=6)
    a.set_yscale("log"); a.set_title(judul, fontsize=9); a.set_xlabel("Jumlah jenis hewan", fontsize=8); a.tick_params(labelsize=7)
ax[0].set_ylabel("Median waktu (ms, skala log)", fontsize=8)
fig.legend(*ax[0].get_legend_handles_labels(), loc="upper center", ncol=6, fontsize=7, frameon=False)
fig.tight_layout(rect=(0, 0, 1, .9))
fig.savefig(os.path.join(DIR, "additional", "grafik-waktu.png"), dpi=300)
print("tersimpan: additional/grafik-waktu.png")
