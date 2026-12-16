#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
uji.py - Pengujian black-box untuk kurban_dp.py dan kurban_greedy.py (model stok terbatas).

Program dijalankan seperti pengguna (lewat terminal), lalu keluarannya dibaca dan dibandingkan
dengan nilai yang dihitung manual atau dengan brute force yang ditulis terpisah di file ini.

Pakai :  python uji.py                       (menguji program final di folder ini)
         python uji.py --folder versi_awal   (menguji program versi awal; hanya test case yang tidak
                                              bergantung pada model stok, yaitu tidak valid, format, edge case)
         python uji.py --id TC-F04 TC-E01    (hanya test case tertentu)
"""
import argparse
import itertools
import os
import random
import re
import subprocess
import sys
import tempfile

DIR = os.path.dirname(os.path.abspath(__file__))


def rp(x):
    return "Rp" + f"{x:,}".replace(",", ".")


def angka(teks):
    return int(teks.replace(".", ""))


# ------------------------------------------------------------ menjalankan program
def jalankan(folder, program, masukan, katalog=None):
    path = os.path.join(folder, program)
    tmp = None
    if katalog is not None:   # ganti isi KATALOG pada salinan sementara program
        src = open(path, encoding="utf-8").read()
        if "stok" not in src:                 # program versi awal memakai 4 kolom (tanpa stok)
            katalog = [h[:4] for h in katalog]
        baru = "KATALOG = [\n" + "".join(f"    {h!r},\n" for h in katalog) + "]\n"
        src2 = re.sub(r"KATALOG = \[.*?\n\]\n", lambda m: baru, src, count=1, flags=re.S)
        tmp = tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8")
        tmp.write(src2)
        tmp.close()
        path = tmp.name
    try:
        p = subprocess.run([sys.executable, path], input=masukan, capture_output=True, text=True,
                           timeout=60, encoding="utf-8")
        return p.stdout, p.stderr, p.returncode
    finally:
        if tmp:
            os.remove(tmp.name)


def baca(out):
    """Ambil hasil utama dan opsi nanggung dari keluaran program. 'kode' berisi satu entri per ekor."""
    hasil = {"kode": [], "harga": None, "bobot": None, "judul_uang": None, "nanggung": [], "belum_cukup": False}
    m = re.search(r"untuk uang Rp([\d.]+)", out)
    if m:
        hasil["judul_uang"] = angka(m.group(1))
    for m in re.finditer(r"^\s+- (\S+?)(?: x(\d+))?\s+(?:sapi|kambing)\s", out, flags=re.M):
        hasil["kode"] += [m.group(1)] * int(m.group(2) or 1)
    m = re.search(r"Total harga : Rp([\d.]+)", out)
    hasil["harga"] = angka(m.group(1)) if m else None
    m = re.search(r"Total bobot : (\d+) kg", out)
    hasil["bobot"] = int(m.group(1)) if m else None
    hasil["belum_cukup"] = "belum cukup untuk hewan apa pun" in out
    for m in re.finditer(r"^Tambah Rp([\d.]+) \(total Rp([\d.]+)\) -> (.+?), (\d+) kg", out, flags=re.M):
        hasil["nanggung"].append((angka(m.group(1)), angka(m.group(2)), m.group(3), int(m.group(4))))
    return hasil


def teks_kode(kode):
    """['S2','S2','K3'] -> 'K3 + S2 x2' (urut abjad, ekor yang sama digabung)."""
    hitung = {}
    for k in kode:
        hitung[k] = hitung.get(k, 0) + 1
    return " + ".join(k + (f" x{n}" if n > 1 else "") for k, n in sorted(hitung.items()))


def ringkas(h):
    if h["belum_cukup"]:
        return "belum cukup untuk hewan apa pun"
    if h["bobot"] is None:
        return "tidak ada hasil"
    return f"{teks_kode(h['kode'])}, {h['bobot']} kg, {rp(h['harga'])}"


# ------------------------------------------------------------ pembanding brute force (dengan stok)
def terbaik_bf(katalog, uang):
    """Bobot maksimal dengan total harga <= uang, mencoba semua jumlah ekor per kode (0..stok)."""
    best = 0
    for jml in itertools.product(*[range(k[4] + 1) for k in katalog]):
        harga = sum(j * k[2] for j, k in zip(jml, katalog))
        if harga <= uang:
            best = max(best, sum(j * k[3] for j, k in zip(jml, katalog)))
    return best


# ------------------------------------------------------------ kerangka uji
class Pencatat:
    def __init__(self, hanya):
        self.hasil, self.hanya = [], set(hanya) if hanya else None

    def catat(self, id_, kat, judul, masukan, expected, actual, ok):
        if self.hanya and id_ not in self.hanya:
            return
        self.hasil.append(ok)
        print(f"[{'PASS' if ok else 'FAIL'}] {id_} ({kat}) {judul}")
        print(f"       Input    : {masukan}")
        print(f"       Expected : {expected}")
        print(f"       Actual   : {actual}")
        print()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--folder", default=DIR)
    ap.add_argument("--id", nargs="*")
    a = ap.parse_args()
    folder = os.path.abspath(a.folder)
    lama = "stok" not in open(os.path.join(folder, "kurban_dp.py"), encoding="utf-8").read()
    T = Pencatat(a.id)
    print("=" * 74)
    print(f" PENGUJIAN  folder = {os.path.relpath(folder, DIR) if folder != DIR else '. (final)'}")
    if lama:
        print(" Program versi awal (tanpa stok): hanya test case I, F, dan E01 yang dijalankan.")
    print("=" * 74 + "\n")

    def uji_hasil(id_, kat, judul, uang, dp_exp, gr_exp):
        """dp_exp/gr_exp = (daftar kode per ekor, bobot, harga)."""
        hd = baca(jalankan(folder, "kurban_dp.py", uang + "\n")[0])
        hg = baca(jalankan(folder, "kurban_greedy.py", uang + "\n")[0])
        cocok = lambda h, e: (sorted(h["kode"]), h["bobot"], h["harga"]) == (sorted(e[0]), e[1], e[2])
        fmt = lambda e: f"{teks_kode(e[0])}, {e[1]} kg, {rp(e[2])}"
        T.catat(id_, kat, judul, f"uang = {uang}", f"DP = {fmt(dp_exp)} ; Greedy = {fmt(gr_exp)}",
                f"DP = {ringkas(hd)} ; Greedy = {ringkas(hg)}", cocok(hd, dp_exp) and cocok(hg, gr_exp))
        return hd, hg

    semua = ["S1", "S1", "S2", "S2", "S2", "K1", "K1", "K1", "K1", "K2", "K2", "K2", "K2", "K3", "K3", "K3", "K3"]

    if not lama:
        # -------------------------------------------------------- NORMAL
        uji_hasil("TC-N01", "Normal", "Uang Rp28 juta: DP lebih berat dari Greedy", "28jt",
                  (["S2", "K3"], 398, 28_000_000), (["S2", "K2"], 395, 27_500_000))
        hd, hg = uji_hasil("TC-N02", "Normal", "Uang Rp22 juta: satu sapi", "22jt",
                           (["S1"], 300, 21_000_000), (["S1"], 300, 21_000_000))
        ok = [(t, c, w) for t, c, k, w in hd["nanggung"][:1]] == [(2_000_000, 24_000_000, 360)] and \
             [(t, c, w) for t, c, k, w in hg["nanggung"][:1]] == [(2_000_000, 24_000_000, 360)]
        T.catat("TC-N03", "Normal", "Saran nanggung pertama pada uang Rp22 juta", "uang = 22jt",
                "DP dan Greedy: tambah Rp2.000.000 menjadi S2, 360 kg",
                f"DP = {[(t, w) for t, c, k, w in hd['nanggung'][:1]]} ; Greedy = {[(t, w) for t, c, k, w in hg['nanggung'][:1]]}", ok)
        uji_hasil("TC-N04", "Normal", "Uang Rp50 juta: dua ekor sapi S2 (jenis sama boleh lebih dari satu)", "50jt",
                  (["S2", "S2"], 720, 48_000_000), (["S2", "S2"], 720, 48_000_000))
        uji_hasil("TC-N05", "Normal", "Uang Rp100 juta terpakai penuh", "100jt",
                  (["S1", "S2", "S2", "S2", "K2", "K2"], 1450, 100_000_000), (["S1", "S2", "S2", "S2", "K2", "K2"], 1450, 100_000_000))
        hd, hg = uji_hasil("TC-N06", "Normal", "Uang Rp125 juta: DP lebih berat dari Greedy", "125jt",
                           (["S1", "S1", "S2", "S2", "S2", "K2", "K2", "K3"], 1788, 125_000_000),
                           (["S1", "S1", "S2", "S2", "S2", "K2", "K2", "K2"], 1785, 124_500_000))
        T.catat("TC-N07", "Normal", "Saran nanggung DP pada uang Rp125 juta (opsi pertama)", "uang = 125jt",
                "tambah Rp500.000 menjadi 1791 kg",
                f"tambah {rp(hd['nanggung'][0][0])} menjadi {hd['nanggung'][0][3]} kg" if hd["nanggung"] else "tidak ada saran",
                bool(hd["nanggung"]) and (hd["nanggung"][0][0], hd["nanggung"][0][3]) == (500_000, 1791))
        uji_hasil("TC-N08", "Normal", "Hanya cukup untuk kambing", "10500000",
                  (["K2", "K2", "K2"], 105, 10_500_000), (["K2", "K2", "K2"], 105, 10_500_000))
        uji_hasil("TC-N09", "Normal", "Uang Rp75 juta: tiga S2 ditambah satu K1", "75jt",
                  (["S2", "S2", "S2", "K1"], 1108, 75_000_000), (["S2", "S2", "S2", "K1"], 1108, 75_000_000))

        # -------------------------------------------------------- BATAS
        uji_hasil("TC-B01", "Batas", "Uang tepat sama dengan hewan termurah", "3000000",
                  (["K1"], 28, 3_000_000), (["K1"], 28, 3_000_000))
        hd = baca(jalankan(folder, "kurban_dp.py", "2999999\n")[0])
        hg = baca(jalankan(folder, "kurban_greedy.py", "2999999\n")[0])
        T.catat("TC-B02", "Batas", "Uang kurang Rp1 dari hewan termurah", "uang = 2999999",
                "DP dan Greedy: belum cukup untuk hewan apa pun", f"DP = {ringkas(hd)} ; Greedy = {ringkas(hg)}",
                hd["belum_cukup"] and hg["belum_cukup"])
        uji_hasil("TC-B03", "Batas", "Uang tepat sama dengan harga satu sapi", "21000000",
                  (["S1"], 300, 21_000_000), (["S1"], 300, 21_000_000))
        uji_hasil("TC-B04", "Batas", "Uang tepat sama dengan harga seluruh stok", "156000000",
                  (semua, 2084, 156_000_000), (semua, 2084, 156_000_000))
        uji_hasil("TC-B05", "Batas", "Uang sangat besar (Rp1 miliar): stok habis, tidak ada ekor yang berlebih", "1000000000",
                  (semua, 2084, 156_000_000), (semua, 2084, 156_000_000))
        uji_hasil("TC-B06", "Batas", "Uang Rp24 juta: satu S2", "24000000",
                  (["S2"], 360, 24_000_000), (["S2"], 360, 24_000_000))
        uji_hasil("TC-B07", "Batas", "Stok membatasi: uang Rp96 juta tidak boleh memberi S2 empat ekor (stok S2 = 3)", "96000000",
                  (["S1", "S2", "S2", "S2", "K1"], 1408, 96_000_000), (["S1", "S2", "S2", "S2", "K1"], 1408, 96_000_000))

    # ------------------------------------------------------------ INPUT TIDAK VALID
    def uji_tolak(id_, judul, teks, label):
        masukan = f"{teks}\n28jt\n"
        outs = []
        ok = True
        for prog in ("kurban_dp.py", "kurban_greedy.py"):
            out, err, rc = jalankan(folder, prog, masukan)
            h = baca(out)
            outs.append("traceback" if "Traceback" in err else ("meminta ulang" if "tidak valid" in out and h["judul_uang"] == 28_000_000 else f"uang terbaca {rp(h['judul_uang']) if h['judul_uang'] else 'tidak ada'}"))
            ok = ok and "Traceback" not in err and "tidak valid" in out and h["judul_uang"] == 28_000_000
        T.catat(id_, "Tidak valid", judul, f"uang = {label}, lalu 28jt",
                "ditolak dengan pesan 'tidak valid', diminta ulang, lalu memproses 28jt (tanpa traceback)",
                f"DP: {outs[0]} ; Greedy: {outs[1]}", ok)

    uji_tolak("TC-I01", "Teks bukan angka", "abc", "'abc'")
    uji_tolak("TC-I02", "Nol", "0", "'0'")
    uji_tolak("TC-I03", "Negatif", "-5jt", "'-5jt'")
    uji_tolak("TC-I04", "Kosong", "", "'' (langsung Enter)")
    uji_tolak("TC-I05", "Tak hingga", "infjt", "'infjt'")
    uji_tolak("TC-I06", "Desimal tanpa satuan", "1.5", "'1.5'")

    # ------------------------------------------------------------ FORMAT UANG VALID
    def uji_format(id_, teks, harapan):
        masukan = f"{teks}\n1jt\n"      # 1jt = penanda: bila baris pertama ditolak, program memakai 1jt
        ok, tampil = True, []
        for prog in ("kurban_dp.py", "kurban_greedy.py"):
            out, err, rc = jalankan(folder, prog, masukan)
            h = baca(out)
            terbaca = "traceback" if "Traceback" in err else (rp(h["judul_uang"]) if h["judul_uang"] else "tidak ada")
            tampil.append(terbaca)
            ok = ok and h["judul_uang"] == harapan
        T.catat(id_, "Format", f"Format uang '{teks}'", f"uang = '{teks}'", f"terbaca {rp(harapan)}",
                f"DP: {tampil[0]} ; Greedy: {tampil[1]}", ok)

    uji_format("TC-F01", "28jt", 28_000_000)
    uji_format("TC-F02", "28000000", 28_000_000)
    uji_format("TC-F03", "28.000.000", 28_000_000)
    uji_format("TC-F04", "28,5jt", 28_500_000)
    uji_format("TC-F05", "28.5jt", 28_500_000)
    uji_format("TC-F06", "Rp28.000.000", 28_000_000)

    # ------------------------------------------------------------ TAMBAHAN SESUDAH REVIEW
    if not lama:
        for id_, teks, label in (("TC-I07", "9" * 400 + "jt", "400 digit + 'jt'"), ("TC-I08", "10000000001", "Rp10 miliar + 1"),
                                 ("TC-I09", "0.0000001jt", "pecahan rupiah")):
            uji_tolak(id_, label, teks, label)
        uji_format("TC-F07", "10000000000", 10_000_000_000)
        for id_, uang, dp_e, gr_e in (("TC-E03", "27800000", (200_000, 398), (2_700_000, 423)),
                                      ("TC-E04", "2999999", (1, 28), (1, 28))):
            got = []
            for prog in ("kurban_dp.py", "kurban_greedy.py"):
                n = baca(jalankan(folder, prog, uang + "\n")[0])["nanggung"]
                got.append((n[0][0], n[0][3]) if n else None)
            T.catat(id_, "Edge case", "Tambahan minimum (anggaran tidak sejajar grid / di bawah harga termurah)",
                    f"uang = {uang}", f"DP = {dp_e} ; Greedy = {gr_e}", f"DP = {got[0]} ; Greedy = {got[1]}", got == [dp_e, gr_e])

    # ------------------------------------------------------------ EDGE CASE KATALOG KHUSUS
    kat_x = [("X1", "kambing", 5_000_000, 50, 1), ("X2", "kambing", 5_450_000, 70, 1)]
    hd = baca(jalankan(folder, "kurban_dp.py", "5000000\n", kat_x)[0])
    hg = baca(jalankan(folder, "kurban_greedy.py", "5000000\n", kat_x)[0])
    t_dp = hd["nanggung"][0][0] if hd["nanggung"] else None
    t_gr = hg["nanggung"][0][0] if hg["nanggung"] else None
    T.catat("TC-E01", "Edge case", "Harga bukan kelipatan Rp500.000: tambahan minimal harus tepat",
            "katalog X1 Rp5.000.000 (50 kg), X2 Rp5.450.000 (70 kg), stok 1 ekor; uang = 5000000",
            "DP dan Greedy: tambah Rp450.000 menjadi X2, 70 kg",
            f"DP: tambah {rp(t_dp) if t_dp else '-'} ; Greedy: tambah {rp(t_gr) if t_gr else '-'}",
            t_dp == 450_000 and t_gr == 450_000)

    if not lama:
        kat_y = [("X1", "kambing", 5_000_000, 50, 1), ("X2", "kambing", 4_000_000, 45, 2)]
        hd = baca(jalankan(folder, "kurban_dp.py", "20000000\n", kat_y)[0])
        hg = baca(jalankan(folder, "kurban_greedy.py", "20000000\n", kat_y)[0])
        exp = (["X1", "X2", "X2"], 140, 13_000_000)
        ok = all((sorted(h["kode"]), h["bobot"], h["harga"]) == (sorted(exp[0]), exp[1], exp[2]) for h in (hd, hg))
        T.catat("TC-E02", "Edge case", "Stok kecil membatasi: uang jauh lebih besar dari total stok",
                "katalog X1 Rp5.000.000 (50 kg, stok 1), X2 Rp4.000.000 (45 kg, stok 2); uang = 20000000",
                f"DP dan Greedy: {teks_kode(exp[0])}, {exp[1]} kg, {rp(exp[2])}",
                f"DP = {ringkas(hd)} ; Greedy = {ringkas(hg)}", ok)

        # -------------------------------------------------------- VERIFIKASI ACAK
        rng = random.Random(2026)
        JUMLAH = 200
        beda_dp = melebihi = beda_nang = gr_sub = 0
        contoh = ""
        for _ in range(JUMLAH):
            kat = []
            for i in range(rng.randint(3, 6)):
                if rng.random() < 0.3:
                    h = rng.randrange(170, 301) * 100_000
                    kat.append((f"S{i}", "sapi", h, int(h / 1e6 * rng.uniform(11.5, 15.5)), rng.randint(1, 3)))
                else:
                    h = rng.randrange(25, 56) * 100_000
                    kat.append((f"K{i}", "kambing", h, int(h / 1e6 * rng.uniform(7, 11)), rng.randint(1, 4)))
            total = sum(h[2] * h[4] for h in kat)
            uang = max(500_000, round(total * rng.uniform(0.1, 0.9) / 500_000) * 500_000)
            bw = terbaik_bf(kat, uang)
            hd = baca(jalankan(folder, "kurban_dp.py", f"{uang}\n", kat)[0])
            hg = baca(jalankan(folder, "kurban_greedy.py", f"{uang}\n", kat)[0])
            if (hd["bobot"] or 0) != bw:
                beda_dp += 1
                contoh = contoh or f"uang={uang}, brute force {bw} kg, DP {hd['bobot']} kg"
            stok = {h[0]: h[4] for h in kat}
            for h in (hd, hg):
                if (h["harga"] or 0) > uang or any(h["kode"].count(k) > stok[k] for k in set(h["kode"])):
                    melebihi += 1
            if (hg["bobot"] or 0) > bw:
                melebihi += 1
            if (hg["bobot"] or 0) < bw:
                gr_sub += 1
            for t, c, kd, w in hd["nanggung"]:         # tiap saran nanggung DP harus sama dengan optimal pada total itu
                if terbaik_bf(kat, c) != w or c != uang + t:
                    beda_nang += 1
        T.catat("TC-V01", "Verifikasi", f"Bobot DP sama dengan brute force pada {JUMLAH} skenario acak (seed 2026)",
                f"{JUMLAH} skenario, 3-6 jenis hewan, stok 1-4", "0 ketidakcocokan",
                f"{beda_dp} ketidakcocokan" + (f" ; contoh: {contoh}" if contoh else ""), beda_dp == 0)
        T.catat("TC-V02", "Verifikasi", "Greedy tidak melebihi optimal; semua hasil tidak melebihi uang dan stok",
                f"{JUMLAH} skenario acak", "0 pelanggaran", f"{melebihi} pelanggaran", melebihi == 0)
        T.catat("TC-V03", "Verifikasi", "Setiap saran nanggung DP sama dengan bobot optimal untuk total tersebut",
                f"{JUMLAH} skenario acak", "0 ketidakcocokan", f"{beda_nang} ketidakcocokan", beda_nang == 0)
        print(f"Info (bukan uji): Greedy kurang optimal pada {gr_sub} dari {JUMLAH} skenario ({100 * gr_sub / JUMLAH:.1f}%).\n")

    lulus = sum(T.hasil)
    print("=" * 74)
    print(f" RINGKASAN: {lulus} dari {len(T.hasil)} test case LULUS, {len(T.hasil) - lulus} GAGAL")
    print("=" * 74)
    return 0 if lulus == len(T.hasil) else 1


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    sys.exit(main())
