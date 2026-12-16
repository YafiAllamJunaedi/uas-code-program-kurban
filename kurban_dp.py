# kurban_dp.py - Rekomendasi hewan kurban untuk pembeli (sudut pandang PEDAGANG) - Dynamic Programming
# Pembeli datang dengan sejumlah uang dan boleh membeli lebih dari satu hewan.
# Tujuan: total bobot terbesar dengan total harga tidak melebihi uang, dan jumlah per kode tidak melebihi stok.
# Kapasitas (informasi): kambing untuk 1 orang, sapi untuk 1-7 orang per ekor.
# Jalankan: python kurban_dp.py            (tambahkan --trace untuk melihat langkah DP)
import re
from decimal import Decimal
import sys

KATALOG = [
    ("S1", "sapi",    21_000_000, 300, 2),
    ("S2", "sapi",    24_000_000, 360, 3),
    ("K1", "kambing",  3_000_000,  28, 4),
    ("K2", "kambing",  3_500_000,  35, 4),
    ("K3", "kambing",  4_000_000,  38, 4),
]
TOLERANSI = 5_000_000        # batas tambahan uang untuk rekomendasi "nanggung"
MAKS_UANG = 10_000_000_000   # batas atas input
TRACE = "--trace" in sys.argv


def rp(x):
    return "Rp" + f"{x:,}".replace(",", ".")


def tampil_katalog():
    print("=== KATALOG HEWAN ===")
    print(f"{'Kode':<6}{'Jenis':<10}{'Harga':>16}{'Bobot':>8}{'Stok':>6}")
    for kode, jenis, harga, bobot, stok in KATALOG:
        print(f"{kode:<6}{jenis:<10}{rp(harga):>16}{bobot:>6} kg{stok:>4} ekor")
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


def daftar_ekor():
    """Setiap ekor (sesuai stok) menjadi satu barang 0/1: (kode, jenis, harga, bobot)."""
    return [(k, j, h, b) for k, j, h, b, stok in KATALOG for _ in range(stok)]


def hitung_dp(batas, uang=None):
    dp = {0: (0, [])}
    if TRACE:
        print("TRACE DP (catatan: total harga -> bobot terbaik; hanya yang <= uang ditampilkan)")
        print("  Awal: 0 -> 0 kg")
    urut = {}
    for hewan in daftar_ekor():
        kode, jenis, harga, bobot = hewan
        urut[kode] = urut.get(kode, 0) + 1
        baru = dict(dp)                
        for c, (w, daftar) in dp.items():
            c2 = c + harga
            if c2 <= batas and (c2 not in baru or w + bobot > baru[c2][0]):
                baru[c2] = (w + bobot, daftar + [hewan])
        if TRACE:
            tambahan = sorted(c for c in baru if c not in dp or baru[c] != dp[c])
            tampil = [c for c in tambahan if uang is None or c <= uang]
            print(f"  Setelah {kode} ekor ke-{urut[kode]} ({rp(harga)}, {bobot} kg): "
                  f"{len(baru)} catatan, baru/berubah: "
                  + (", ".join(f"{rp(c)} -> {baru[c][0]} kg" for c in tampil) if tampil else "(tidak ada yang <= uang)"))
        dp = baru
    if TRACE:
        print()
    return dp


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


def main():
    tampil_katalog()
    uang = baca_uang("Uang pembeli (contoh 28jt) : ")
    dp = hitung_dp(uang + TOLERANSI, uang)

    print(f"\nREKOMENDASI (Dynamic Programming) untuk uang {rp(uang)}")
    dalam = [(w, -c, c) for c, (w, d) in dp.items() if c <= uang]
    if max(dalam)[0] == 0:
        termurah = min(h[2] for h in KATALOG)
        print(f"Uang belum cukup untuk hewan apa pun. Hewan termurah {rp(termurah)}.")
        print(f"Tambah minimal {rp(termurah - uang)} untuk bisa membeli.")
    bobot, _, biaya = max(dalam)
    paket = dp[biaya][1]
    total_harga = sum(h[2] for h in paket)
    total_bobot = sum(h[3] for h in paket)
    mn, mk = kapasitas(paket)
    print(f"Dengan uang {rp(uang)} Anda bisa mendapatkan:")
    for kode, jenis, harga, bb, stok in KATALOG:
        n = sum(1 for h in paket if h[0] == kode)
        if n:
            print(f"  - {kode} x{n}  {jenis:<8} {rp(harga * n):>14}  {bb * n} kg")
    print(f"Total harga : {rp(total_harga)}")
    print(f"Total bobot : {total_bobot} kg")
    sisa = uang - total_harga
    print(f"Sisa uang   : {rp(sisa)}")

    print("\nREKOMENDASI SARAN : ")
    terbaik, opsi = total_bobot, []
    for c in sorted(c for c in dp if c > uang):
        w, daftar = dp[c]
        if w > terbaik:
            terbaik = w
            opsi.append((c, w, daftar))
    if not opsi:
        print(f"Tidak ada pilihan yang lebih baik dengan tambahan sampai {rp(TOLERANSI)}.")
    for c, w, daftar in opsi[:3]:
        mn, mk = kapasitas(daftar)
        print(f"Tambah {rp(c - uang)} (total {rp(c)}) -> {ringkas(daftar)}, "
              f"{w} kg (naik {w - total_bobot} kg"
              + (f", +{(w - total_bobot) / total_bobot * 100:.1f}%)" if total_bobot else ")"))


if __name__ == "__main__":
    main()
