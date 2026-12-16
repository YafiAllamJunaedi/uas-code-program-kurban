# kurban_greedy.py - Rekomendasi hewan kurban untuk pembeli (sudut pandang PEDAGANG) - Greedy
# Pembeli datang dengan sejumlah uang dan boleh membeli lebih dari satu hewan.
# Tujuan: total bobot terbesar dengan total harga tidak melebihi uang, dan jumlah per kode tidak melebihi stok.
# Kapasitas (informasi): kambing untuk 1 orang, sapi untuk 1-7 orang per ekor.
# Strategi: urutkan jenis hewan menurut bobot per harga (kg per juta), ambil sebanyak mungkin selama uang dan stok cukup.
import re
from decimal import Decimal
from functools import reduce
from math import gcd

KATALOG = [
    ("S1", "sapi",    21_000_000, 300, 2),
    ("S2", "sapi",    24_000_000, 360, 3),
    ("K1", "kambing",  3_000_000,  28, 4),
    ("K2", "kambing",  3_500_000,  35, 4),
    ("K3", "kambing",  4_000_000,  38, 4),
]
TOLERANSI = 5_000_000        # batas tambahan uang untuk rekomendasi "nanggung"
MAKS_UANG = 10_000_000_000   # batas atas input uang


def rp(x):
    return "Rp" + f"{x:,}".replace(",", ".")


def tampil_katalog():
    print("=== KATALOG HEWAN ===")
    print(f"{'Kode':<6}{'Jenis':<10}{'Harga':>16}{'Bobot':>8}{'Stok':>6}{'kg/juta':>10}")
    for kode, jenis, harga, bobot, stok in KATALOG:
        print(f"{kode:<6}{jenis:<10}{rp(harga):>16}{bobot:>6} kg{stok:>4} ekor{bobot / (harga / 1e6):>9.2f}")
    print()


def parse_uang(teks):
    """Format yang diterima: 28000000, 28.000.000, Rp28.000.000, 28jt, 28,5jt, 28.5jt."""
    t = teks.strip().lower().replace(" ", "")
    if len(t) > 30:
        raise ValueError("masukan terlalu panjang")
    if t.startswith("rp"):
        t = t[2:]
    if t.endswith("jt"):
        angka = t[:-2].replace(",", ".")
        if not re.fullmatch(r"\d+(\.\d+)?", angka):
            raise ValueError("format juta tidak dikenal")
        rupiah = Decimal(angka) * 1_000_000
        if rupiah != int(rupiah):
            raise ValueError("pecahan rupiah")
        nilai = int(rupiah)
    else:
        if not re.fullmatch(r"\d+|\d{1,3}(\.\d{3})+", t):
            raise ValueError("format angka tidak dikenal")
        nilai = int(t.replace(".", ""))
    if nilai <= 0 or nilai > MAKS_UANG:
        raise ValueError("uang di luar batas")
    return nilai


def baca_uang(pesan):
    while True:
        try:
            return parse_uang(input(pesan))
        except ValueError:
            print("  Input tidak valid. Contoh: 28jt, 28,5jt, 28000000, atau Rp28.000.000 (maksimal Rp10 miliar).")


def greedy(uang, cetak=False):
    urut = sorted(KATALOG, key=lambda h: h[3] / h[2], reverse=True)
    sisa, hasil = uang, []
    for kode, jenis, harga, bobot, stok in urut:
        n = min(stok, sisa // harga)
        hasil += [(kode, jenis, harga, bobot)] * n
        sisa -= n * harga
        if cetak:
            if n:
                print(f"  {kode}: AMBIL {n} dari stok {stok}  (sisa uang {rp(sisa)})")
            else:
                print(f"  {kode}: lewati  (sisa uang {rp(sisa)})")
    return hasil


def ringkas(daftar):
    """[S2, S2, K3] -> 'S2 x2 + K3' (urutan sesuai katalog)."""
    hitung = {}
    for h in daftar:
        hitung[h[0]] = hitung.get(h[0], 0) + 1
    return " + ".join(k + (f" x{hitung[k]}" if hitung[k] > 1 else "") for k, *_ in KATALOG if k in hitung)


def kapasitas(daftar):
    s = sum(1 for h in daftar if h[1] == "sapi")
    k = len(daftar) - s
    return len(daftar), k + 7 * s


def teks_orang(mn, mk):
    return f"{mn} orang" if mn == mk else f"{mn} sampai {mk} orang"


def persen(w, awal):
    return f", +{(w - awal) / awal * 100:.1f}%" if awal else ""


def main():
    tampil_katalog()
    uang = baca_uang("Uang pembeli (contoh 28jt) : ")

    print(f"\nREKOMENDASI (Greedy) untuk uang {rp(uang)}")
    print("Langkah Greedy (urut kg per juta, terbesar dulu):")
    hasil = greedy(uang, cetak=True)
    if not hasil:
        termurah = min(h[2] for h in KATALOG)
        print(f"\nUang belum cukup untuk hewan apa pun. Hewan termurah {rp(termurah)}.")
        print(f"Tambah minimal {rp(termurah - uang)} untuk bisa membeli.")
    total_harga = sum(h[2] for h in hasil)
    total_bobot = sum(h[3] for h in hasil)
    mn, mk = kapasitas(hasil)
    print(f"\nDengan uang {rp(uang)} Anda bisa mendapatkan:")
    for kode, jenis, harga, bb, stok in KATALOG:
        n = sum(1 for h in hasil if h[0] == kode)
        if n:
            print(f"  - {kode} x{n}  {jenis:<8} {rp(harga * n):>14}  {bb * n} kg")
    print(f"Total harga : {rp(total_harga)}")
    print(f"Total bobot : {total_bobot} kg")
    sisa = uang - total_harga
    print(f"Sisa uang   : {rp(sisa)}")
    langkah = max(reduce(gcd, (h[2] for h in KATALOG)), 5_000)
    print("\nREKOMENDASI SARAN : ")
    terbaik, opsi = total_bobot, []
    for anggaran in range((uang // langkah + 1) * langkah, uang + TOLERANSI + 1, langkah):
        tambah = anggaran - uang
        h2 = greedy(uang + tambah)
        w2 = sum(h[3] for h in h2)
        if w2 > terbaik:
            terbaik = w2
            opsi.append((tambah, h2, w2))
    if not opsi:
        print(f"Tidak ada pilihan yang lebih baik dengan tambahan sampai {rp(TOLERANSI)}.")
    for tambah, h2, w2 in opsi[:3]:
        mn, mk = kapasitas(h2)
        print(f"Tambah {rp(tambah)} (total {rp(uang + tambah)}) -> {ringkas(h2)}, "
              f"{w2} kg (naik {w2 - total_bobot} kg{persen(w2, total_bobot)}), "
              f"untuk {teks_orang(mn, mk)}")


if __name__ == "__main__":
    main()
