# Rekomendasi Hewan Kurban untuk Pembeli (Greedy dan Dynamic Programming)

Program terminal untuk mata kuliah Desain dan Analisis Algoritma (INF203). Model: bounded knapsack
(pembeli boleh membeli beberapa ekor dari kode yang sama, selama stok ada dan uang cukup). Bobot yang
dimaksimalkan adalah bobot hidup, bukan berat daging; program tidak menentukan kelayakan syariat.
Program mengasumsikan katalog terpercaya (tidak ada validasi isi katalog) dan merupakan prototipe penelitian,
bukan sistem siap produksi.

## Instalasi
Python 3.8 atau lebih baru. DP, Greedy, uji.py, uji_tambahan.py, dan verifikasi.py tidak memerlukan library tambahan.
ILP (benchmark, verifikasi) memerlukan numpy dan scipy; grafik memerlukan matplotlib:

    pip install -r additional/requirements.txt

(Di sebagian sistem gunakan python3 dan pip3. Versi yang dipakai pada pengukuran: Python 3.13.18, NumPy 2.5.3,
SciPy 1.18.1; lihat additional/lingkungan.txt.)

## Menjalankan program
    python kurban_dp.py              (lalu ketik uang, misalnya 28jt)
    python kurban_dp.py --trace      (menampilkan langkah DP)
    python kurban_greedy.py

Format uang: 28000000, 28.000.000, Rp28.000.000, 28jt, 28,5jt, 28.5jt. Katalog dan stok ada pada variabel
KATALOG di kedua program (kode, jenis, harga, bobot, stok).

## Pengujian
    python uji.py                    (39 test case, harapan: 39 dari 39 lulus; log: additional/uji-final.txt)
    python uji.py --id TC-I05 TC-F05 TC-E01
    python uji_tambahan.py           (uji regresi saran anggaran R01-R05, harapan: 10 dari 10 lulus;
                                      log: additional/uji-tambahan-log.txt)
    python verifikasi.py             (verifikasi paket pada 300 skenario, kasus selisih terbesar, ILP, saran anggaran;
                                      menulis additional/verifikasi-paket.csv, saran-anggaran.csv, ringkasan di layar)

## Benchmark
    python benchmark.py              (kebenaran 300 skenario dan waktu; sekitar 1-3 menit)
    python benchmark.py --cepat      (singkat untuk demo)
    python bench30.py                (30 pengulangan = 5 katalog x 6 kali; menulis bench_runs.csv di folder kerja)
    python bench_tambahan.py         (melengkapi bench30 tanpa mengukur ulang waktu; membaca additional/bench-runs.csv,
                                      menulis bench-lengkap.csv, statistik-semua-metode.csv, struktur-katalog.csv,
                                      timeout-cek.csv, lingkungan.txt di additional/; beberapa menit)
    python bench_saran.py            (biaya saran tambahan anggaran; additional/bench-saran.csv)

## Grafik
    python grafik.py                 (membuat additional/grafik-waktu.png dari additional/bench-ringkas.csv)

## Peta folder additional/
- `bench-runs.csv`: hasil mentah bench30.py (salinan dengan nama bertanda hubung); `bench-ringkas.csv`: ringkasan per konfigurasi.
- `bench-lengkap.csv`: data mentah berkolom lengkap (catalog_id, seed, jenis, ekor, anggaran, fpb_harga, algoritma,
  repetition, runtime_ms, status, objective_kg, peak_kib).
- `statistik-semua-metode.csv`: jumlah sukses dan tersensor, mean, median, SD, min, maks semua metode, variasi antar dan dalam katalog.
- `struktur-katalog.csv`, `timeout-cek.csv`, `lingkungan.txt`, `bench-saran.csv`, `grafik-waktu.png`.
- `uji-final.txt`, `uji-tambahan-log.txt`, `verifikasi-log.txt`, `verifikasi-paket.csv`, `saran-anggaran.csv`: log dan bukti pengujian.

Waktu bergantung pada komputer; data acak memakai seed tetap sehingga jumlah benar/salah dapat diulang.
