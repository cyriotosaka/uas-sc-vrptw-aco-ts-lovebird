**ARSIP TS MANDIRI — bukan implementasi aktif untuk perbandingan ACO.**

# Eksperimen Tabu Search VRPTW

**Hanya Tabu Search**, dengan data asli Sun dkk. (2022) yang disalin pada proyek. Tidak menggunakan GA/Greedy. Data masalah tetap 13 pelanggan dan satu depot; solusi awal kondisi sebelum optimasi Tabel 10.

## Konfigurasi aktif

| Skenario | Evaluasi maksimum | Aturan tambahan |
|---|---:|---|
| S1 | 40.200 | Jendela waktu lunak seperti UTS |
| S2a | 2.000 | Jendela waktu lunak |
| S2b | 5.000 | Jendela waktu lunak |
| S3 | 40.200 | Penalti 1.000 CNY per kunjungan di luar toleransi [E,L] |

Setiap konfigurasi: 30 seed sama, 2026–2055. S3 menggunakan penalti besar, **bukan kendala keras** yang melarang pelanggaran. Selengkapnya: [panduan_skenario_arsip_alfan_tabu_search.md](panduan_skenario_arsip_alfan_tabu_search.md).

## Jalankan

```bash
python3 "/run/media/alfan_ghofari/Data/BARU/KULIAH/7/SC/cila/eksperimen_tabu_search/kode/jalankan_arsip_alfan_tabu_search.py"
```

Default menjalankan seluruh 120 percobaan (30 ulangan × 4 konfigurasi). Pilih satu konfigurasi menggunakan `--skenario S1`, `S2a`, `S2b`, atau `S3`. Tambahkan `--ulangan 1 --output /tmp/uji_tabu_skenario` untuk uji singkat tanpa menimpa hasil utama. Path data/output bawaan mengikuti folder skrip. Opsi iterasi/stagnasi lama tidak digunakan lagi.

Notebook `eksperimen_arsip_alfan_tabu_search.ipynb` menjalankan eksperimen yang sama beserta tabel dan grafik. Dependensi pada `requirements_arsip_alfan_tabu_search.txt` sudah digunakan proyek induk.

## File

- `model_arsip_alfan_tabu_search.py`: data, biaya, kepuasan, jumlah pelanggaran, dan penalti toleransi.
- `algoritma_arsip_alfan_tabu_search.py`: relocate/swap/2-opt, tabu arc, aspiration, batas evaluasi ketat.
- `jalankan_arsip_alfan_tabu_search.py`: konfigurasi, CLI, laporan per skenario dan gabungan.
- `Data_Paper_Sun2022_arsip_alfan_tabu_search.xlsx`: data masalah, tanpa parameter atau rute hasil GA.
- `hasil/S1/`, `hasil/S2a/`, `hasil/S2b/`, `hasil/S3/`: Excel, JSON, grafik dan peta.
- `hasil/Ringkasan_Skenario_arsip_gabungan_alfan_tabu_search.xlsx` dan `.csv`: ringkasan gabungan dan seluruh ulangan.
- `hasil/arsip_awal/`, `README_arsip_awal_alfan_tabu_search.md`: hasil/dokumentasi sebelum desain skenario; **bukan hasil konfigurasi aktif**.
- `tests/test_arsip_alfan_tabu_search.py`: uji model, batas evaluasi, penalti, tabu, reproduksibilitas.

## Validasi

```bash
python3 -m unittest discover -s "/run/media/alfan_ghofari/Data/BARU/KULIAH/7/SC/cila/eksperimen_tabu_search/kode/tests" -v
```

Kendala keras: semua pelanggan tepat sekali, kapasitas, batas kendaraan. Waktu ideal lunak didenda; S3 menambah penalti toleransi. Koordinat depot perkiraan hanya untuk peta. Tidak ada klaim optimum global atau keunggulan terhadap algoritma lain. Menjalankan ulang menimpa hasil pada folder output yang sama.


Penataan terbaru: seluruh file arsip kini berada di direktori bersama kode/hasil/tests, dibedakan dengan nama berakhiran `_alfan_tabu_search`. Rujukan folder skenario di atas bersifat historis; lihat manifest penataan untuk lokasi setiap file.
