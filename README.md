# UAS Soft Computing — ACO vs Tabu Search vs Lovebird (VRPTW & CVRP)

Perbandingan tiga metaheuristik (**Ant Colony Optimization**, **Tabu Search**, dan **Lovebird Algorithm**) terhadap baseline UTS (**Greedy `G0`** dan **GA `GA0`**) serta baseline paper (**Saving Matrix `SM`**) pada dua studi kasus optimasi rute kendaraan:

1. **Studi Kasus 1 — VRPTW (Sun dkk., 2022):** distribusi produk pertanian segar R-FAPDC, Jinzhou, Dalian (1 depot + 13 pelanggan, kendala kapasitas + jendela waktu + kepuasan fuzzy).
2. **Studi Kasus 2 — CVRP Umum (benchmark TBS, Yuliza dkk., 2025):** pengangkutan muatan sisa TBS kelapa sawit (2 blok × 14 TPH × 6 hari = **12 instance**, kapasitas truk 10 ton, minimasi total jarak tanpa jendela waktu, acuan **optimum eksak**). Di dashboard, mode *Simulasi langsung* Kasus 2 juga mendukung **unggah data CVRP umum kustom (Excel)**.

| Anggota | NRP | Algoritma | Fokus Kontribusi |
|---|---|---|---|
| Okky Priscila Putri | 5026231168 | **Ant Colony Optimization (ACO)** | Model, kerangka eksperimen, ACO (AS/ACS/ACS+2-opt), baseline G0/GA0/SM, dashboard inti, penggabungan laporan |
| Alfan Ghofari Prasanna Firmansyah | 5026231208 | **Tabu Search (TS)** | Implementasi & tuning TS (Kasus 1 & 2), audit & analisis statistik (Friedman/Wilcoxon), modul dashboard Kasus 2 (CVRP umum + unggah Excel) |
| Muhammad Ikhwanul Hafidz | 5026231192 | **Lovebird Algorithm (LB)** | Implementasi & tuning LB (Kasus 1 & 2), analisis rute & dokumentasi dashboard |

> 🌐 **Dashboard online:** https://uas-sc-vrptw-dashboard.vercel.app (Python berjalan di browser via `stlite`; pemuatan pertama ±20–60 detik)
>
> 🖥️ **Dashboard lokal:** `cd kode && streamlit run app_dashboard.py` — lihat [`PANDUAN_DASHBOARD.md`](PANDUAN_DASHBOARD.md)
>
> 📊 **Protokol Kasus 2 (TBS / CVRP):** [`PANDUAN_KASUS_TBS.md`](PANDUAN_KASUS_TBS.md) · **Kolaborasi & Auto-Deploy:** [`PANDUAN_KOLABORASI.md`](PANDUAN_KOLABORASI.md)

---

## Status Pekerjaan

### ✅ Selesai — Studi Kasus 1 (VRPTW R-FAPDC)
- Kerangka eksperimen bersama (`kode/vrptw_core.py`, `kode/uas_core.py`, `kode/jalankan_eksperimen.py`).
- Implementasi, penyetelan parameter (seed 1–10), dan eksperimen utama 30 seed (seed 2026–2055) pada S1, S2a, S2b, dan S3 untuk seluruh algoritma: **ACO**, **TS**, **LB**, **GA0**, **G0** (plus varian `ACO-AS` & `ACO-ACS`).
- Analisis statistik lima algoritma (`kode/statistik_kasus1.py`, `kode/hasil/statistik_kasus1.xlsx`) dan laporan final: **`Laporan_Hasil_UAS_Kasus1_VRPTW_Final.docx`** / **`.pdf`**.

### ✅ Selesai — Studi Kasus 2 (CVRP Umum · Benchmark TBS)
- Model CVRP & 12 instance (`kode/kasus_tbs.py`), optimum eksak Held-Karp (`kode/hasil_tbs/optimum.xlsx`), serta baseline Saving Matrix (`SM`).
- Tuning (`kode/tuning_tbs.py`) dan eksperimen utama 1.080 run per metaheuristik (12 instance × S1/S2a/S2b × 30 seed) untuk **ACO**, **TS**, dan **LB**; seluruh `PARAM_TBS` sudah terisi di `kode/kasus_tbs.py`.
- Analisis gabungan (`kode/analisis_tbs.py`), audit khusus TS (`kode/analisis_tabu_search_alfan_kasus_2.py`, [`laporan_tabu_search_alfan_kasus_2.md`](kode/hasil_tbs/laporan_tabu_search_alfan_kasus_2.md)), dan laporan final: **`Laporan_Hasil_UAS_Kasus2_TBS_Final.docx`** / **`.pdf`**.

### ✅ Selesai — Dashboard Terpadu (Kasus 1 + Kasus 2 CVRP Umum)
- Pemilih **Studi kasus** di sidebar (`Kasus 1 · VRPTW (R-FAPDC)` dan `Kasus 2 · CVRP Umum (TBS)`) melalui `kode/app_dashboard.py` + `kode/dashboard_cvrp.py`.
- Kontrol parameter langsung di mode *Simulasi langsung* untuk **ACO**, **Tabu Search**, dan **Lovebird**.
- Unggah Excel kustom di mode *Simulasi langsung* baik untuk **VRPTW** (Kasus 1) maupun **CVRP umum** (Kasus 2, dilengkapi tombol *Unduh template Excel CVRP*).
- Validasi otomatis (`kode/cek_deploy.py`) dan auto-deploy Vercel (`deploy_vercel/build.mjs`, `.github/workflows/deploy-dashboard.yml`).

---

## Protokol Eksperimen Bersama

| Aspek | Studi Kasus 1 (VRPTW) | Studi Kasus 2 (CVRP · TBS) |
|---|---|---|
| Sumber data | `kode/Data_Paper_Sun2022.xlsx` (13 pelanggan, 1 instance) | `kode/kasus_tbs.py` (2 blok × 14 TPH × 6 hari = 12 instance) |
| Fungsi objektif | `Z = C1 + C2 + C3 + (1 − F)` | `Z = total jarak (km)` (`f1=f3=f4=0, f2=1`, tanpa jendela waktu) |
| Kendala | Kapasitas (`Q = 1,5 t`) + jendela waktu | Kapasitas truk (`Q = 10 t`), muatan sisa harian |
| Acuan `Z*` | Nilai terbaik dari semua algoritma (`1.004,07`) | **Optimum eksak** (`kode/hasil_tbs/optimum.xlsx`) |
| Skenario | **S1** (40.200), **S2a** (2.000), **S2b** (5.000), **S3** (40.200 + penalti 1.000) | **S1** (40.200), **S2a** (2.000), **S2b** (5.000); **S3 tidak berlaku** |
| Seed & ulangan | Tuning seed 1–10 · Utama seed 2026–2055 (30 run/skenario) | Tuning seed 1–10 · Utama seed 2026–2055 (360 run/skenario) |
| Representasi | Permutasi pelanggan + dekode *Split* (`ev.nilai(perm)`) | Kode algoritma **identik** tanpa perubahan |

---

## Ringkasan Hasil

### Studi Kasus 1 — VRPTW (30 ulangan per skenario, `Z* = 1.004,07`)

| Skenario | ACO (`ACS+LS`) | Tabu Search (`TS`) | Lovebird (`LB`) | GA0 (UTS) | Greedy (`G0`) |
|---|---|---|---|---|---|
| **S1** (40.200 eval) | **1.004,07** · 100% (~878 eval) | **1.004,07** · 100% (~2.317 eval) | 1.005,46 · 90,0% | **1.004,07** · 100% (~6.327 eval) | 1.045,31 |
| **S2a** (2.000 eval) | **1.005,26** · 90,0% | 1.007,78 · 53,3% | 1.012,03 · 30,0% | 1.017,78 · 0,0% | 1.045,31 |
| **S2b** (5.000 eval) | **1.004,07** · 100% | 1.004,45 · 96,7% | 1.008,21 · 70,0% | 1.006,23 · 53,3% | 1.045,31 |
| **S3** (jendela tegas) | 1.006,12 · 86,7% (100% layak) | **1.004,07** · 100% (100% layak) | 1.004,91 · 93,3% (100% layak) | 1.004,72 · 93,3% (100% layak) | 2.045,31 (tak layak) |

Parameter terpilih Kasus 1:
- **ACO:** `ACS+LS`, `n_semut=20`, `α=1`, `β=3`, `ρ=0,3`, `q0=0,9`, `ξ=0,1`
- **TS:** `tenure=10`, `variasi=2`
- **LB:** `population=50`, `max_loop=10`, `elite=2`, `p_neighborhood=0,9`, 5 operator (`swap_two`, `flip`, `interchange`, `slide`, `guided_swap`)

### Studi Kasus 2 — CVRP TBS (360 run/skenario, gap terhadap optimum eksak)

| Skenario | ACO | Tabu Search (`TS`) | Lovebird (`LB`) | GA0 (UTS) | Greedy (`G0`) | Saving Matrix (`SM`) |
|---|---|---|---|---|---|---|
| **S1** (40.200 eval) | **0,0000%** · 100,00% opt | 0,0085% · 98,89% opt | 0,0021% · 96,39% opt | 0,0018% · 97,50% opt | 4,9894% · 0% | 7,7396% · 25% |
| **S2a** (2.000 eval) | **0,0020%** · 96,39% opt | 0,6623% · 65,56% opt | 0,3129% · 58,33% opt | 0,0815% · 55,56% opt | 4,9894% · 0% | 7,7396% · 25% |
| **S2b** (5.000 eval) | **0,0005%** · 98,33% opt | 0,3049% · 79,44% opt | 0,0539% · 74,72% opt | 0,0054% · 94,44% opt | 4,9894% · 0% | 7,7396% · 25% |

Parameter terpilih Kasus 2 (`PARAM_TBS` di `kode/kasus_tbs.py`):
- **ACO:** `ACS+LS`, `n_semut=30`, `β=3`, `ρ=0,3`, `q0=0,5`
- **TS:** `tenure=15`, `variasi=2`
- **LB:** `population=40`, `max_loop=20`, `elite=2`, `p_neighborhood=0,9`, 4 operator (`swap_two`, `flip`, `interchange`, `slide`)

> Catatan waktu komputasi: eksperimen masing-masing anggota dijalankan pada sesi/perangkat berbeda (misalnya TS Kasus 2 pada Python 3.14.4 dengan 11 proses), sehingga perbandingan efisiensi utama mengacu pada **jumlah evaluasi fungsi objektif**, bukan waktu detik mentah.

---

## Struktur Folder

```text
uas-sc-vrptw-aco-ts-lovebird/
├── README.md                                  ← ringkasan proyek dan hasil (berkas ini)
├── PANDUAN_DASHBOARD.md                       ← panduan dashboard Kasus 1 & Kasus 2 (CVRP umum)
├── PANDUAN_KASUS_TBS.md                       ← panduan eksperimen Kasus 2 (TBS)
├── PANDUAN_KOLABORASI.md                      ← alur Git, PR, dan auto-deploy Vercel
├── Laporan_Hasil_UAS_Kasus1_VRPTW_Final.docx/.pdf
├── Laporan_Hasil_UAS_Kasus2_TBS_Final.docx/.pdf
├── vercel.json
├── deploy_vercel/                             ← build.mjs & index.html (stlite WebAssembly)
├── .github/workflows/deploy-dashboard.yml     ← CI cek_deploy.py + auto-deploy Vercel
├── docs/screenshots/                          ← tangkapan layar dashboard
└── kode/
    ├── vrptw_core.py                          ← model VRPTW Sun dkk. (2022), G0, GA0
    ├── uas_core.py                            ← skenario, dekode Split, Evaluator, hasil_standar
    ├── kasus_tbs.py                           ← 12 instance CVRP TBS, optimum eksak, Saving Matrix, PARAM_TBS
    ├── aco.py                                 ← ACO (Okky)
    ├── ts.py & algoritma_alfan_tabu_search.py ← Tabu Search (Alfan)
    ├── lovebird.py                            ← Lovebird Algorithm (Hafidz)
    ├── daftar_algoritma.py                    ← registry bersama untuk runner & dashboard
    ├── app_dashboard.py                       ← dashboard Streamlit utama (toggle Kasus 1 & Kasus 2)
    ├── dashboard_cvrp.py                      ← modul dashboard Kasus 2 (CVRP umum, benchmark TBS, unggah Excel)
    ├── cek_deploy.py                          ← pengecekan sintaks, import web, format hasil, & AppTest
    ├── jalankan_eksperimen.py / jalankan_tbs.py
    ├── tuning_aco.py / tuning_alfan_tabu_search.py / tuning_umum.py / tuning_tbs.py
    ├── statistik_kasus1.py / analisis_tbs.py / analisis_tabu_search_alfan_kasus_2.py
    ├── Data_Paper_Sun2022.xlsx & jalan_osm.json
    ├── requirements.txt
    ├── hasil/                                 ← hasil Kasus 1 (hasil_*.xlsx, riwayat_*.pkl, statistik, gambar)
    └── hasil_tbs/                             ← hasil Kasus 2 (optimum.xlsx, hasil_*.xlsx, riwayat_*.pkl, laporan, gambar)
```

---

## Cara Menjalankan

### 1. Dashboard Lokal (Streamlit)
```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -r kode/requirements.txt
cd kode
streamlit run app_dashboard.py
```

### 2. Uji Pradeploy & Preview Versi Web (`stlite` / Vercel)
```bash
python kode/cek_deploy.py          # validasi sintaks, import web, hasil Kasus 1 & 2, dan AppTest
node deploy_vercel/build.mjs       # bangun folder public/
python3 -m http.server 8000 -d public
```

### 3. Reproduksi Eksperimen
```bash
cd kode
# Kasus 1 (VRPTW)
python jalankan_eksperimen.py G0 GA0 ACO TS LB
python statistik_kasus1.py

# Kasus 2 (CVRP TBS)
python jalankan_tbs.py OPT SM G0 GA0 ACO TS LB
python analisis_tbs.py
python analisis_tabu_search_alfan_kasus_2.py
```

---

## Alur Kerja Git & Auto-Deploy

1. `git pull origin main` sebelum mulai bekerja.
2. Buat branch sendiri (mis. `alfan-dashboard-cvrp`), pastikan `python kode/cek_deploy.py` berakhir dengan **`SEMUA AMAN. Boleh push.`**
3. Push ke branch dan buat Pull Request ke `main`. Setelah cek GitHub Actions hijau ✅ dan PR di-merge, dashboard otomatis ter-deploy ke **`https://uas-sc-vrptw-dashboard.vercel.app`**.
