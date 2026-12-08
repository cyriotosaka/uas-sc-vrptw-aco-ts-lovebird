**ARSIP TS MANDIRI — bukan implementasi aktif untuk perbandingan ACO.**

# Eksperimen VRPTW — Tabu Search saja

Eksperimen mandiri pada kasus distribusi produk segar R-FAPDC, Dalian, dari Sun dkk. (2022), *Agriculture* 12(10), 1669. Terdapat 13 pelanggan dan satu depot. Tidak menjalankan atau mengimpor GA maupun Greedy. File eksperimen lama tidak diubah.

## Data dan model

`Data_Paper_Sun2022_arsip_alfan_tabu_search.xlsx` merupakan salinan terfilter dari data paper pada proyek induk. Nilai data masalah dipertahankan; parameter GA (pop, pc, pm, iterasi) serta rute hasil GA dihapus. Sheet Rute hanya memuat kondisi awal Tabel 10, yang digunakan sebagai solusi awal, bukan algoritma pembanding.

- Koordinat/permintaan: Tabel 4; jarak: Tabel 4–5; waktu: Tabel 6; biaya/kendaraan: Tabel 7.
- Koordinat depot adalah perkiraan, hanya digunakan untuk peta. Optimasi menggunakan matriks jarak paper, bukan jarak dari koordinat.
- Angka jarak mengikuti salinan paper proyek, termasuk catatan kemiripan sebagian jarak node 7 dan 4. Ini bukan validasi independen terhadap publikasi asli.
- Parameter tidak relevan dengan pencarian tidak digunakan.

Model: `Z = C1 + C2 + C3 + (1 - F)`, dengan biaya tetap C1, biaya transportasi C2, penalti waktu C3, dan kepuasan fuzzy rata-rata F. Z lebih kecil lebih baik. Penggabungan biaya dan ketidakpuasan mengikuti model proyek/paper, bukan normalisasi multiobjektif baru.

Kendala keras: pelanggan dilayani tepat sekali, kapasitas per kendaraan tidak terlampaui, kendaraan maksimal n_maks. Kendaraan mulai dan berakhir di depot. Semua berangkat pada t0. Jendela waktu **lunak**: tiba terlalu awal/terlambat dikenai penalti; luar toleransi memberi kepuasan nol. Ini tidak diklaim sebagai solusi untuk varian hard-time-window VRPTW.

## Algoritma

1. Mulai dari rute awal Tabel 10.
2. Enumerasi tetangga unik dengan relocate, swap, dan 2-opt. Relocate bisa menghapus rute kosong atau membuka kendaraan baru selama batas armada dipenuhi.
3. Abaikan tetangga yang melanggar kapasitas/armada.
4. Pilih tetangga admissible dengan Z minimum, termasuk jika lebih buruk daripada solusi saat ini.
5. Arc berarah yang dihapus dilarang ditambahkan kembali selama lama tabu. Aspiration mengizinkan langkah tabu jika memperbaiki solusi terbaik global.
6. Simpan solusi terbaik, bukan hanya solusi terakhir. Berhenti saat batas iterasi/stagnasi atau tidak ada tetangga admissible; kondisi terakhir dilaporkan, bukan mereset tabu diam-diam.

Bawaan: 200 iterasi maksimum, tenure dasar 7, batas 60 iterasi tanpa perbaikan, 10 ulangan seed 2026–2035. Lama tabu diacak seragam dari max(1, tenure−2) sampai tenure+2, dan seri skor dipecahkan acak. Karena itu ulangan memakai seed berbeda walaupun solusi awal sama. Konfigurasi ini pilihan implementasi awal, **bukan parameter optimal hasil tuning**. Tabu Search tidak menjamin optimum global.

Evaluasi menggunakan cache skor per rute, tetapi angka `evaluasi` menghitung setiap penilaian solusi kandidat (termasuk tabu), ditambah solusi awal. Waktu pencarian mencakup pembangkitan kandidat dan evaluasi, tidak mencakup pembacaan Excel atau pembuatan laporan.

## Menjalankan

Dependensi: Python 3, numpy, pandas, openpyxl, matplotlib; notebook juga membutuhkan Jupyter/ipykernel. Semuanya sudah digunakan proyek induk. File requirements di folder ini hanya mencantumkan kebutuhan eksperimen.

Dari folder mana pun, gunakan path absolut (ganti `python3` dengan interpreter environment Anda jika perlu):

```bash
python3 "/run/media/alfan_ghofari/Data/BARU/KULIAH/7/SC/cila/UTS SC/eksperimen_tabu_search/jalankan_arsip_alfan_tabu_search.py"
```

Uji singkat:

```bash
python3 "/run/media/alfan_ghofari/Data/BARU/KULIAH/7/SC/cila/UTS SC/eksperimen_tabu_search/jalankan_arsip_alfan_tabu_search.py" --ulangan 1 --iterasi 10 --output /tmp/hasil_tabu_singkat
```

Unit test:

```bash
python3 -m unittest discover -s "/run/media/alfan_ghofari/Data/BARU/KULIAH/7/SC/cila/UTS SC/eksperimen_tabu_search/tests" -v
```

Opsi CLI: `--data`, `--output`, `--ulangan`, `--iterasi`, `--tenure`, `--stagnasi`, `--seed`. Pengaturan default data/output selalu mengacu folder skrip, bukan direktori terminal. Menjalankan ulang akan menimpa file hasil pada output yang sama; gunakan `--output` berbeda untuk menyimpan konfigurasi lain.

Notebook `eksperimen_arsip_alfan_tabu_search.ipynb` berisi penjelasan serta menjalankan eksperimen yang sama. Buka dari folder eksperimen atau root proyek. Menjalankan ulang sel eksperimen juga menimpa hasil default.

## Hasil

- `hasil/Hasil_Tabu_Search.xlsx`: konfigurasi dan hash data, semua ulangan, statistik, sebelum–sesudah, rute terbaik, jadwal, pemeriksaan kendala, serta riwayat.
- `hasil/konvergensi.png`: Z terbaik setiap iterasi untuk setiap ulangan.
- `hasil/peta_rute.png`: visualisasi skematis koordinat, bukan peta jalan.
- `hasil/ringkasan.json`: konfigurasi, seed terbaik, rute, dan pengurangan Z terhadap rute awal.

Simpangan baku menggunakan ddof=1; untuk satu ulangan nilainya tidak terdefinisi (NaN/kosong). Hasil sama antar-seed tidak menunjukkan bug: dataset kecil bisa membuat pencarian mencapai solusi yang sama. Waktu berbeda antarperangkat. Eksperimen ini tidak membuktikan keunggulan terhadap algoritma lain maupun skalabilitas pada benchmark besar.


Penataan terbaru: seluruh file arsip kini berada di direktori bersama kode/hasil/tests, dibedakan dengan nama berakhiran `_alfan_tabu_search`. Rujukan folder skenario di atas bersifat historis; lihat manifest penataan untuk lokasi setiap file.
