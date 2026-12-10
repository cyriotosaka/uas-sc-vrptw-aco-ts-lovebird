# Panduan Studi Kasus 2: Distribusi TBS Kelapa Sawit (Yuliza dkk., 2025)

Setelah presentasi, Bu Amalia meminta algoritma diuji juga di studi kasus lain yang lebih besar dan lebih
kompleks dari 13 titik R-FAPDC. Kelompok memilih **Yuliza dkk. (2025), *Optimization of Palm Oil Distribution
Routes Based on Saving Matrix and Genetic Algorithm*, CAUCHY 10(2), 1251–1265.**

| | Studi kasus 1 (Sun dkk., 2022) | Studi kasus 2 (Yuliza dkk., 2025) |
|---|---|---|
| Masalah | VRPTW (kapasitas + jendela waktu + kepuasan) | CVRP muatan sisa (kapasitas truk 10 ton) |
| Titik | 13 pelanggan, 1 instance | 2 blok × 14 TPH = 28 TPH, 6 hari → **12 instance** |
| Fungsi tujuan | Z = C1 + C2 + C3 + (1 − F) | Z = total jarak (km) |
| Acuan Z* | Z terbaik dari semua algoritma | **Optimum eksak** (dihitung `kasus_tbs.optimum`) |
| Pembanding dari paper | GA paper | Saving Matrix dan GA paper |

Kode algoritma **tidak diubah sama sekali**. Kasus TBS dipetakan ke kerangka yang sama: f1 = 0, f2 = 1,
f3 = f4 = 0, dan jendela waktu dibuka lebar, sehingga Z persis sama dengan total jarak. Semua evaluasi tetap
lewat `ev.nilai()`, dengan seed 2026–2055 dan anggaran S1/S2a/S2b yang sama. S3 tidak dipakai karena kasus ini
tidak punya jendela waktu.

## File baru (sudah ada di repo)

| File | Isi |
|---|---|
| `kode/kasus_tbs.py` | Data paper (Tabel 1, 2, 5, 6), 12 instance, optimum eksak, Saving Matrix, `PARAM_TBS` |
| `kode/tuning_tbs.py` | Tuning dengan protokol sama (S1, seed 1–10), di 12 instance, peringkat berdasarkan gap ke optimum |
| `kode/jalankan_tbs.py` | Eksperimen utama: 12 instance × S1/S2a/S2b × 30 seed → `kode/hasil_tbs/hasil_<ALG>.xlsx` |
| `kode/analisis_tbs.py` | Ringkasan, uji Friedman/Wilcoxon, gambar, `data_laporan_tbs.json` |
| `kode/hasil_tbs/` | Semua hasil kasus TBS (terpisah dari `kode/hasil/`, jadi dashboard kasus 1 tidak terganggu) |

## Pembagian tugas

### Okky (ACO) — SELESAI
1. `python tuning_tbs.py ACO`, lalu isi `PARAM_TBS["ACO"]` di `kasus_tbs.py`.
2. `python jalankan_tbs.py OPT SM G0 GA0 ACO ACO-AS ACO-ACS`
3. Laporan bagian ACO, data, model, baseline, dan perbandingan semua algoritma:
   `Laporan_Hasil_UAS_Kasus2_TBS_Bagian_Okky_ACO.docx`.

### Alfan (Tabu Search) — SELESAI
1. `git pull` dulu, lalu dari folder `kode`:
   ```
   python tuning_tbs.py TS
   ```
   Grid-nya sama dengan tuning TS kasus 1 (tenure 3/5/7/10/15, variasi 2). Di baris terakhir output akan muncul
   `PARAM_TBS["TS"] = {...}`. Salin isinya ke dict `PARAM_TBS` di `kode/kasus_tbs.py`.
2. `python jalankan_tbs.py TS` (menimpa hasil TS sementara yang dibuat Okky).
3. `python analisis_tbs.py` (memperbarui tabel perbandingan dan uji statistik).
4. Tulis bagian laporan kasus 2: 2.4 Tinjauan Tabu Search (boleh merujuk kasus 1), 3.5 Implementasi TS
   (cukup jelaskan bahwa kodenya sama dan yang berubah hanya parameter), 4.3 Hasil TS (tuning, S1, S2a, S2b,
   kelebihan/kekurangan), dan **4.5 uji statistik** (Friedman + Wilcoxon sudah dihitung di
   `data_laporan_tbs.json`, kunci `uji`).

Tuning TBS (600 run) memilih **tenure 15, variasi 2**: gap rata-rata 0,012779%, capaian optimum
98,3333%, dan rata-rata 3.147,3167 evaluasi ke solusi terbaik. Tenure 7 seri pada gap dan capaian,
tetapi membutuhkan lebih banyak evaluasi ke solusi terbaik. Parameter kasus 1 tidak diubah.
Eksperimen utama memakai 12 instance × 3 skenario × 30 seed = **1.080 run**.

Untuk mereproduksi dari root repo tanpa mengubah Python sistem:
```bash
python3 -m venv --system-site-packages /tmp/hammerhead-ts-tbs-venv
/tmp/hammerhead-ts-tbs-venv/bin/python -m pip install -r kode/requirements.txt
cd kode
/tmp/hammerhead-ts-tbs-venv/bin/python tuning_tbs.py TS
# Tetapkan PARAM_TBS["TS"] dari peringkat pertama sebelum menjalankan eksperimen.
/tmp/hammerhead-ts-tbs-venv/bin/python jalankan_tbs.py TS
/tmp/hammerhead-ts-tbs-venv/bin/python analisis_tbs.py
/tmp/hammerhead-ts-tbs-venv/bin/python analisis_tabu_search_alfan_kasus_2.py
```

Analisis khusus TS mengaudit kelengkapan tuning/run/seed, anggaran, rute dan riwayat sebelum menulis
`kode/hasil_tbs/laporan_tabu_search_alfan_kasus_2.md` dan
`kode/hasil_tbs/ringkasan_tabu_search_alfan_kasus_2.xlsx`. Bagian Alfan juga terintegrasi ke laporan DOCX
kelompok. Hasil baru memakai Python 3.14.4, **11 proses** (`min(15, cpu_count − 1)` pada 12 CPU).
Waktu dari sesi/perangkat lain bukan benchmark yang langsung sebanding; algoritma ACO/LB tidak
dijalankan ulang. LB tetap memakai parameter kasus 1 sampai dikerjakan penanggung jawabnya.


### Hafidz (Lovebird)
1. `git pull`, lalu `python tuning_tbs.py LB` (memakai `GRID_TUNING` di `lovebird.py`). Salin baris
   `PARAM_TBS["LB"] = {...}` ke `PARAM_TBS` di `kode/kasus_tbs.py`.
2. `python jalankan_tbs.py LB`, lalu `python analisis_tbs.py`.
3. Tulis bagian 2.5, 3.6, 4.4 (hasil Lovebird) dan **4.6 analisis rute** (jumlah truk, muatan per truk, total
   jarak mingguan; gambar `hasil_tbs/gambar/rute_tbs.png`).
4. (Opsional) Tambahkan kasus TBS ke dashboard, misalnya pilihan "Studi kasus" di sidebar yang membaca
   `kode/hasil_tbs/`.

## Aturan supaya adil (sama dengan kasus 1)

- Jangan ubah `kasus_tbs.py` selain baris `PARAM_TBS` milikmu sendiri.
- Tuning hanya pakai seed 1–10 (`tuning_tbs.py`). Eksperimen utama pakai `jalankan_tbs.py` (seed 2026–2055).
- Jalankan saat laptop tidak dipakai untuk pekerjaan berat lain, karena kolom waktu ikut dilaporkan.
- Commit `kode/kasus_tbs.py` (baris PARAM_TBS), `kode/hasil_tbs/hasil_<ALG>.xlsx`, `riwayat_<ALG>.pkl`,
  `tuning_<ALG>.xlsx`, lalu buat PR seperti biasa (lihat PANDUAN_KOLABORASI.md bagian D).

## Kalau error

| Pesan | Penyebab | Solusi |
|---|---|---|
| `ModuleNotFoundError: kasus_tbs` | Belum `git pull` atau tidak di folder `kode` | `git pull`, lalu `cd kode` |
| `No such file: hasil_tbs/optimum.xlsx` | Folder hasil belum ada | `python jalankan_tbs.py OPT` (membuat tabel optimum) |
| Hasil TS/LB di laporan tertulis "parameter studi kasus 1" | `PARAM_TBS` belum diisi | Isi baris `PARAM_TBS`, jalankan ulang `jalankan_tbs.py` |
