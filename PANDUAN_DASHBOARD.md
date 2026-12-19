# Panduan Dashboard UAS (ACO · Tabu Search · Lovebird)

Dashboard ini adalah versi UAS dari dashboard UTS (`app_dashboard.py` di repo `vrptw-ga`). Sekarang mencakup **dua studi kasus** lewat pemilih **Studi kasus** di bagian atas sidebar:
- **Kasus 1 · VRPTW (R-FAPDC, Sun dkk., 2022)**: 13 pelanggan, skenario S1/S2a/S2b/S3, perbandingan ACO, TS, LB, GA0, dan G0.
- **Kasus 2 · CVRP Umum (TBS, Yuliza dkk., 2025)**: model CVRP berkapasitas umum (minimasi total jarak tanpa jendela waktu). Benchmark bawaan 12 instance TBS (kapasitas 10 ton, S1/S2a/S2b, acuan optimum eksak & Saving Matrix), serta mendukung **unggah Excel CVRP kustom** di mode *Simulasi langsung* (kode di `kode/dashboard_cvrp.py`).

## 1. Menjalankan

```powershell
cd kode
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app_dashboard.py
```

Browser akan terbuka di `http://localhost:8501`.

## 2. Dua mode

### Hasil eksperimen (untuk laporan dan presentasi)
Mode ini membaca semua `kode/hasil/hasil_*.xlsx` dan `riwayat_*.pkl`, jadi angkanya **sama persis dengan laporan**. Tidak ada yang dihitung ulang.

| Tab | Isi |
|---|---|
| Ringkasan | Tabel per skenario: Z rata-rata, SD, Z terbaik/terburuk, gap, % capai Z\*, evaluasi ke solusi terbaik, % layak, waktu |
| Sebaran Z | Boxplot dan titik Z dari 30 ulangan per algoritma |
| Konvergensi | Gap rata-rata terhadap Z\* (%) vs jumlah evaluasi (skala log) |
| Antar-skenario | Z rata-rata dan % capai Z\* untuk semua skenario sekaligus |
| Peta rute terbaik | Peta asli Dalian dengan rute **mengikuti jalan** (OpenStreetMap) atau garis lurus, plus tabel rute dan cek kendala |
| Perbandingan rute | Kesimpulan otomatis algoritma terbaik (peringkat per skenario dalam heatmap, terbaik keseluruhan, tercepat, paling andal), lalu solusi terbaik semua algoritma berdampingan (jarak, biaya, C1–C3, kepuasan), label solusi identik (A, B, ...), peta kecil berjajar, dan rata-rata 30 ulangan. Bahan bagian 4.6 |
| Unduh | Excel ringkasan semua skenario dan semua ulangan |

- Z\* dihitung otomatis sebagai Z terkecil dari **semua** algoritma. Kalau TS/LB menemukan Z lebih kecil, semua tabel ikut menyesuaikan.
- Sakelar "Tampilkan varian ACO" (di sidebar, bagian Opsi) menampilkan ACO-AS dan ACO-ACS (bahan pembahasan Okky).

![Ringkasan](docs/screenshots/01_hasil_ringkasan.png)
![Konvergensi](docs/screenshots/03_hasil_konvergensi.png)
![Peta rute jalan asli](docs/screenshots/08_peta_jalan_asli.png)

### Simulasi langsung (demo)
- Mode ini menjalankan algoritma secara langsung dengan kerangka UAS: pilih studi kasus, skenario (dan instance pada Kasus 2), algoritma, jumlah ulangan, dan seed awal.
- Parameter **ACO**, **Tabu Search (Alfan)**, dan **Lovebird (Hafidz)** bisa diubah langsung dari panel expander di sidebar (default otomatis mengikuti `PARAM_TERPILIH` pada Kasus 1 atau `PARAM_TBS` pada Kasus 2).
- Pada Kasus 1, data bisa diganti dengan mengunggah Excel berformat `Data_Paper_Sun2022.xlsx`. Pada Kasus 2, data bisa diganti dengan mengunggah Excel **CVRP umum** (sheet `Parameter`, `Titik`/`Pelanggan`, `Jarak`) lewat tombol unggah & template Excel CVRP di sidebar.
- Hasilnya hanya untuk demo. **Angka laporan tetap dari mode "Hasil eksperimen"** (30 ulangan per instance/skenario).

### Khusus Studi Kasus 2 (TBS)
- Mode **Hasil eksperimen** membaca `kode/hasil_tbs/optimum.xlsx`, `hasil_*.xlsx`, dan `riwayat_*.pkl` dengan 6 tab: **Ringkasan**, **Matriks 12 instance** (heatmap), **Sebaran & konvergensi**, **Rute & muatan truk** (skema graf 2D Classical MDS + batang utilisasi truk 10 ton + tabel rute berlabel `F-P6-P5-P4-P1-F`), **Antar-skenario & paper** (termasuk total jarak mingguan vs Yuliza dkk., 2025), dan **Unduh data**.
- S3 tidak ditampilkan karena model CVRP TBS tidak memiliki jendela waktu.

![Simulasi langsung](docs/screenshots/06_jalankan_perbandingan.png)

### Tampilan dan warna
- Antarmuka memakai palet [colorhunt 131b2b-2f4a63-5b91a3-cfeae0](https://colorhunt.co/palette/131b2b2f4a635b91a3cfeae0): navy `#131B2B` (header, sidebar), slate `#2F4A63`, teal `#5B91A3` (aksen), dan mint `#CFEAE0`.
- Warna grafik tetap per algoritma: ACO `#1A8DB3`, TS `#D9653B`, LB `#5864B5`, GA0 `#B98A10`, dan Greedy abu-abu.
  - Warna ini turunan palet yang saturasinya dinaikkan, supaya garis dan titik tetap bisa dibedakan, termasuk oleh pembaca buta warna (sudah dicek dengan validator palet).
- Tema Streamlit ada di `kode/.streamlit/config.toml`. Gaya tambahan (CSS) ada di awal `app_dashboard.py`.

## 3. Agar TS dan Lovebird muncul di dashboard (Alfan dan Hafidz)

Dashboard **tidak perlu diedit**. Algoritma didaftarkan otomatis oleh `kode/daftar_algoritma.py`:

1. Salin `kode/templat_algoritma.py` menjadi `kode/ts.py` (Alfan) atau `kode/lovebird.py` (Hafidz).
2. Ganti nama fungsinya menjadi **`run_ts`** atau **`run_lb`**, dan label `"XXX"` menjadi `"TS"` atau `"LB"`.
3. Isi `PARAM_TERPILIH = dict(...)` dengan parameter hasil penyetelan.
4. Cek: `python -c "import daftar_algoritma as d; print(list(d.ALGORITMA), d.BELUM_ADA)"`. TS/LB harus muncul di daftar pertama.
   - Mode "Simulasi langsung" bisa memakai algoritmamu.
5. Jalankan `python jalankan_eksperimen.py TS` (atau `LB`). File `hasil/hasil_TS.xlsx` dan `riwayat_TS.pkl` terbentuk.
   - Mode "Hasil eksperimen" otomatis menampilkan algoritmamu di semua tab, dengan warna tetap (TS hijau, LB kuning).
6. Commit `ts.py`/`lovebird.py` dan file hasilnya, lalu push.

Sidebar "Status algoritma" menunjukkan apa yang masih kurang: ⏳ file belum dibuat, atau ✅ tetapi hasil eksperimen belum ada.

## 4. Untuk Hafidz (bagian 4.6: analisis rute dan dashboard)
- Screenshot untuk laporan ada di `docs/screenshots/`. Ambil ulang setelah TS dan LB masuk.
- Tab "Peta rute terbaik" bisa dipakai untuk membandingkan rute ACO/TS/LB: jumlah kendaraan, jarak, dan pelanggan yang dilayani di luar jendela.

## 5. Peta jalan asli

- Rute digambar di atas peta asli Jinzhou, Dalian (lokasi kasus R-FAPDC paper) dan mengikuti jalan OpenStreetMap.
- Geometri jalan untuk semua 182 pasangan titik sudah diambil sekali dari OSRM dan disimpan di `kode/jalan_osm.json`. Dashboard tidak butuh API key, dan rute tetap tampil saat demo tanpa internet; hanya gambar peta dasarnya yang butuh internet.
- Kalau koordinat di Excel diubah, jalankan ulang `python ambil_jalan_osm.py` (±4 menit).
- Kalau Excel yang diunggah koordinatnya berbeda, dashboard otomatis kembali ke garis lurus.
- Ini **hanya visualisasi**: Z dan biaya tetap memakai matriks jarak Tabel 5 paper. Jarak lewat jalan OSM rata-rata ±18% lebih panjang.
- Koordinat depot hanya perkiraan dari Gambar 11 paper, jadi ruas dari/ke depot bisa memutar.
- Kenapa bukan Google Maps? Google tidak menyediakan rute mengemudi di China daratan, butuh API key berbayar, dan petanya bergeser (sistem koordinat GCJ-02).

## 6. Versi web (Vercel)

**URL:** https://uas-sc-vrptw-dashboard.vercel.app

- Python dijalankan di browser lewat [stlite](https://github.com/whitphx/stlite), jadi tidak ada server.
- Pemuatan pertama ±40 detik. Mode "Simulasi langsung" jauh lebih lambat daripada lokal, jadi pakai S2a/S2b atau 1–2 ulangan untuk demo.

**Alur deploy:** otomatis lewat GitHub Actions (`.github/workflows/deploy-dashboard.yml`) setiap ada push/merge ke `main`, setelah `kode/cek_deploy.py` lolos. Detailnya ada di [`PANDUAN_KOLABORASI.md`](PANDUAN_KOLABORASI.md).

- `deploy_vercel/build.mjs` menyalin **semua** `kode/*.py` (termasuk `dashboard_cvrp.py`), `Data_Paper_Sun2022.xlsx`, `jalan_osm.json`, `kode/hasil/hasil_*.xlsx` + `riwayat_*.pkl`, dan `kode/hasil_tbs/optimum.xlsx` + `hasil_*.xlsx` + `riwayat_*.pkl` ke `public/`.
- Akibatnya, `ts.py`, `lovebird.py`, serta hasil Kasus 1 dan Kasus 2 otomatis ikut ke website. Konfigurasi deploy tidak perlu diubah.

**Uji build sebelum push (opsional):**

```powershell
node deploy_vercel/build.mjs          # membuat public/
cd public; python -m http.server 8000 # buka http://localhost:8000
```

**Deploy ulang manual:** tab Actions → **Cek dan deploy dashboard** → **Run workflow**.
