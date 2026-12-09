# Tabu Search Alfan — kerangka eksperimen bersama

Implementasi aktif untuk perbandingan UAS adalah `algoritma_alfan_tabu_search.py`, menggunakan evaluator dan dekode split bersama. File, hasil ACO, serta komponen bersama milik Okky tidak diubah.

## Penataan file

Tidak ada subfolder khusus TS milik Alfan. Kode dan dokumentasi berada di direktori bersama `kode`, hasil di `kode/hasil`, dan pengujian di `kode/tests`. File milik Alfan dibedakan dengan akhiran `_alfan_tabu_search`.

File utama: `algoritma_alfan_tabu_search.py`, `jalankan_alfan_tabu_search.py`, `tuning_alfan_tabu_search.py`, dan `tests/test_alfan_tabu_search.py`. Dataset yang digunakan adalah `Data_Paper_Sun2022.xlsx` milik kerangka bersama; tidak diperlukan salinan dataset khusus TS.

Pengecualian kompatibilitas: `ts.py` hanya penghubung registry; `hasil_TS.xlsx` dan `riwayat_TS.pkl` mempertahankan nama yang diperlukan runner/dashboard Okky. `jalankan_alfan_tabu_search.py` menjalankan runner bersama khusus TS lalu membuat salinan identik `hasil/arsip/hasil_alfan_tabu_search.xlsx` dan `hasil/arsip/riwayat_alfan_tabu_search.pkl`. Salinan disimpan di `hasil/arsip/` agar dashboard tidak menghitung TS dua kali. Jika menjalankan runner bersama secara langsung, salinan Alfan tidak otomatis diperbarui; gunakan script Alfan agar tetap sinkron. Tuning langsung menghasilkan `tuning_alfan_tabu_search.xlsx`.

Kode, notebook, dataset salinan, pengujian, dokumentasi, dan hasil TS mandiri lama telah dihapus dari versi kerja karena tidak diperlukan oleh prosedur aktif. Manifest pemindahan lama juga dihapus. Versi tersebut masih dapat dipulihkan dari riwayat Git pada commit `1d35f0a`; hasil lama tidak boleh dicampur dengan hasil prosedur aktif.

## Prosedur

- Data dibaca oleh `vrptw_core.baca_excel` dari dataset bersama.
- Solusi awal: permutasi acak pelanggan dengan `random.Random(seed)`.
- Neighborhood: relocate, swap, dan pembalikan segmen (2-opt) pada permutasi. Solusi identik dan duplikat dalam satu neighborhood dibuang.
- Setiap kandidat, termasuk kandidat tabu dan cache hit, dinilai melalui `uas_core.Evaluator.nilai`. Solusi awal dihitung satu evaluasi. Tidak ada skor kandidat yang dihitung di luar evaluator.
- Dekode split bersama menentukan pembagian rute. Arc tabu adalah adjacency permutasi (dengan sentinel depot pada kedua ujung), bukan arc pembagian rute hasil split.
- Arc yang dihapus dilarang ditambahkan kembali selama tenure acak `max(1, tenure - variasi)` sampai `tenure + variasi` iterasi berikutnya, inklusif. Kandidat tabu diizinkan bila memperbaiki best-global sebelum evaluasi kandidat (aspiration).
- Pilih kandidat admissible terbaik, termasuk langkah yang lebih buruk. Urutan pemindaian dan pemecahan skor seri diacak secara reproducible.
- Jika semua kandidat tabu, tetap di solusi saat ini dan tunggu expiry tabu terdekat tanpa reset. Pemindaian yang sudah dilakukan tetap menghabiskan evaluasi aktual. Waktu tunggu tidak menambah evaluasi fiktif.
- Simpan best-so-far evaluator, bukan hanya solusi terakhir. Anggaran tidak dilampaui, termasuk pemindaian neighborhood parsial. Kasus satu pelanggan berhenti setelah solusi awal karena tidak memiliki tetangga.
- Riwayat merekam nomor evaluasi saat perbaikan pertama ditemukan; `iter_terbaik` merekam iterasi pemindaian tersebut (0 jika solusi awal).

Skenario sama persis dengan ACO: S1 40.200, S2a 2.000, S2b 5.000, S3 40.200 evaluasi. S3 menambahkan 1.000 per kunjungan yang tidak memenuhi `E < tiba < L`, termasuk tepat pada E/L. Ini penalti besar, bukan larangan keras. Audit hasil akhir dan dekode untuk pelaporan tidak dihitung sebagai pencarian, mengikuti kerangka bersama.

## Tuning dan eksperimen

Dari direktori mana pun, tuning dan test dapat dijalankan dengan path absolut:

```bash
python3 /run/media/alfan_ghofari/Data/BARU/KULIAH/7/SC/cila/eksperimen_tabu_search/kode/tuning_alfan_tabu_search.py
python3 -m unittest discover -s /run/media/alfan_ghofari/Data/BARU/KULIAH/7/SC/cila/eksperimen_tabu_search/kode/tests -v
```

Tuning: S1, tenure 3/5/7/10/15, variasi tetap 2, seed 1–10 (50 run). Output `hasil/tuning_alfan_tabu_search.xlsx`: Ringkasan dan Semua_ulangan. Urutan pemilihan: Z rata-rata (dibulatkan 8 desimal hanya untuk tie-break noise), capai best-known terbesar, evaluasi sampai solusi terbaik terkecil, lalu tenure terkecil. Waktu tidak dipakai sebagai tie-break. Tuning ulang tidak menulis kode otomatis; salin hasil terpilih ke `PARAM_TERPILIH` di `algoritma_alfan_tabu_search.py` sebelum eksperimen utama.

Runner bersama membutuhkan working directory berikut karena path data/output relatif:

```bash
cd /run/media/alfan_ghofari/Data/BARU/KULIAH/7/SC/cila/eksperimen_tabu_search/kode
python3 jalankan_alfan_tabu_search.py
```

Runner hanya menjalankan TS, 4 skenario × 30 seed 2026–2055 dengan 15 proses, menghasilkan `hasil/hasil_TS.xlsx` dan `hasil/riwayat_TS.pkl`. Registry dan dashboard mendeteksi TS tanpa perubahan file. Modul `algoritma_alfan_tabu_search.py` hanya mengimpor library standar dan kerangka bersama; multiprocessing hanya ada pada script tuning.

## Hasil validasi implementasi

Tuning 50 run selesai: seluruh konfigurasi mencapai Z 1004.068974358974 pada seluruh seed tuning. Tenure 10 dan 15 sama-sama memiliki rata-rata evaluasi sampai solusi terbaik 1804.2; tenure 10 dipilih dengan tie-break tenure terkecil. `PARAM_TERPILIH = dict(tenure=10, variasi=2)`.

Eksperimen utama 120 run selesai menggunakan runner bersama:

| Skenario | Z rata-rata | Std Z | Mencapai Z 1004.068974 |
| --- | ---: | ---: | ---: |
| S1 | 1004.068974 | 0.000000 | 100% |
| S2a | 1007.781590 | 5.608814 | 53.33% |
| S2b | 1004.450513 | 2.089772 | 96.67% |
| S3 | 1004.068974 | 0.000000 | 100% |

Pengujian aktif terdiri dari sembilan test TS/integrasi pada `tests/test_alfan_tabu_search.py`: neighborhood, aspiration, anggaran/evaluator bersama, cache dan pemilihan tuning, reproduksibilitas/S3, validasi parameter, pemindaian parsial, sinkronisasi output, serta registry. Pengujian TS mandiri lama tidak lagi termasuk suite aktif.

Eksperimen utama 120 run tidak diulang saat pembersihan; hasilnya dipertahankan. Audit hasil sebelumnya memeriksa kelengkapan seed, anggaran evaluasi tepat, kecocokan riwayat dengan hasil akhir, dan rumus penalti S3. Salinan hasil bernama Alfan identik byte dengan hasil standar.

## Interpretasi

Hasil prosedur aktif tidak berasal dari konversi hasil TS mandiri lama. Keduanya dapat berbeda karena solusi awal, representasi, dekoder, dan batas S3 berbeda. Tidak ada klaim optimum global. Waktu TS/ACO belum merupakan perbandingan final sebelum keduanya dijalankan pada perangkat dan kondisi eksekusi yang sama. Uji statistik lintas algoritma/laporan akhir merupakan langkah terpisah setelah seluruh hasil tersedia.
