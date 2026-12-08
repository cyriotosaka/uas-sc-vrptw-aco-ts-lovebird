# Panduan Kolaborasi dan Auto-Deploy Dashboard

| | |
|---|---|
| **Repository** | https://github.com/cyriotosaka/uas-sc-vrptw-aco-ts-lovebird |
| **Website dashboard** | https://uas-sc-vrptw-dashboard.vercel.app |
| **Status deploy** | https://github.com/cyriotosaka/uas-sc-vrptw-aco-ts-lovebird/actions |

## Cara kerja auto-deploy

```
Alfan/Hafidz push ke branch sendiri
        │
        ▼
Buat Pull Request (PR) ke main  ──►  GitHub menjalankan cek_deploy.py (±2 menit)
        │                                 ├── ✅ hijau : aman untuk di-merge
        │                                 └── ❌ merah : ada error, perbaiki dulu (website tidak tersentuh)
        ▼
Merge PR ke main  ──►  cek_deploy.py dijalankan lagi  ──►  deploy ke Vercel (±1–2 menit)
                                                            └── website otomatis ter-update
```

- Pengecekan (`kode/cek_deploy.py`) memastikan:
  - semua file `.py` valid;
  - `ts.py`/`lovebird.py` tidak memakai library yang membuat website error;
  - algoritma terdaftar dan bisa dijalankan;
  - file hasil lengkap;
  - dashboard tampil tanpa error di kedua mode.
- **Kalau pengecekan gagal, website tidak berubah.** Website tetap menampilkan versi terakhir yang benar, jadi tidak akan pernah rusak di depan dosen.

---

## A. Untuk Okky: setup sekali saja (±5 menit)

### A1. Buat token Vercel
1. Buka https://vercel.com/account/tokens (login dengan akun Vercel `priscilaput`).
2. Klik **Create Token**.
   - **Token Name**: `github-actions-uas-sc`
   - **Scope**: pilih tim **Cyro**
   - **Expiration**: pilih **180 days** (cukup sampai akhir semester)
3. Klik **Create**, lalu **salin tokennya sekarang**. Token hanya ditampilkan sekali.

### A2. Simpan token di GitHub
1. Buka https://github.com/cyriotosaka/uas-sc-vrptw-aco-ts-lovebird/settings/secrets/actions
2. Klik **New repository secret**.
   - **Name**: `VERCEL_TOKEN` (huruf besar semua, persis seperti ini)
   - **Secret**: tempel token dari langkah A1
3. Klik **Add secret**.

> Token ini rahasia. Jangan ditempel di chat, di kode, atau di file mana pun. Cukup di halaman secret GitHub.
> Kalau token bocor, hapus di https://vercel.com/account/tokens, lalu buat yang baru.

### A3. Tes auto-deploy
1. Buka https://github.com/cyriotosaka/uas-sc-vrptw-aco-ts-lovebird/actions
2. Klik workflow **Cek dan deploy dashboard** → **Run workflow** → **Run workflow**.
3. Tunggu ±3 menit sampai kedua langkah (**Cek kode dan dashboard** dan **Deploy ke Vercel**) bertanda ✅.

### A4. Undang Alfan dan Hafidz
1. Buka https://github.com/cyriotosaka/uas-sc-vrptw-aco-ts-lovebird/settings/access
2. Klik **Add people**, ketik username GitHub Alfan, pilih role **Write**, lalu kirim. Ulangi untuk Hafidz.
3. Minta mereka menerima undangan lewat email atau https://github.com/notifications.

### A5. Tugas Okky setiap ada PR
1. Buka PR-nya di tab **Pull requests**.
2. Pastikan di bagian bawah ada **All checks have passed** ✅.
3. Klik **Merge pull request** → **Confirm merge**.
4. Website ter-update otomatis dalam ±3 menit. Kalau mau, Alfan/Hafidz juga boleh merge PR-nya sendiri, asalkan centangnya hijau.

---

## B. Untuk Alfan dan Hafidz: persiapan sekali saja

### B1. Pasang aplikasi (lewati yang sudah ada)
| Aplikasi | Unduh | Catatan |
|---|---|---|
| Git | https://git-scm.com/download/win | Next terus saja (pengaturan bawaan) |
| Python 3.11 | https://www.python.org/downloads/release/python-3119/ | **Centang "Add python.exe to PATH"** di layar pertama |
| VS Code (opsional) | https://code.visualstudio.com | Untuk mengedit kode |

Cek di **PowerShell** (tutup dan buka ulang PowerShell setelah instal):
```powershell
git --version
python --version      # harus 3.11.x atau 3.12.x
```

### B2. Atur identitas Git (sekali saja)
```powershell
git config --global user.name  "Nama Kamu"
git config --global user.email "email-yang-dipakai-di-github@contoh.com"
```

### B3. Terima undangan repo
Buka email dari GitHub atau https://github.com/notifications, lalu klik **Accept invitation**. Tanpa ini, push akan ditolak (`Permission denied` / `403`).

### B4. Clone repo dan pasang library
```powershell
cd $HOME\Documents
git clone https://github.com/cyriotosaka/uas-sc-vrptw-aco-ts-lovebird.git
cd uas-sc-vrptw-aco-ts-lovebird\kode
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```
- Saat pertama kali `git clone`/`git push`, akan muncul jendela login GitHub. Pilih **Sign in with your browser**.
- Setelah aktivasi berhasil, baris PowerShell diawali `(.venv)`.
- **Setiap kali membuka PowerShell baru**, aktifkan lagi dengan:
  ```powershell
  cd $HOME\Documents\uas-sc-vrptw-aco-ts-lovebird\kode
  Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
  .\.venv\Scripts\Activate.ps1
  ```

### B5. Pastikan semuanya jalan
```powershell
python cek_deploy.py               # harus berakhir dengan: SEMUA AMAN. Boleh push.
streamlit run app_dashboard.py     # dashboard terbuka di browser; Ctrl+C untuk berhenti
```

### B6. Buat branch kerja sendiri (sekali saja)
```powershell
git switch -c alfan-ts             # Alfan
git switch -c hafidz-lovebird      # Hafidz
```
Semua pekerjaan dilakukan di branch ini, **bukan langsung di `main`**.

---

## C. Membuat algoritma kamu

Semua perintah dijalankan dari folder `kode` dengan `(.venv)` aktif.

### C1. Buat file algoritma dari templat
```powershell
copy templat_algoritma.py ts.py          # Alfan
copy templat_algoritma.py lovebird.py    # Hafidz
```
Lalu edit filenya:

| Bagian | Alfan (`ts.py`) | Hafidz (`lovebird.py`) |
|---|---|---|
| Nama fungsi `run_xxx` | `run_ts` | `run_lb` |
| Label `"XXX"` di `uc.hasil_standar(...)` | `"TS"` | `"LB"` |
| `PARAM_TERPILIH = dict(...)` | parameter hasil penyetelan | parameter hasil penyetelan |

**Aturan wajib** (kalau dilanggar, `cek_deploy.py` gagal):
1. Setiap menilai solusi **harus** lewat `ev.nilai(perm)`, termasuk tetangga di local search. Jangan menghitung Z sendiri.
2. Tangkap `uc.AnggaranHabis` lalu kembalikan solusi terbaik, seperti di templat.
3. Fungsi mengembalikan `uc.hasil_standar(...)`, seperti di templat.
4. Di `ts.py`/`lovebird.py` **hanya boleh** import: `numpy`, `pandas`, `random`, `math`, `time`, library bawaan Python lainnya, dan file `.py` lain di folder `kode`.
   - **Dilarang**: `multiprocessing`, `matplotlib`, `scipy`, `sklearn`, `threading`, `subprocess`, karena website menjalankan Python di browser.
   - Untuk penyetelan paralel atau grafik, buat file terpisah (misalnya `tuning_ts.py`, contohnya `tuning_aco.py`).
5. **Jangan mengubah** `vrptw_core.py`, `uas_core.py`, `Data_Paper_Sun2022.xlsx`, `daftar_algoritma.py`, `app_dashboard.py`, `.github/`, `deploy_vercel/`, dan `vercel.json`. Kalau perlu diubah, bilang ke Okky dulu.

### C1b. Setel parameter (protokol sama dengan ACO)
1. Di `ts.py`/`lovebird.py`, buat `GRID_TUNING`, yaitu daftar konfigurasi yang mau dicoba. Contoh:
   ```python
   GRID_TUNING = [dict(panjang_tabu=t, n_tetangga=n) for t in (5, 10, 15) for n in (20, 50, 100)]
   ```
   Usahakan **minimal 9 konfigurasi** dan mencakup parameter utama algoritmamu. ACO memakai 45 konfigurasi.
2. Jalankan:
   ```powershell
   python tuning_umum.py TS      # atau LB
   ```
   - Penyetelan selalu di **S1, seed 1–10**, dengan peringkat: Z rata-rata terkecil → % capai Z* terbesar → evaluasi ke solusi terbaik terkecil. Sama persis dengan ACO.
   - **Jangan** menyetel dengan seed 2026–2055. Seed itu khusus eksperimen utama, supaya tidak curang.
3. Salin konfigurasi peringkat 1 yang dicetak di layar ke `PARAM_TERPILIH`.
4. Commit juga `hasil/tuning_TS.xlsx` (atau `tuning_LB.xlsx`).

### C2. Cek cepat
```powershell
python -c "import daftar_algoritma as d; print(list(d.ALGORITMA), d.BELUM_ADA)"
```
`TS` (atau `LB`) harus muncul di daftar pertama, dan tidak ada di `BELUM_ADA`.

### C3. Jalankan eksperimen utama (30 seed × 4 skenario, setelah PARAM_TERPILIH terisi)
```powershell
python jalankan_eksperimen.py TS     # Alfan
python jalankan_eksperimen.py LB     # Hafidz
```
- Hasilnya `hasil\hasil_TS.xlsx` + `hasil\riwayat_TS.pkl` (atau `_LB`). **Kedua file wajib di-commit.**
- Script ini memakai 15 proses paralel. Kalau laptopmu lebih kecil, ubah `Pool(15)` di `jalankan_eksperimen.py` **di laptopmu saja**, lalu kembalikan sebelum commit (`git restore jalankan_eksperimen.py`).

### C4. Cek sebelum push (WAJIB)
```powershell
python cek_deploy.py
```
- Harus berakhir dengan **SEMUA AMAN. Boleh push.**
- Kalau ada `[GAGAL]`, baca pesan di bawahnya, perbaiki, lalu ulangi. Ini pengecekan yang sama persis dengan yang dijalankan GitHub.

Lihat juga hasilnya di dashboard: `streamlit run app_dashboard.py`. TS/LB harus muncul di semua tab.

---

## D. Mengirim pekerjaan (setiap kali ada update)

### D1. Ambil update terbaru dari `main` dulu
```powershell
git switch main
git pull
git switch alfan-ts          # atau hafidz-lovebird
git merge main
```

### D2. Commit file kamu saja
```powershell
git status                                   # lihat file apa saja yang berubah
git add ts.py hasil/hasil_TS.xlsx hasil/riwayat_TS.pkl hasil/tuning_TS.xlsx hasil/ringkasan_TS.xlsx hasil/gambar/*_TS.png          # Alfan
git add lovebird.py hasil/hasil_LB.xlsx hasil/riwayat_LB.pkl hasil/tuning_LB.xlsx hasil/ringkasan_LB.xlsx hasil/gambar/*_LB.png  # Hafidz
git commit -m "TS: implementasi dan hasil 30 seed"
```
- Tambahkan juga script penyetelanmu (misalnya `tuning_ts.py`) dan hasil penyetelan bila ada.
- **Jangan** pakai `git add .` kalau `git status` menunjukkan file lain yang tidak sengaja berubah. Kembalikan file itu dengan `git restore nama_file`.

### D3. Push ke branch kamu
```powershell
git push -u origin alfan-ts          # pertama kali
git push                             # berikutnya cukup ini
```

### D4. Buat Pull Request
1. Buka https://github.com/cyriotosaka/uas-sc-vrptw-aco-ts-lovebird
2. Klik tombol kuning **Compare & pull request** (atau tab **Pull requests** → **New pull request**, base `main` ← compare `alfan-ts`).
3. Isi judul, misalnya "Tabu Search: implementasi dan hasil 30 seed", lalu klik **Create pull request**.
4. Tunggu ±2–3 menit sampai pengecekan selesai:
   - ✅ **All checks have passed** → klik **Merge pull request** → **Confirm merge** (atau minta Okky).
   - ❌ **Some checks were not successful** → klik **Details**, baca pesan `[GAGAL]`, perbaiki di laptop, lalu commit + `git push` lagi. PR otomatis dicek ulang.

### D5. Pastikan website ter-update
1. Buka tab **Actions**. Workflow untuk commit merge-mu harus ✅ di kedua langkah.
2. Buka https://uas-sc-vrptw-dashboard.vercel.app dan tekan **Ctrl+F5**. Di sidebar, status algoritmamu berubah jadi **siap**, dan TS/LB muncul di semua tab.

---

## E. Supaya hasil dan laporanmu setara dengan bagian ACO (Okky)

### E1. Protokol eksperimen (WAJIB sama)
| Hal | Nilai | Dijamin oleh |
|---|---|---|
| Data dan fungsi objektif | `Data_Paper_Sun2022.xlsx`, Z = C1 + C2 + C3 + (1 − F) | `vrptw_core.py` (jangan diubah) |
| Representasi solusi | Permutasi 13 pelanggan → dekode split | `ev.nilai(perm)` |
| Anggaran | S1 40.200 · S2a 2.000 · S2b 5.000 · S3 40.200 + penalti 1.000 | `uas_core.py`, dicek `cek_deploy.py` |
| 1 evaluasi | 1 solusi lengkap dinilai, **termasuk tetangga** | `ev.nilai()`, dicek `cek_deploy.py` |
| Penyetelan | S1, seed 1–10, kriteria peringkat yang sama | `tuning_umum.py` |
| Eksperimen utama | 30 ulangan, seed 2026–2055, 4 skenario | `jalankan_eksperimen.py`, dicek `cek_deploy.py` |
| Z* | Z terkecil dari **semua** algoritma | dashboard dan `analisis_algoritma.py` |
| Waktu komputasi | Final run semua algoritma di **satu laptop** (Okky) | Bersama, setelah TS dan LB selesai |

### E2. Tabel dan gambar laporan
Jalankan setelah `hasil_TS.xlsx`/`hasil_LB.xlsx` jadi:
```powershell
python analisis_algoritma.py TS      # atau LB
```
Format, gaya, dan ukurannya sama dengan bagian ACO. Contohnya bisa dibandingkan dengan `python analisis_algoritma.py ACO`.

| Keluaran | Padanan di laporan ACO | Isi di laporanmu |
|---|---|---|
| `ringkasan_TS.xlsx` sheet `Tuning_top10` | Tabel 8 | Hasil penyetelan |
| sheet `S1` | Tabel 11 | Hasil S1 |
| `gambar/konvergensi_S1_TS.png` | Gambar 2 | Kurva konvergensi S1 |
| `gambar/rute_TS_S1.png` | Gambar 3 | Rute terbaik S1 |
| sheet `Rute_S1`, `Kendala_S1` | Tabel 12, 13 | Rincian rute dan cek kendala |
| sheet `S2a`, `S2b` | Tabel 14, 15 | Hasil S2 |
| `gambar/sebaran_S2_TS.png` | Gambar 4 | Sebaran Z S2a dan S2b |
| sheet `S3` | Tabel 16 | Hasil S3 |

Kalau mau membandingkan varian algoritmamu (misalnya TS tanpa kriteria aspirasi, seperti ACO-AS/ACO-ACS di bagian ACO):
- daftarkan varian bernama `TS-nama` di `jalankan_eksperimen.py` **di laptopmu**, lalu jalankan;
- file `hasil_TS-nama.xlsx` otomatis ikut di tabel dan gambar `analisis_algoritma.py`.

### E3. Struktur subbab (ikuti urutan bagian 4.2 ACO)
Isi di kotak abu-abu laporan `Laporan_Hasil_UAS_Bagian_Okky_ACO.docx`:

**Metodologi, 3.5 (TS) / 3.6 (LB)**, meniru 3.4:
- 3.x.1 Representasi dan cara membangkitkan tetangga (TS) / cara memperbarui posisi lovebird pada permutasi (LB)
- 3.x.2 Mekanisme khusus: daftar tabu dan kriteria aspirasi (TS) / fase eksplorasi–eksploitasi (LB)
- 3.x.3 Parameter: tabel ruang penyetelan dan parameter terpilih (dari `tuning_XX.xlsx`)

**Hasil, 4.3 (TS) / 4.4 (LB)**, meniru 4.2:
- 4.x.1 Penyetelan Parameter: Tabel penyetelan + 1 paragraf pengaruh parameter utama
- 4.x.2 Skenario S1: tabel S1, kurva konvergensi, rute terbaik, rincian rute, dan cek kendala
- 4.x.3 Skenario S2: tabel S2a dan S2b, gambar sebaran
- 4.x.4 Skenario S3: tabel S3; jelaskan bila ada ulangan yang tidak mencapai Z* dan kenapa
- 4.x.5 Kelebihan dan Kekurangan TS/LB pada Kasus Ini

**Cara menulis angka**, sama dengan bagian ACO:
- koma desimal (1.004,07), 2 angka di belakang koma untuk Z dan biaya, 1 angka untuk persen;
- sebut Z* = 1.004,07, kecuali algoritmamu menemukan yang lebih kecil. Kalau begitu, **kabari Okky**, karena Z* semua tabel berubah;
- "capai Z*" ditulis sebagai persentase dari 30 ulangan;
- bandingkan selalu dengan GA0 dan G0 (baseline UTS) di skenario yang sama.

## F. Error yang sering muncul

| Pesan | Penyebab | Solusi |
|---|---|---|
| `remote: Permission to ... denied` / `403` | Undangan repo belum diterima | Terima undangan (B3) |
| `! [rejected] ... (fetch first)` | Ada update baru di GitHub | `git pull`, lalu `git push` lagi |
| `CONFLICT (content): Merge conflict in ...` | Kamu dan orang lain mengubah file yang sama | Buka file itu, pilih bagian yang benar (hapus tanda `<<<<<<<`, `=======`, `>>>>>>>`), lalu `git add` file itu dan `git commit`. Kalau ragu, tanya Okky |
| `.\.venv\Scripts\Activate.ps1 cannot be loaded` | Kebijakan PowerShell | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`, lalu aktifkan lagi |
| `python` tidak dikenali / membuka Microsoft Store | Python belum masuk PATH | Instal ulang Python dan centang **Add python.exe to PATH** |
| `ModuleNotFoundError: No module named 'streamlit'` | venv belum aktif | Aktifkan venv (B4), lalu `pip install -r requirements.txt` |
| `[GAGAL] Library di ts.py ...` | Import library terlarang | Pindahkan bagian itu ke file terpisah (C1 aturan 4) |
| `[GAGAL] ... tidak terdaftar` | Nama fungsi atau `PARAM_TERPILIH` salah | Fungsi harus `run_ts`/`run_lb`, dan `PARAM_TERPILIH` harus ada |
| `[GAGAL] ... melebihi anggaran` | Ada evaluasi yang tidak lewat `ev.nilai()` | Semua penilaian solusi lewat `ev.nilai()` |
| `[GAGAL] ... riwayat_TS.pkl tidak ada` | File `.pkl` lupa di-commit | `git add hasil/riwayat_TS.pkl`, lalu commit dan push |
| Actions: `Secret VERCEL_TOKEN belum diisi` | Setup A2 belum dilakukan | Okky mengisi secret (A2) |
| Actions: `The token provided ... is not valid` | Token Vercel kedaluwarsa atau dihapus | Okky membuat token baru (A1) dan mengganti secret (A2) |
| Website belum berubah | Deploy belum selesai, atau browser memakai cache | Cek tab Actions, lalu Ctrl+F5 |

## G. Checklist sebelum push
- [ ] `git merge main` sudah dilakukan (D1)
- [ ] Parameter disetel dengan `tuning_umum.py` (seed 1–10), lalu `PARAM_TERPILIH` diisi
- [ ] `python cek_deploy.py` → **SEMUA AMAN**
- [ ] `python analisis_algoritma.py TS/LB` sudah dijalankan untuk tabel dan gambar laporan
- [ ] Dashboard lokal menampilkan algoritmaku tanpa error
- [ ] Yang di-commit hanya fileku (`ts.py`/`lovebird.py`, `hasil_XX.xlsx`, `riwayat_XX.pkl`, `tuning_XX.xlsx`, `ringkasan_XX.xlsx`, gambar `*_XX.png`)
- [ ] Tidak ada perubahan di file inti (C1 aturan 5)
- [ ] Push ke branch sendiri, lalu buat Pull Request
