**ARSIP TS MANDIRI — bukan implementasi aktif untuk perbandingan ACO.**

# Spesifikasi eksperimen skenario Tabu Search

Panduan ini menggantikan konfigurasi eksperimen awal berbasis iterasi. Hanya Tabu Search digunakan; tidak ada GA/Greedy. Data masalah dan rute awal tetap data Sun dkk. (2022). Rute awal Tabel 10 bukan algoritma pembanding.

| Konfigurasi | Anggaran evaluasi | Penalti tambahan per kunjungan di luar toleransi |
|---|---:|---:|
| S1 | 40.200 | 0 CNY |
| S2a | 2.000 | 0 CNY |
| S2b | 5.000 | 0 CNY |
| S3 | 40.200 | 1.000 CNY |

Semua konfigurasi memakai 30 seed yang sama: 2026–2055. Total 120 percobaan (30 ulangan × 4 konfigurasi). Solusi awal, neighborhood relocate/swap/2-opt, tenure dasar 7 (acak 5–9), keberangkatan 05.00, serta aturan tidak menunggu mengikuti implementasi UTS. Parameter dapat ditinjau pada sheet Konfigurasi. Tidak ada penghentian karena stagnasi atau batas iterasi.

## Fungsi objektif dan batas waktu

`Z_dasar = C1 + C2 + C3 + (1 - F)`.

`Z = Z_dasar + penalti_per_kunjungan * N_luar`.

C1 biaya tetap, C2 biaya jarak, C3 penalti terlalu awal/terlambat terhadap waktu ideal [e,l], F kepuasan rata-rata. Penalti toleransi ditambahkan di luar C3, sehingga kunjungan di luar toleransi juga tetap mendapat penalti waktu ideal yang relevan.

N_luar menghitung kunjungan dengan waktu tiba < E atau > L. Batas toleransi inklusif: tepat pada E atau L tidak dikenai penalti tambahan, meskipun fungsi kepuasan fuzzy pada titik itu bernilai nol. Penalti 1.000 CNY per kunjungan, bukan per jam atau per rute. Tidak ada perubahan jadwal keberangkatan/aturan menunggu khusus S3.

**S3 disebut skenario jendela waktu tegas secara operasional, tetapi secara matematis merupakan penalti besar, bukan kendala keras.** Pencarian tidak menolak solusi pelanggar, sehingga nol pelanggaran tidak dijamin. Laporan harus menyebutkan jumlah pelanggaran dan tidak mengklaim kepatuhan hard-time-window hanya karena penalti besar.

Kendala keras pada semua konfigurasi: setiap pelanggan tepat sekali, kapasitas, dan batas jumlah kendaraan. Optimasi memakai matriks jarak paper. Koordinat depot hanya perkiraan untuk peta, bukan dasar menghitung jarak.

## Penghitungan anggaran

- Solusi awal = 1 evaluasi.
- Setiap penilaian solusi kandidat = 1 evaluasi, termasuk kandidat tabu dan skor yang menggunakan cache rute.
- Kandidat melanggar kapasitas/armada dibuang sebelum penilaian objektif, tidak dihitung.
- Pembacaan data, evaluasi rute awal untuk laporan, serta audit/evaluasi solusi akhir tidak termasuk anggaran pencarian. Anggaran adalah jumlah penilaian kandidat, bukan seluruh panggilan fungsi pelaporan.
- Batas diperiksa sebelum setiap evaluasi, tidak pernah dilampaui.
- Urutan kandidat diacak dengan seed. Jika anggaran habis di tengah neighborhood, kandidat admissible terbaik yang telah dinilai tetap dipertimbangkan. Ini bisa membuat lintasan setelah iterasi parsial berbeda dari percobaan dengan anggaran lebih panjang.
- Jika tidak ada tetangga admissible sebelum batas habis, pencarian berhenti lebih awal dan alasan aktual dicatat, tanpa mereset tabu diam-diam.
- Riwayat disimpan pada akhir pemindaian neighborhood/iterasi parsial; sumbu grafik adalah evaluasi, bukan iterasi. Posisi perubahan pada grafik menunjukkan saat pemilihan langkah selesai, bukan nomor evaluasi pertama kali kandidat ditemukan.

## Menjalankan

Semua skenario (default):

```bash
python3 "/run/media/alfan_ghofari/Data/BARU/KULIAH/7/SC/cila/UTS SC/eksperimen_tabu_search/jalankan_arsip_alfan_tabu_search.py"
```

Satu skenario/uji singkat:

```bash
python3 "/run/media/alfan_ghofari/Data/BARU/KULIAH/7/SC/cila/UTS SC/eksperimen_tabu_search/jalankan_arsip_alfan_tabu_search.py" --skenario S2a --ulangan 1 --output /tmp/uji_tabu_skenario
```

Opsi: --skenario semua/S1/S2a/S2b/S3, --ulangan, --seed, --tenure, --data, --output. Opsi lama --iterasi/--stagnasi dihapus agar tidak bertentangan dengan desain anggaran. Path bawaan relatif folder skrip, bukan cwd. Menjalankan ulang menimpa hasil pada folder skenario yang sama.

Hasil: hasil/S1, hasil/S2a, hasil/S2b, hasil/S3; masing-masing Excel, JSON, grafik konvergensi dan peta. Ringkasan gabungan: hasil/Ringkasan_Skenario_arsip_gabungan_alfan_tabu_search.xlsx dan .csv. Hasil versi awal disimpan di hasil/arsip_awal agar tidak tertukar.

Notebook eksperimen_arsip_alfan_tabu_search.ipynb menjalankan semua konfigurasi serta menampilkan hasilnya. Buka dari folder eksperimen atau root proyek. Dependensi mengikuti requirements_arsip_alfan_tabu_search.txt. Unit test:

```bash
python3 -m unittest discover -s "/run/media/alfan_ghofari/Data/BARU/KULIAH/7/SC/cila/UTS SC/eksperimen_tabu_search/tests" -v
```

## Interpretasi

Bandingkan S1/S2a/S2b menggunakan Z yang sama. Untuk S3, tampilkan Z_dasar, penalti tambahan, dan jumlah pelanggaran secara terpisah; Z pencarian tidak setara jika penalti berbeda. Laporkan terbaik/rata-rata/simpangan baku sampel (ddof=1), biaya, kepuasan, jarak, kendaraan, evaluasi aktual, serta waktu. Kesamaan skor antar-seed atau anggaran tetap valid. Dataset kecil dan pencarian heuristik tidak membuktikan optimum global ataupun keunggulan atas metode lain. Waktu bergantung perangkat dan mencakup pencarian, bukan ekspor laporan.


Penataan terbaru: seluruh file arsip kini berada di direktori bersama kode/hasil/tests, dibedakan dengan nama berakhiran `_alfan_tabu_search`. Rujukan folder skenario di atas bersifat historis; lihat manifest penataan untuk lokasi setiap file.
