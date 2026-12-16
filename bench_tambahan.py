#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
bench_tambahan.py - Melengkapi bench30.py tanpa mengukur ulang waktu.

Membaca additional/bench-runs.csv (hasil bench30.py: 30 pengulangan = 5 katalog x 6 kali), membangkitkan ulang
katalog dengan seed yang sama, lalu menulis ke additional/:
  bench-lengkap.csv         data mentah berkolom lengkap: catalog_id, seed, jenis, ekor, anggaran, fpb, algoritma,
                            ulangan, runtime_ms, status (ok/timeout), objective_kg, peak_kib (tracemalloc, terpisah dari waktu)
  statistik-semua-metode.csv  jumlah ukuran sukses/tersensor, mean, median, SD, min, maks semua metode, plus variasi
                            antar katalog dan dalam katalog
  struktur-katalog.csv      FPB harga, jumlah ekor, anggaran, jumlah state DP, simpul backtracking, jumlah kombinasi
  timeout-cek.csv           setiap katalog pada ukuran yang melampaui 2 detik dijalankan sekali untuk menghitung
                            berapa katalog yang tersensor
  lingkungan.txt            versi Python, NumPy, SciPy, perangkat, dan overhead timer

Pakai : python bench_tambahan.py          (beberapa menit)
"""
import csv
import math
import os
import platform
import random
import statistics as st
import sys
import time
import tracemalloc
from functools import reduce

import benchmark as b
import kurban_dp as dp_mod

DIR = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(DIR, "additional")
UK = (4, 6, 8, 10, 12, 14, 16, 20, 24, 32, 48)
DATA = {"biasa": (b.acak_katalog, 11, 0), "sulit": (b.acak_katalog_sulit, 13, 250_000)}
BATAS_SIMPUL = 5_000_000


def katalog_semua():
    """{(data, n, k): (katalog, anggaran, seed)} - urutan pembangkitan sama dengan bench30.py."""
    peta = {}
    for label, (gen, seed, extra) in DATA.items():
        rng = random.Random(seed)
        for n in UK:
            for k in range(5):
                kat = gen(rng, n)
                peta[(label, n, k)] = (kat, b.uang_untuk(kat, .4) + extra, seed)
    return peta


def fpb(kat):
    return reduce(math.gcd, (k[2] for k in kat))


def jumlah_state(kat, uang):
    dp_mod.KATALOG[:] = kat
    return len(dp_mod.hitung_dp(uang, uang))


def simpul_backtracking(kat, uang):
    """Salinan b.backtracking dengan penghitung simpul (dibatasi BATAS_SIMPUL). Mengembalikan (simpul, tercapai_batas, bobot)."""
    urut = sorted(kat, key=lambda k: k[3] / k[2], reverse=True)
    best, cnt = [0], [0]

    class Batas(Exception):
        pass

    def batas_atas(i, sisa, bobot):
        for _, _, h, bb, s in urut[i:]:
            if h * s <= sisa:
                sisa -= h * s
                bobot += bb * s
            else:
                return bobot + bb * sisa / h
        return bobot

    def cari(i, sisa, bobot):
        cnt[0] += 1
        if cnt[0] > BATAS_SIMPUL:
            raise Batas
        best[0] = max(best[0], bobot)
        if i == len(urut) or batas_atas(i, sisa, bobot) <= best[0]:
            return
        _, _, h, bb, s = urut[i]
        for n in range(min(s, sisa // h), -1, -1):
            cari(i + 1, sisa - n * h, bobot + n * bb)

    try:
        cari(0, uang, 0)
        return cnt[0], False, best[0]
    except Batas:
        return cnt[0] - 1, True, None


def main():
    os.makedirs(OUT, exist_ok=True)
    algo = dict(b.ALGO)
    peta = katalog_semua()
    kat_ang = b.acak_katalog(random.Random(5), 16)
    ang_uang = {int(p * 100): b.uang_untuk(kat_ang, p) for p in (.1, .25, .5, .75, 1.0)}
    mentah = list(csv.DictReader(open(os.path.join(OUT, "bench-runs.csv"))))

    # ---------------------------------------------------------------- 1. peak memory (terpisah dari pengukuran waktu)
    print("memori puncak (tracemalloc) ...", flush=True)
    memori = {}
    kunci = sorted({(r["data"], int(r["jenis"]), r["algoritma"], int(r["katalog"])) for r in mentah
                    if r["timeout"] == "0" and r["data"] in DATA})
    for data, n, nama, k in kunci:
        kat, uang, _ = peta[(data, n, k)]
        tracemalloc.start()
        algo[nama](kat, uang, float("inf"))
        memori[(data, n, nama, k)] = tracemalloc.get_traced_memory()[1] / 1024
        tracemalloc.stop()
    for p, uang in ang_uang.items():
        for nama, f in b.ALGO:
            if nama == "Brute Force":
                continue
            tracemalloc.start()
            f(kat_ang, uang, float("inf"))
            memori[(f"anggaran{p}", 16, nama, 0)] = tracemalloc.get_traced_memory()[1] / 1024
            tracemalloc.stop()

    # ---------------------------------------------------------------- 2. data mentah lengkap
    print("bench-lengkap.csv ...", flush=True)
    baris, salah = [], 0
    for r in mentah:
        data, n = r["data"], int(r["jenis"])
        if data in DATA:
            k = int(r["katalog"])
            kat, uang, seed = peta[(data, n, k)]
            cid, state = f"{data}-{n}-{k}", ""
            peak = memori.get((data, n, r["algoritma"], k), "")
        else:                                   # anggaran10..100: 'jenis' pada CSV asli berisi jumlah state DP
            kat, p = kat_ang, int(data[8:])
            uang, seed, state, n = ang_uang[p], 5, n, 16
            cid = f"{data}-16-0"
            peak = memori.get((data, 16, r["algoritma"], 0), "")
        if r["timeout"] == "0" and r["algoritma"] == "Greedy" and data in DATA and r["ulangan"] == "0":
            w = algo["Greedy"](kat, uang, float("inf"))      # cek bahwa katalog yang dibangkitkan ulang identik
            salah += int(w != int(r["bobot"]))
        baris.append([cid, data, seed, n, sum(x[4] for x in kat), uang, fpb(kat), state, r["algoritma"], r["ulangan"],
                      r["ms"] if r["timeout"] == "0" else "", "timeout" if r["timeout"] == "1" else "ok",
                      r["bobot"], f"{peak:.1f}" if peak != "" and r["timeout"] == "0" else ""])
    print(f"  pemeriksaan katalog bangkit-ulang: {salah} ketidakcocokan bobot Greedy")
    with open(os.path.join(OUT, "bench-lengkap.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["catalog_id", "data", "seed", "jenis", "ekor", "anggaran", "fpb_harga", "state_dp", "algoritma",
                    "repetition", "runtime_ms", "status", "objective_kg", "peak_kib"])
        w.writerows(baris)

    # ---------------------------------------------------------------- 3. statistik semua metode
    print("statistik-semua-metode.csv ...", flush=True)
    grup = {}
    for r in mentah:
        if r["data"] in DATA:
            grup.setdefault((r["data"], int(r["jenis"]), r["algoritma"]), []).append(r)
    with open(os.path.join(OUT, "statistik-semua-metode.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["data", "jenis", "algoritma", "n_sukses", "n_tersensor", "mean_ms", "median_ms", "sd_ms", "min_ms",
                    "maks_ms", "sd_antar_katalog_median", "rata2_sd_dalam_katalog", "peak_kib_median"])
        for (data, n, nama), rs in sorted(grup.items()):
            ok = [float(r["ms"]) for r in rs if r["timeout"] == "0"]
            to = sum(1 for r in rs if r["timeout"] == "1")
            if not ok:
                w.writerow([data, n, nama, 0, to, "", "", "", "", "", "", "", ""])
                continue
            per = {}
            for r in rs:
                if r["timeout"] == "0":
                    per.setdefault(r["katalog"], []).append(float(r["ms"]))
            antar = st.stdev([st.median(v) for v in per.values()]) if len(per) > 1 else ""
            dalam = st.mean([st.stdev(v) for v in per.values() if len(v) > 1])
            mem = [memori[(data, n, nama, int(k))] for k in per if (data, n, nama, int(k)) in memori]
            w.writerow([data, n, nama, len(ok), to, f"{st.mean(ok):.5f}", f"{st.median(ok):.5f}", f"{st.stdev(ok):.5f}",
                        f"{min(ok):.5f}", f"{max(ok):.5f}", f"{antar:.5f}" if antar != "" else "", f"{dalam:.5f}",
                        f"{st.median(mem):.1f}" if mem else ""])

    # ---------------------------------------------------------------- 4. struktur katalog (FPB, state, simpul)
    print("struktur-katalog.csv ...", flush=True)
    with open(os.path.join(OUT, "struktur-katalog.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["catalog_id", "jenis", "ekor", "anggaran", "fpb_harga", "kombinasi_total", "state_dp", "state_maks_u_per_fpb",
                    "state_per_batas", "simpul_backtracking", "simpul_mencapai_batas"])
        for (data, n, k), (kat, uang, seed) in sorted(peta.items()):
            if data == "sulit" and n > 16:
                continue
            S = jumlah_state(kat, uang)
            g = fpb(kat)
            kombinasi = math.prod(x[4] + 1 for x in kat)
            if n <= 16:
                sim, batas, _ = simpul_backtracking(kat, uang)
            else:
                sim, batas = "", ""
            w.writerow([f"{data}-{n}-{k}", n, sum(x[4] for x in kat), uang, g, kombinasi, S, uang // g + 1,
                        f"{S / (uang // g + 1):.4f}", sim, int(batas) if batas != "" else ""])

    # ---------------------------------------------------------------- 5. berapa katalog yang tersensor pada ukuran yang timeout
    print("timeout-cek.csv ...", flush=True)
    with open(os.path.join(OUT, "timeout-cek.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["data", "jenis", "algoritma", "katalog", "status", "waktu_ms", "keterangan"])
        for r in mentah:
            if r["timeout"] == "1" and r["data"] in DATA:
                data, n, nama = r["data"], int(r["jenis"]), r["algoritma"]
                for k in range(5):
                    kat, uang, _ = peta[(data, n, k)]
                    t0 = time.perf_counter()
                    try:
                        algo[nama](kat, uang, t0 + 2)
                        dt = (time.perf_counter() - t0) * 1000
                        w.writerow([data, n, nama, k, "timeout" if dt > 2000 else "ok", f"{dt:.1f}", "satu kali jalan, tanpa warm-up"])
                    except b.TerlaluLambat:
                        w.writerow([data, n, nama, k, "timeout", ">2000", "satu kali jalan, tanpa warm-up"])

    # ---------------------------------------------------------------- 6. lingkungan dan overhead timer
    print("lingkungan.txt ...", flush=True)
    import numpy, scipy
    cpu = next((l.split(":")[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name")), platform.processor())
    ram = next((int(l.split()[1]) / 1024 / 1024 for l in open("/proc/meminfo") if l.startswith("MemTotal")), 0)
    osn = next((l.split("=")[1].strip().strip('"') for l in open("/etc/os-release") if l.startswith("PRETTY_NAME")), platform.platform())
    sel = []
    for _ in range(200_000):
        a = time.perf_counter()
        sel.append(time.perf_counter() - a)
    with open(os.path.join(OUT, "lingkungan.txt"), "w") as f:
        f.write(f"Python  : {sys.version.split()[0]} ({platform.python_implementation()})\nNumPy   : {numpy.__version__}\n"
                f"SciPy   : {scipy.__version__}\nOS      : {osn}\nCPU     : {cpu} ({os.cpu_count()} inti)\nRAM     : {ram:.1f} GB\n"
                f"Overhead sepasang pemanggilan time.perf_counter(): median {st.median(sel) * 1e9:.0f} ns, "
                f"persentil 95 {sorted(sel)[int(.95 * len(sel))] * 1e9:.0f} ns\n"
                "Timer  : time.perf_counter; satu kali pemanasan (warm-up) sebelum 6 kali pengukuran per katalog.\n"
                "Memori : tracemalloc, dijalankan pada proses terpisah dari pengukuran waktu; hanya memori yang dialokasikan "
                "oleh Python (ILP/HiGHS memakai memori asli yang tidak tercatat).\n")
    print(open(os.path.join(OUT, "lingkungan.txt")).read())


if __name__ == "__main__":
    main()
