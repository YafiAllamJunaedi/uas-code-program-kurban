#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
uji_tambahan.py - Uji regresi tambahan untuk saran tambahan anggaran dan karakterisasi katalog tidak valid.
Tidak mengubah uji.py (39 test case). Program dijalankan lewat terminal seperti pada uji.py.

Bagian 1 (PASS/FAIL): saran DP dan Greedy dibandingkan dengan acuan yang dihitung terpisah (enumerasi).
  R01 anggaran tidak sejajar grid | R02 batas U+T termasuk | R03 di luar U+T tidak muncul
  R04 tidak ada peningkatan       | R05 FPB harga di bawah Rp5.000 (Greedy memakai langkah Rp5.000)
Bagian 2 (informasi): perilaku program pada katalog tidak valid. Program mengasumsikan katalog terpercaya.
Pakai : python uji_tambahan.py
"""
import os
import sys

import uji
from verifikasi import saran_acuan_dp, saran_acuan_greedy, hitung_ringkas

DIR = os.path.dirname(os.path.abspath(__file__))
HASIL = []


def catat(id_, judul, masukan, expected, actual, ok):
    HASIL.append(ok)
    print(f"[{'PASS' if ok else 'FAIL'}] {id_} {judul}\n       Input    : {masukan}\n       Expected : {expected}\n       Actual   : {actual}\n")


def saran(prog, katalog, teks):
    out = uji.jalankan(DIR, prog, teks + "\n", katalog)[0]
    return uji.baca(out)["nanggung"], out


def bandingkan(id_, judul, katalog, uang, teks=None):
    teks = teks or str(uang)
    ok, tampil_e, tampil_a = True, [], []
    for nama, prog, acuan in (("DP", "kurban_dp.py", saran_acuan_dp(katalog, uang)),
                              ("Greedy", "kurban_greedy.py", saran_acuan_greedy(katalog, uang))):
        got, _ = saran(prog, katalog, teks)
        g = [(t, c, w) for t, c, p, w in got]
        valid = all(hitung_ringkas(p, katalog) == (c, w) for t, c, p, w in got)
        ok = ok and g == acuan[:3] and valid
        tampil_e.append(f"{nama} {[(t, w) for t, c, w in acuan[:3]]}")
        tampil_a.append(f"{nama} {[(t, w) for t, c, w in g]}")
    catat(id_, judul, f"uang = {teks}", " ; ".join(tampil_e), " ; ".join(tampil_a), ok)


def main():
    kat0 = [("S1", "sapi", 21_000_000, 300, 2), ("S2", "sapi", 24_000_000, 360, 3), ("K1", "kambing", 3_000_000, 28, 4),
            ("K2", "kambing", 3_500_000, 35, 4), ("K3", "kambing", 4_000_000, 38, 4)]
    print("=" * 74 + "\n UJI TAMBAHAN - SARAN TAMBAHAN ANGGARAN\n" + "=" * 74 + "\n")

    # R01: anggaran yang tidak sejajar dengan grid Rp500 ribu
    for i, uang in enumerate((27_800_000, 28_250_000, 50_100_000, 99_990_000, 3_100_000), 1):
        bandingkan(f"R01-{i}", "Anggaran tidak sejajar grid", kat0, uang)

    # R02/R03: batas U+T. Harga 4 jt dan 5 jt; paket A+B = 9 jt = U + T tepat.
    kat_b = [("A", "kambing", 5_000_000, 50, 1), ("B", "kambing", 4_000_000, 20, 1)]
    bandingkan("R02", "Peningkatan tepat di batas U+T (Rp9 juta = 4 juta + 5 juta) harus muncul", kat_b, 4_000_000)
    kat_c = [("A", "kambing", 7_000_000, 50, 1)]
    got, out = saran("kurban_dp.py", kat_c, "1000000")
    got2, out2 = saran("kurban_greedy.py", kat_c, "1000000")
    catat("R03", "Peningkatan di luar U+T (harga 7 juta, uang 1 juta, U+T = 6 juta) tidak boleh muncul",
          "uang = 1000000", "DP dan Greedy: tanpa saran",
          f"DP = {got} ; Greedy = {got2}", got == [] and got2 == [])
    kat_d = [("A", "kambing", 6_000_000, 50, 1)]
    bandingkan("R03b", "Satu-satunya peningkatan tepat di U+T (harga 6 juta, uang 1 juta)", kat_d, 1_000_000)

    # R04: tidak ada peningkatan
    ok = True
    for prog in ("kurban_dp.py", "kurban_greedy.py"):
        got, out = saran(prog, kat0, "156000000")
        ok = ok and got == [] and "Tidak ada pilihan yang lebih baik" in out
    catat("R04", "Seluruh stok terbeli: tidak ada peningkatan", "uang = 156000000",
          "pesan 'Tidak ada pilihan yang lebih baik' dan tanpa saran", "lihat hasil", ok)

    # R05: FPB harga di bawah Rp5.000 (di sini FPB = Rp2.000). DP membaca tabel secara tepat; Greedy memakai langkah
    # max(FPB, Rp5.000) = Rp5.000, sehingga tambahan minimum Greedy dapat sedikit lebih besar dari nilai tepatnya.
    kat_f = [("K0", "kambing", 3_826_000, 35, 2), ("K1", "kambing", 5_166_000, 54, 1), ("K2", "kambing", 4_694_000, 36, 2)]
    uang = 8_000_000
    got_dp, _ = saran("kurban_dp.py", kat_f, str(uang))
    got_gr, _ = saran("kurban_greedy.py", kat_f, str(uang))
    ok = [(t, c, w) for t, c, p, w in got_dp] == saran_acuan_dp(kat_f, uang)[:3] and \
         [(t, c, w) for t, c, p, w in got_gr] == saran_acuan_greedy(kat_f, uang)[:3]
    catat("R05", "FPB harga Rp2.000 < Rp5.000: DP sesuai enumerasi, Greedy sesuai grid Rp5.000", f"uang = {uang}",
          f"DP {saran_acuan_dp(kat_f, uang)[:1]} ; Greedy (grid Rp5.000) {saran_acuan_greedy(kat_f, uang)[:1]}",
          f"DP {[(t, c, w) for t, c, p, w in got_dp][:1]} ; Greedy {[(t, c, w) for t, c, p, w in got_gr][:1]}", ok)
    tepat = saran_acuan_greedy_langkah(kat_f, uang, 2_000)
    print(f"  Info (batasan): Greedy dengan langkah tepat Rp2.000 (FPB) menemukan peningkatan pertama pada tambahan "
          f"Rp{tepat[0][0]:,}; dengan langkah Rp5.000 pada Rp{saran_acuan_greedy(kat_f, uang)[0][0]:,}. "
          f"Selisih hanya sebesar kurang dari satu langkah grid.\n".replace(",", "."))

    print("=" * 74)
    print(f" RINGKASAN UJI TAMBAHAN: {sum(HASIL)} dari {len(HASIL)} LULUS, {len(HASIL) - sum(HASIL)} GAGAL")
    print("=" * 74)

    print("\n" + "=" * 74 + "\n KARAKTERISASI KATALOG TIDAK VALID (informasi, bukan PASS/FAIL)\n" + "=" * 74)
    kasus = [("katalog kosong", []),
             ("kode duplikat", [("K1", "kambing", 3_000_000, 28, 2), ("K1", "kambing", 3_500_000, 35, 2)]),
             ("harga nol", [("K1", "kambing", 0, 28, 2), ("K2", "kambing", 3_500_000, 35, 2)]),
             ("harga negatif", [("K1", "kambing", -3_000_000, 28, 2), ("K2", "kambing", 3_500_000, 35, 2)]),
             ("stok negatif", [("K1", "kambing", 3_000_000, 28, -2), ("K2", "kambing", 3_500_000, 35, 2)]),
             ("stok pecahan", [("K1", "kambing", 3_000_000, 28, 2.5), ("K2", "kambing", 3_500_000, 35, 2)]),
             ("bobot negatif", [("K1", "kambing", 3_000_000, -28, 2), ("K2", "kambing", 3_500_000, 35, 2)])]
    for nama, kat in kasus:
        res = []
        for prog in ("kurban_dp.py", "kurban_greedy.py"):
            try:
                out, err, rc = uji.jalankan(DIR, prog, "10jt\n", kat)
                h = uji.baca(out)
                if "Traceback" in err:
                    res.append("error: " + err.strip().splitlines()[-1][:60])
                else:
                    res.append(f"berjalan, bobot {h['bobot']} kg, harga {h['harga']}")
            except Exception as e:                                   # waktu habis, dsb.
                res.append(f"gagal: {type(e).__name__}")
        print(f" {nama:<16} DP: {res[0]}\n{'':<17}Greedy: {res[1]}")
    return 0 if all(HASIL) else 1


def saran_acuan_greedy_langkah(kat, uang, langkah, toleransi=5_000_000):
    from verifikasi import greedy_acuan
    terbaik, hasil = greedy_acuan(kat, uang), []
    for a in range((uang // langkah + 1) * langkah, uang + toleransi + 1, langkah):
        w = greedy_acuan(kat, a)
        if w > terbaik:
            terbaik = w
            hasil.append((a - uang, a, w))
    return hasil


if __name__ == "__main__":
    sys.exit(main())
