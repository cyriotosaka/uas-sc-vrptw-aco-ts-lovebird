# UAS Soft Computing — ACO vs Tabu Search vs Lovebird untuk VRPTW R-FAPDC

Perbandingan tiga metaheuristik untuk optimasi rute distribusi produk pertanian segar dengan jendela waktu (VRPTW), memakai data asli **Sun dkk. (2022)**: 1 depot dan 13 titik distribusi. Proyek ini melanjutkan tugas UTS (Greedy vs GA, repo `vrptw-ga`).

| Anggota | NRP | Algoritma | Tugas bersama |
|---|---|---|---|
| Okky Priscila Putri | 5026231168 | **Ant Colony Optimization (ACO)** | Pendahuluan, data dan model, rancangan eksperimen, baseline G0/GA0, kesimpulan, penggabungan laporan |
| Alfan Ghofari Prasanna Firmansyah | 5026231208 | **Tabu Search (TS)** | Perbandingan 5 algoritma: uji Friedman dan Wilcoxon, peringkat, boxplot |
| Muhammad Ikhwanul Hafidz | 5026231192 | **Lovebird Algorithm (LB)** | Dashboard Streamlit dan analisis/perbandingan peta rute |

> 🌐 **Dashboard online:** https://uas-sc-vrptw-dashboard.vercel.app (Python berjalan di browser; pemuatan pertama ±40 detik)
>
> 🤝 **Alfan dan Hafidz, mulai dari sini:** [`PANDUAN_KOLABORASI.md`](PANDUAN_KOLABORASI.md) (setup, cara push, auto-deploy, solusi error)
>
> 🖥️ **Dashboard lokal:** `cd kode && streamlit run app_dashboard.py`. Panduan lengkap ada di [`PANDUAN_DASHBOARD.md`](PANDUAN_DASHBOARD.md).

---

## Status pekerjaan

### ✅ Sudah selesai (Okky)
- Kerangka eksperimen bersama: `kode/uas_core.py` dan `kode/jalankan_eksperimen.py`.
- Implementasi ACO (`kode/aco.py`) dengan varian AS, ACS, dan ACS + 2-opt.
- Penyetelan parameter ACO: 45 konfigurasi × 10 seed di S1 (`kode/hasil/tuning_aco.xlsx`).
- Eksperimen utama G0, GA0, dan ACO (+ varian AS/ACS sebagai pembanding) di S1, S2a, S2b, S3 × 30 seed.
- Dashboard Streamlit UAS (`kode/app_dashboard.py`). TS/LB tampil otomatis begitu filenya ada ([panduan](PANDUAN_DASHBOARD.md)).
- Laporan bagian Okky: **`Laporan_Hasil_UAS_Bagian_Okky_ACO.docx`**. Bagian anggota lain ditandai kotak abu-abu `[Bagian Alfan: ...]` dan `[Bagian Hafidz: ...]`.

### ⏳ Belum (dilanjutkan)
**Alfan (TS)**
- [ ] Buat `kode/ts.py` dari `kode/templat_algoritma.py`.
- [ ] Setel parameter di S1 dengan seed 1–10 (contoh: lihat `kode/tuning_aco.py`).
- [ ] Beri nama fungsi `run_ts` dan isi `PARAM_TERPILIH` (otomatis terdaftar lewat `daftar_algoritma.py`), lalu jalankan `python jalankan_eksperimen.py TS`.
- [ ] Isi laporan: 2.3, 3.5, 4.3, 3.3 (uji statistik), dan 4.5 (perbandingan 5 algoritma).

**Hafidz (Lovebird)**
- [ ] Buat `kode/lovebird.py` dari `kode/templat_algoritma.py`.
- [ ] Setel parameter di S1 dengan seed 1–10.
- [ ] Beri nama fungsi `run_lb` dan isi `PARAM_TERPILIH` (otomatis terdaftar), lalu jalankan `python jalankan_eksperimen.py LB`.
- [ ] Isi laporan: 2.4, 3.6, 4.4, dan 4.6 (analisis rute dan dashboard; screenshot di `docs/screenshots/`).

**Bersama (setelah TS dan LB selesai)**
- [ ] Jalankan ulang **semua algoritma di satu laptop yang sama** supaya waktu komputasi sebanding.
- [ ] Perbarui Z\* (Z terbaik yang diketahui) bila TS/LB menemukan Z < 1.004,07.
- [ ] Kesimpulan dan rekomendasi akhir (Bab 5), lalu presentasi.

---

## Kesepakatan eksperimen (WAJIB sama untuk semua algoritma)

| Hal | Nilai |
|---|---|
| Data | `kode/Data_Paper_Sun2022.xlsx` (tidak boleh diubah) |
| Fungsi objektif | `Z = C1 + C2 + C3 + (1 − F)` dari `vrptw_core.py` UTS (tidak boleh diubah) |
| Representasi | Permutasi 13 pelanggan → dipecah jadi rute dengan **dekode split** (`ev.nilai(perm)`) |
| Skenario | **S1** 40.200 evaluasi · **S2a** 2.000 · **S2b** 5.000 · **S3** 40.200 + penalti 1.000 per kunjungan di luar (E, L) |
| Seed eksperimen utama | 2026–2055 (`uc.SEEDS`), 30 ulangan |
| Seed penyetelan | 1–10 (jangan pakai seed eksperimen utama) |
| 1 evaluasi | 1 kali menilai 1 solusi lengkap, **termasuk tetangga pada local search**. Wajib lewat `ev.nilai()` |
| Output | `uc.hasil_standar(...)` → `kode/hasil/hasil_<ALG>.xlsx` (kolom seragam) |

Kolom output: `algoritma, konfigurasi, skenario, seed, Z, Z_model, biaya, C1, C2, C3, kendaraan, jarak, muatan, kepuasan, luar_jendela_optimal, pelanggaran_toleransi, n_evals, waktu, iter_terbaik, eval_terbaik, rute`.

---

## Hasil sementara (ACO vs baseline, 30 ulangan)

Z\* = 1.004,07 di semua skenario. "Capai Z\*" = persentase ulangan yang mencapai Z\*.

| Skenario | ACO (ACS + 2-opt) | GA0 (GA UTS) | G0 (Greedy UTS) |
|---|---|---|---|
| S1 | Z 1.004,07 · 100% · ~878 evaluasi ke solusi terbaik | Z 1.004,07 · 100% · ~6.327 evaluasi | 1.045,31 |
| S2a (2.000) | rata-rata 1.005,26 · 90% | rata-rata 1.017,78 · 0% | 1.045,31 |
| S2b (5.000) | 1.004,07 · 100% | rata-rata 1.006,23 · 53,3% | 1.045,31 |
| S3 | rata-rata 1.006,12 · 86,7% · semua layak | rata-rata 1.004,72 · 93,3% · semua layak | 2.045,31 (1 pelanggaran) |

Parameter ACO terpilih: ACS + 2-opt, 20 semut, α = 1, β = 3, ρ = 0,3, q0 = 0,9, ξ = 0,1.

**Temuan penting:**
- Tanpa local search 2-opt, ACO sering terjebak: hanya 41–49% ulangan uji pendahuluan yang mencapai Z\*.
- Di S3, q0 = 0,9 terlalu eksploitatif. Dengan q0 = 0,5, ACO mencapai 100% (`kode/uji_s3.py`).
- Solusi terbaik (5 kendaraan): `0-1-2-8-0 | 0-13-12-11-0 | 0-5-4-7-0 | 0-10-0 | 0-3-6-9-0`, total biaya 1.003,83 CNY.

---

## Struktur folder

```
UAS SC/
├── README.md                                    ← file ini (konteks dan status)
├── PANDUAN_DASHBOARD.md                         ← cara pakai dashboard dan menambahkan TS/LB
├── docs/screenshots/                            ← screenshot dashboard
├── Proposal_UAS_Soft_Computing_ACO_TS_Lovebird.docx   ← proposal final
├── Proposal_UAS_Soft_Computing_Greedy_GA_Modifikasi.docx  ← proposal versi lama (arsip)
├── Laporan_Hasil_UAS_Bagian_Okky_ACO.docx       ← draf laporan (isi bagianmu di sini)
└── kode/
    ├── vrptw_core.py          model, Z, greedy, GA (dari UTS, JANGAN diubah)
    ├── uas_core.py            skenario, dekode split, Evaluator, hasil_standar, G0, GA0
    ├── aco.py                 ACO (Okky)
    ├── templat_algoritma.py   templat untuk ts.py dan lovebird.py
    ├── tuning_aco.py          contoh penyetelan parameter (paralel)
    ├── daftar_algoritma.py    daftar algoritma (TS/LB terdaftar otomatis)
    ├── app_dashboard.py       dashboard Streamlit
    ├── jalankan_eksperimen.py eksperimen bersama S1/S2a/S2b/S3 × 30 seed
    ├── uji_s3.py              analisis tambahan ACO di S3
    ├── analisis_okky.py       tabel dan gambar bagian ACO
    ├── tuning_umum.py         penyetelan TS/LB dengan protokol yang sama dengan ACO
    ├── analisis_algoritma.py  tabel dan gambar laporan untuk TS/LB (format sama dengan ACO)
    ├── cek_deploy.py          pengecekan sebelum push (dijalankan juga oleh GitHub)
    ├── Data_Paper_Sun2022.xlsx
    ├── requirements.txt
    └── hasil/                 hasil_<ALG>.xlsx, riwayat_<ALG>.pkl (kurva konvergensi), gambar/
```

## Cara menjalankan

Untuk dashboard, lihat [`PANDUAN_DASHBOARD.md`](PANDUAN_DASHBOARD.md).

```bash
cd kode
pip install -r requirements.txt
python templat_algoritma.py                  # uji cepat templat (S2a, 1 seed)
python jalankan_eksperimen.py G0 GA0 ACO     # ±1–2 menit (paralel 15 proses)
python jalankan_eksperimen.py TS LB          # setelah ts.py dan lovebird.py dibuat
python analisis_okky.py                      # tabel dan gambar ACO
```

`jalankan_eksperimen.py` memakai `multiprocessing.Pool(15)`. Ubah angkanya sesuai jumlah core laptopmu.

## Alur kerja Git

Langkah lengkap ada di [`PANDUAN_KOLABORASI.md`](PANDUAN_KOLABORASI.md). Ringkasnya:
1. `git pull` sebelum mulai kerja.
2. Kerjakan di branch sendiri: `git checkout -b alfan-ts` atau `git checkout -b hafidz-lovebird`.
3. Commit kode dan `kode/hasil/hasil_<ALG>.xlsx`, push, lalu buat Pull Request ke `main`.
4. **Laporan .docx tidak bisa di-merge otomatis.** Kirim isi bagianmu ke Okky (atau edit bergantian dan beri tahu di grup) supaya tidak bentrok.

## Studi kasus 2: TBS kelapa sawit (Yuliza dkk., 2025)

Uji ulang ACO, TS, dan Lovebird pada 12 instance CVRP (2 blok × 14 TPH × 6 hari) dengan acuan optimum eksak. Pembagian tugas dan cara menjalankan: [PANDUAN_KASUS_TBS.md](PANDUAN_KASUS_TBS.md). Script: `kode/kasus_tbs.py`, `tuning_tbs.py`, `jalankan_tbs.py`, `analisis_tbs.py`; hasil di `kode/hasil_tbs/`.

Bagian Alfan/TS kasus TBS selesai: tuning 600 run memilih tenure 15, variasi 2; eksperimen utama
1.080 run dan audit rute/riwayat tersedia pada
[`laporan_tabu_search_alfan_kasus_2.md`](kode/hasil_tbs/laporan_tabu_search_alfan_kasus_2.md).
Reproduksi dan batas perbandingan runtime dijelaskan di panduan TBS. Laporan Word kelompok telah
diperbarui untuk hasil TS; bagian Lovebird tetap menunggu penanggung jawabnya.
