# Laporan hasil TS TBS — Alfan


Dibuat 2026-12-11T01:47:31+07:00. Runtime analisis: Python 3.14.4, pandas 3.1.0, NumPy 2.3.5.


## Ruang lingkup dan validasi

Analisis memakai artefak bersama, bukan mengulang eksperimen. Pemeriksaan lulus sebelum keluaran ditulis: 600 tuning (5 konfigurasi × 12 instance × 10 seed 1–10, S1), 1.080 run utama (12 instance × 3 skenario × 30 seed 2026–2055), seluruh kunci unik/lengkap, parameter dan sumber tuning, anggaran tepat, serta seluruh rute tuning/utama/optimum dievaluasi ulang. Cakupan pelanggan tepat sekali, kapasitas maksimum 10 ton, Z, jarak, gap dan pencapaian optimum konsisten. Riwayat mulai evaluasi 1, evaluasi meningkat dan best menurun; terminal identik dengan Z serta eval_terbaik. Riwayat hanya menyimpan perbaikan, sehingga terminal tidak harus di batas anggaran.


## 2.4 Teori Tabu Search

TS adalah pencarian lokal berbasis memori jangka pendek: dari solusi saat ini dipilih tetangga admissible terbaik, termasuk langkah yang memperburuk solusi, untuk keluar dari optimum lokal. Tabu melarang pemasukan kembali arc yang baru dihapus selama tenure tertentu. Aspiration mengizinkan langkah tabu jika mengalahkan best-global sebelum kandidat dievaluasi. Best-so-far disimpan terpisah dari current. Mekanisme ini mengurangi siklus, tetapi tidak menjamin optimum global pada anggaran terbatas.


## 3.5 Implementasi TS pada TBS

Implementasi `algoritma_alfan_tabu_search.py` memakai permutasi pelanggan dan split decoder bersama (`uas_core.Dekoder`). Solusi awal diacak dengan `random.Random(seed)`; neighborhood relocate, swap, dan 2-opt tanpa kandidat identik/duplikat. Urutan kandidat diacak, ties dipilih reservoir sampling. Arc tabu dibentuk pada giant tour permutasi (termasuk depot), bukan pada batas rute hasil split. Durasi tabu acak antara max(1, tenure−variasi) dan tenure+variasi. Saat semua kandidat tabu, expiry ditunggu tanpa reset atau evaluasi fiktif. Evaluasi kandidat, termasuk tabu dan cache hit, tetap dihitung; pemindaian terakhir boleh parsial karena batas evaluasi.

TBS meminimalkan total jarak (Z dalam km), tanpa penalti jendela waktu dan tanpa skenario S3. Produksi telah dipisahkan menjadi trip penuh 10 ton dan muatan sisa; node hanya TPH bermuatan sisa positif. Optimum eksak dari Held–Karp subset dan partisi subset layak berlaku untuk CVRP muatan sisa ini, bukan bukti optimum SDVRP umum ataupun keseluruhan operasi kebun.

Parameter aktif: `{'tenure': 15, 'variasi': 2}`; sumber: `tuning kasus TBS`. Anggaran S1=40.200, S2a=2.000, S2b=5.000 evaluasi per run.


## 4.3 Hasil tuning dan eksperimen TS

Tuning memakai grid tenure 3/5/7/10/15 dengan variasi tetap 2. Peringkat sesuai protokol bersama: gap dibulatkan enam desimal, rata-rata gap terkecil, persentase optimum terbesar, lalu evaluasi terbaik rata-rata terkecil. Waktu bukan kriteria pemilihan. Konfigurasi peringkat pertama telah dicocokkan dengan PARAM_TBS TS.

| peringkat | param | gap_rata | gap_maks | capai_opt | eval_terbaik_rata | waktu_rata |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | {'tenure': 15, 'variasi': 2} | 0.0127787 | 0.766721 | 98.3333 | 3147.32 | 2.22467 |
| 2 | {'tenure': 7, 'variasi': 2} | 0.0127787 | 0.766721 | 98.3333 | 3495.59 | 2.09412 |
| 3 | {'tenure': 10, 'variasi': 2} | 0.0130522 | 0.766721 | 97.5 | 3624.08 | 2.1964 |
| 4 | {'tenure': 3, 'variasi': 2} | 0.0131892 | 0.766721 | 96.6667 | 3411.73 | 1.94627 |
| 5 | {'tenure': 5, 'variasi': 2} | 0.0194416 | 0.766721 | 96.6667 | 4755.93 | 2.18635 |


### Seluruh skenario (gap dalam %, waktu dalam detik)

| skenario | n | gap_rata | gap_sd | gap_maks | capai_opt | eval_terbaik_rata | waktu_rata |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S1 | 360 | 0.00851912 | 0.0804811 | 0.766721 | 98.8889 | 3238.83 | 2.45435 |
| S2a | 360 | 0.662333 | 2.47536 | 13.1218 | 65.5556 | 1161.08 | 0.130379 |
| S2b | 360 | 0.304928 | 1.62439 | 10.9754 | 79.4444 | 1556.8 | 0.304818 |


### Seluruh instance dan skenario

| skenario | instance | n | Z_rata | Z_sd | Z_terbaik | Z_terburuk | gap_rata | capai_opt | eval_terbaik_rata |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S1 | P-Senin | 30 | 530.9 | 8.95669e-14 | 530.9 | 530.9 | 7.85179e-15 | 100 | 1372.27 |
| S2a | P-Senin | 30 | 530.923 | 0.127802 | 530.9 | 531.6 | 0.00439505 | 96.6667 | 1360.4 |
| S2b | P-Senin | 30 | 530.9 | 8.95669e-14 | 530.9 | 530.9 | 7.85179e-15 | 100 | 1372.27 |
| S1 | P-Selasa | 30 | 679.8 | 4.72059e-14 | 679.8 | 679.8 | 3.34471e-15 | 100 | 1368.57 |
| S2a | P-Selasa | 30 | 679.84 | 0.0813676 | 679.8 | 680 | 0.00588408 | 80 | 887.833 |
| S2b | P-Selasa | 30 | 679.8 | 4.72059e-14 | 679.8 | 679.8 | 3.34471e-15 | 100 | 1368.57 |
| S1 | P-Rabu | 30 | 676.1 | 1.50764e-13 | 676.1 | 676.1 | 3.36302e-15 | 100 | 1001.3 |
| S2a | P-Rabu | 30 | 676.1 | 1.50764e-13 | 676.1 | 676.1 | 3.36302e-15 | 100 | 1001.3 |
| S2b | P-Rabu | 30 | 676.1 | 1.50764e-13 | 676.1 | 676.1 | 3.36302e-15 | 100 | 1001.3 |
| S1 | P-Kamis | 30 | 679.1 | 6.33333e-14 | 679.1 | 679.1 | 5.58027e-16 | 100 | 1372.97 |
| S2a | P-Kamis | 30 | 679.14 | 0.103724 | 679.1 | 679.4 | 0.00589015 | 86.6667 | 996.433 |
| S2b | P-Kamis | 30 | 679.11 | 0.0547723 | 679.1 | 679.4 | 0.00147254 | 96.6667 | 1220.47 |
| S1 | P-Jumat | 30 | 528.9 | 5.17115e-14 | 528.9 | 528.9 | 4.29899e-15 | 100 | 2047.13 |
| S2a | P-Jumat | 30 | 529.71 | 1.5105 | 528.9 | 534.5 | 0.153148 | 60 | 1449.7 |
| S2b | P-Jumat | 30 | 528.94 | 0.219089 | 528.9 | 530.1 | 0.00756287 | 96.6667 | 2028.13 |
| S1 | P-Sabtu | 30 | 604.4 | 5.97113e-14 | 604.4 | 604.4 | 5.01596e-15 | 100 | 6364.03 |
| S2a | P-Sabtu | 30 | 605.147 | 0.714256 | 604.4 | 605.9 | 0.123538 | 46.6667 | 1231.9 |
| S2b | P-Sabtu | 30 | 604.963 | 0.655209 | 604.4 | 605.7 | 0.0932054 | 56.6667 | 1780.3 |
| S1 | Q-Senin | 30 | 614.1 | 1.35177e-13 | 614.1 | 614.1 | -6.17092e-16 | 100 | 5447.4 |
| S2a | Q-Senin | 30 | 655.32 | 32.6854 | 614.1 | 681.5 | 6.71226 | 30 | 1025 |
| S2b | Q-Senin | 30 | 633.573 | 29.5401 | 614.1 | 681.5 | 3.17104 | 53.3333 | 2266.5 |
| S1 | Q-Selasa | 30 | 538.8 | 6.33333e-14 | 538.8 | 538.8 | 6.33e-15 | 100 | 4666 |
| S2a | Q-Selasa | 30 | 542.183 | 12.7766 | 538.8 | 609.5 | 0.627939 | 36.6667 | 1387.63 |
| S2b | Q-Selasa | 30 | 539.377 | 1.28538 | 538.8 | 545.4 | 0.107028 | 70 | 2490.27 |
| S1 | Q-Rabu | 30 | 682.7 | 6.67592e-14 | 682.7 | 682.7 | -2.22034e-15 | 100 | 3470.73 |
| S2a | Q-Rabu | 30 | 682.91 | 0.326264 | 682.7 | 683.4 | 0.0307602 | 70 | 963.2 |
| S2b | Q-Rabu | 30 | 682.91 | 0.326264 | 682.7 | 683.4 | 0.0307602 | 70 | 963.2 |
| S1 | Q-Kamis | 30 | 613.627 | 1.62501 | 613 | 617.7 | 0.102229 | 86.6667 | 4826.27 |
| S2a | Q-Kamis | 30 | 614.43 | 2.18003 | 613 | 617.7 | 0.233279 | 66.6667 | 1276.13 |
| S2b | Q-Kamis | 30 | 614.41 | 2.19063 | 613 | 617.7 | 0.230016 | 70 | 1288.8 |
| S1 | Q-Jumat | 30 | 609.3 | 7.31311e-14 | 609.3 | 609.3 | 7.46344e-15 | 100 | 4822.43 |
| S2a | Q-Jumat | 30 | 609.47 | 0.242331 | 609.3 | 610.5 | 0.0279009 | 40 | 1065.8 |
| S2b | Q-Jumat | 30 | 609.4 | 0.10171 | 609.3 | 609.5 | 0.0164123 | 50 | 1347.03 |
| S1 | Q-Sabtu | 30 | 608.6 | 1.07646e-13 | 608.6 | 608.6 | -4.35868e-15 | 100 | 2106.87 |
| S2a | Q-Sabtu | 30 | 608.74 | 0.444584 | 608.6 | 610.9 | 0.0230036 | 73.3333 | 1287.63 |
| S2b | Q-Sabtu | 30 | 608.61 | 0.0305129 | 608.6 | 608.7 | 0.00164312 | 90 | 1554.8 |

Mean Z hanya diinterpretasikan pada instance yang sama; jarak dasar antarinstance berbeda. Untuk agregasi lintas instance digunakan gap relatif terhadap optimum, bukan perbandingan mean Z mentah.


### Konvergensi dan contoh rute

![Konvergensi TS S1](gambar/konvergensi_tabu_search_alfan_kasus_2.png)

Pita menunjukkan rentang run, bukan interval kepercayaan. Nilai sesudah catatan perbaikan terakhir diteruskan sebagai best-so-far hingga anggaran. Contoh terbaik tiap instance/skenario di bawah dipilih berdasarkan Z lalu seed terkecil; rute seri lain dapat berbeda.

| skenario | instance | seed | Z | kendaraan | rute_label |
| --- | --- | --- | --- | --- | --- |
| S1 | P-Jumat | 2026 | 528.9 | 7 | F-P8-P9-F \| F-P6-P7-F \| F-P4-P5-F \| F-P12-P13-F \| F-P3-P2-F \| F-P14-P11-P10-F \| F-P1-F |
| S1 | P-Kamis | 2033 | 679.1 | 9 | F-P6-F \| F-P3-F \| F-P2-F \| F-P14-F \| F-P1-F \| F-P11-P13-P12-P10-F \| F-P4-F \| F-P9-F \| F-P8-P7-P5-F |
| S1 | P-Rabu | 2027 | 676.1 | 9 | F-P3-P2-F \| F-P8-F \| F-P14-F \| F-P1-F \| F-P6-P7-F \| F-P11-P9-F \| F-P13-F \| F-P10-P12-F \| F-P5-P4-F |
| S1 | P-Sabtu | 2026 | 604.4 | 8 | F-P4-F \| F-P13-P10-P9-F \| F-P2-F \| F-P14-F \| F-P11-F \| F-P1-P3-P5-P6-F \| F-P7-P12-F \| F-P8-F |
| S1 | P-Selasa | 2027 | 679.8 | 9 | F-P2-F \| F-P12-P14-F \| F-P1-F \| F-P6-P5-F \| F-P3-F \| F-P4-F \| F-P13-P10-F \| F-P9-P7-P8-F \| F-P11-F |
| S1 | P-Senin | 2026 | 530.9 | 7 | F-P2-F \| F-P7-F \| F-P11-P12-P14-F \| F-P10-F \| F-P8-P9-P13-F \| F-P3-F \| F-P6-P5-P4-P1-F |
| S1 | Q-Jumat | 2026 | 609.3 | 8 | F-Q3-Q5-F \| F-Q7-Q6-Q4-F \| F-Q14-F \| F-Q9-Q8-F \| F-Q10-F \| F-Q13-F \| F-Q11-Q12-F \| F-Q2-Q1-F |
| S1 | Q-Kamis | 2026 | 613 | 8 | F-Q2-F \| F-Q12-Q7-F \| F-Q6-Q8-F \| F-Q5-F \| F-Q4-F \| F-Q14-Q13-Q11-F \| F-Q10-Q9-F \| F-Q3-Q1-F |
| S1 | Q-Rabu | 2027 | 682.7 | 9 | F-Q2-F \| F-Q8-F \| F-Q14-Q12-F \| F-Q4-Q3-F \| F-Q7-F \| F-Q6-Q5-F \| F-Q10-Q9-F \| F-Q1-F \| F-Q11-Q13-F |
| S1 | Q-Sabtu | 2027 | 608.6 | 8 | F-Q6-Q7-F \| F-Q12-F \| F-Q1-Q2-F \| F-Q5-Q3-F \| F-Q4-F \| F-Q14-Q13-Q10-Q9-F \| F-Q8-F \| F-Q11-F |
| S1 | Q-Selasa | 2026 | 538.8 | 7 | F-Q2-Q4-Q5-F \| F-Q9-Q12-Q13-F \| F-Q14-Q10-Q8-F \| F-Q1-F \| F-Q6-Q7-F \| F-Q3-F \| F-Q11-F |
| S1 | Q-Senin | 2033 | 614.1 | 8 | F-Q7-Q6-F \| F-Q8-F \| F-Q11-F \| F-Q9-Q14-F \| F-Q2-Q4-F \| F-Q13-Q12-F \| F-Q3-Q1-F \| F-Q10-Q5-F |
| S2a | P-Jumat | 2027 | 528.9 | 7 | F-P2-P3-F \| F-P7-P6-F \| F-P1-F \| F-P9-P8-F \| F-P5-P4-F \| F-P12-P13-F \| F-P14-P11-P10-F |
| S2a | P-Kamis | 2033 | 679.1 | 9 | F-P6-F \| F-P3-F \| F-P2-F \| F-P14-F \| F-P1-F \| F-P11-P13-P12-P10-F \| F-P4-F \| F-P9-F \| F-P8-P7-P5-F |
| S2a | P-Rabu | 2027 | 676.1 | 9 | F-P3-P2-F \| F-P8-F \| F-P14-F \| F-P1-F \| F-P6-P7-F \| F-P11-P9-F \| F-P13-F \| F-P10-P12-F \| F-P5-P4-F |
| S2a | P-Sabtu | 2027 | 604.4 | 8 | F-P2-F \| F-P8-F \| F-P14-F \| F-P1-P3-P5-P6-F \| F-P7-P12-F \| F-P13-P10-P9-F \| F-P4-F \| F-P11-F |
| S2a | P-Selasa | 2027 | 679.8 | 9 | F-P2-F \| F-P12-P14-F \| F-P1-F \| F-P6-P5-F \| F-P3-F \| F-P4-F \| F-P13-P10-F \| F-P9-P7-P8-F \| F-P11-F |
| S2a | P-Senin | 2026 | 530.9 | 7 | F-P2-F \| F-P7-F \| F-P11-P12-P14-F \| F-P10-F \| F-P8-P9-P13-F \| F-P3-F \| F-P6-P5-P4-P1-F |
| S2a | Q-Jumat | 2026 | 609.3 | 8 | F-Q3-Q5-F \| F-Q7-Q6-Q4-F \| F-Q14-F \| F-Q9-Q8-F \| F-Q10-F \| F-Q13-F \| F-Q11-Q12-F \| F-Q2-Q1-F |
| S2a | Q-Kamis | 2026 | 613 | 8 | F-Q2-F \| F-Q12-Q7-F \| F-Q6-Q8-F \| F-Q5-F \| F-Q4-F \| F-Q14-Q13-Q11-F \| F-Q10-Q9-F \| F-Q3-Q1-F |
| S2a | Q-Rabu | 2027 | 682.7 | 9 | F-Q2-F \| F-Q8-F \| F-Q14-Q12-F \| F-Q4-Q3-F \| F-Q7-F \| F-Q6-Q5-F \| F-Q10-Q9-F \| F-Q1-F \| F-Q11-Q13-F |
| S2a | Q-Sabtu | 2027 | 608.6 | 8 | F-Q6-Q7-F \| F-Q12-F \| F-Q1-Q2-F \| F-Q5-Q3-F \| F-Q4-F \| F-Q14-Q13-Q10-Q9-F \| F-Q8-F \| F-Q11-F |
| S2a | Q-Selasa | 2029 | 538.8 | 7 | F-Q9-Q12-Q13-F \| F-Q1-F \| F-Q3-F \| F-Q11-F \| F-Q8-Q10-Q14-F \| F-Q5-Q4-Q2-F \| F-Q6-Q7-F |
| S2a | Q-Senin | 2033 | 614.1 | 8 | F-Q7-Q6-F \| F-Q8-F \| F-Q11-F \| F-Q9-Q14-F \| F-Q2-Q4-F \| F-Q13-Q12-F \| F-Q3-Q1-F \| F-Q10-Q5-F |
| S2b | P-Jumat | 2026 | 528.9 | 7 | F-P8-P9-F \| F-P6-P7-F \| F-P4-P5-F \| F-P12-P13-F \| F-P3-P2-F \| F-P14-P11-P10-F \| F-P1-F |
| S2b | P-Kamis | 2033 | 679.1 | 9 | F-P6-F \| F-P3-F \| F-P2-F \| F-P14-F \| F-P1-F \| F-P11-P13-P12-P10-F \| F-P4-F \| F-P9-F \| F-P8-P7-P5-F |
| S2b | P-Rabu | 2027 | 676.1 | 9 | F-P3-P2-F \| F-P8-F \| F-P14-F \| F-P1-F \| F-P6-P7-F \| F-P11-P9-F \| F-P13-F \| F-P10-P12-F \| F-P5-P4-F |
| S2b | P-Sabtu | 2027 | 604.4 | 8 | F-P2-F \| F-P8-F \| F-P14-F \| F-P1-P3-P5-P6-F \| F-P7-P12-F \| F-P13-P10-P9-F \| F-P4-F \| F-P11-F |
| S2b | P-Selasa | 2027 | 679.8 | 9 | F-P2-F \| F-P12-P14-F \| F-P1-F \| F-P6-P5-F \| F-P3-F \| F-P4-F \| F-P13-P10-F \| F-P9-P7-P8-F \| F-P11-F |
| S2b | P-Senin | 2026 | 530.9 | 7 | F-P2-F \| F-P7-F \| F-P11-P12-P14-F \| F-P10-F \| F-P8-P9-P13-F \| F-P3-F \| F-P6-P5-P4-P1-F |
| S2b | Q-Jumat | 2026 | 609.3 | 8 | F-Q3-Q5-F \| F-Q7-Q6-Q4-F \| F-Q14-F \| F-Q9-Q8-F \| F-Q10-F \| F-Q13-F \| F-Q11-Q12-F \| F-Q2-Q1-F |
| S2b | Q-Kamis | 2026 | 613 | 8 | F-Q2-F \| F-Q12-Q7-F \| F-Q6-Q8-F \| F-Q5-F \| F-Q4-F \| F-Q14-Q13-Q11-F \| F-Q10-Q9-F \| F-Q3-Q1-F |
| S2b | Q-Rabu | 2027 | 682.7 | 9 | F-Q2-F \| F-Q8-F \| F-Q14-Q12-F \| F-Q4-Q3-F \| F-Q7-F \| F-Q6-Q5-F \| F-Q10-Q9-F \| F-Q1-F \| F-Q11-Q13-F |
| S2b | Q-Sabtu | 2027 | 608.6 | 8 | F-Q6-Q7-F \| F-Q12-F \| F-Q1-Q2-F \| F-Q5-Q3-F \| F-Q4-F \| F-Q14-Q13-Q10-Q9-F \| F-Q8-F \| F-Q11-F |
| S2b | Q-Selasa | 2027 | 538.8 | 7 | F-Q11-F \| F-Q8-Q10-Q14-F \| F-Q13-Q12-Q9-F \| F-Q7-Q6-F \| F-Q1-F \| F-Q2-Q4-Q5-F \| F-Q3-F |
| S2b | Q-Senin | 2033 | 614.1 | 8 | F-Q7-Q6-F \| F-Q8-F \| F-Q11-F \| F-Q9-Q14-F \| F-Q2-Q4-F \| F-Q13-Q12-F \| F-Q3-Q1-F \| F-Q10-Q5-F |


### Kelebihan dan kekurangan

Kelebihan: memori tabu dan aspiration memungkinkan eksplorasi non-greedy; neighborhood beragam; evaluator, decoder, dan anggaran yang sama membuat kualitas solusi dapat dianalisis bersama. Pencapaian optimum dan gap pada tabel menunjukkan kualitas aktual pada seed yang diuji, bukan jaminan universal. Kekurangan: pemindaian neighborhood mahal dan dapat terpotong pada budget kecil; tenure dipilih hanya pada grid/protokol ini; tabu giant tour tidak identik dengan arc rute fisik; solusi optimal yang sama tidak berarti jalur pencarian sama. Dispersi nol bukan bukti bahwa semua instance baru akan mudah.


## 4.5 Interpretasi statistik bersama

Tidak ada uji statistik baru. Tabel berikut disalin dari `data_laporan_tbs.json`; ringkasan TS agregat dan per-instance telah dicocokkan agar analisis bersama merujuk run yang sama. Friedman menguji perbedaan global algoritma dalam analisis bersama; p kecil tidak otomatis membuktikan TS mengalahkan setiap algoritma. Rank lebih kecil berarti gap lebih baik. Wilcoxon di sini adalah pasangan ACO–TS; arah perbedaan ditunjukkan jumlah blok ACO/TS lebih baik, bukan oleh p saja.

| skenario | n_blok | friedman_chi2 | friedman_p | rank_TS | wilcoxon_ACO_TS_p | ACO_lebih_baik | sama | TS_lebih_baik |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S1 | 360 | 5.64514 | 0.130211 | 2.47917 | 0.349235 | 4 | 356 | 0 |
| S2a | 360 | 127.809 | 1.60436e-27 | 2.57778 | 1.54287e-23 | 117 | 237 | 6 |
| S2b | 360 | 64.8659 | 5.35846e-14 | 2.65 | 5.64385e-14 | 71 | 286 | 3 |

- S1: tidak ada bukti cukup untuk perbedaan pada ambang nominal 0,05; ini bukan bukti ekuivalensi. ACO lebih baik 4, sama 356, TS lebih baik 0 blok.

- S2a: ada indikasi perbedaan pada ambang nominal 0,05. ACO lebih baik 117, sama 237, TS lebih baik 6 blok.

- S2b: ada indikasi perbedaan pada ambang nominal 0,05. ACO lebih baik 71, sama 286, TS lebih baik 3 blok.

P-value belum dikoreksi untuk pengujian berganda; interpretasi bersifat nominal/eksploratif, bukan klaim konfirmatori seluruh pasangan. Blok instance × seed berjumlah 360 per skenario, tetapi bukan 360 dataset independen: hanya 12 instance dasar, masing-masing diulang 30 seed pada struktur/matriks jarak yang sama. Ketergantungan ini membatasi generalisasi dan kekuatan inferensi. Pasangan lain, effect size baru, koreksi baru, dan perubahan protokol tidak ditambahkan.


## Runtime dan keterbatasan reproduksi

Run tuning dan eksperimen TS baru dijalankan dengan Python 3.14.4 dan 11 proses (cpu_count=12; min(15, cpu_count−1)=11). Run lama algoritma lain menggunakan 15 proses. Waktu pada tabel adalah waktu per run yang tercatat, bukan waktu wall-clock keseluruhan. Runtime baru tidak dibandingkan langsung dengan run lama/algoritma lain yang lingkungan atau konkurensinya berbeda; waktu tuning juga bukan ukuran speedup. Versi runtime analisis dan tanggal pembuatan tercantum di awal; keduanya bukan pengganti metadata runtime eksperimen.


## Referensi teori TS

- Glover, F. (1989). Tabu Search—Part I. ORSA Journal on Computing, 1(3), 190–206. https://doi.org/10.1287/ijoc.1.3.190
- Glover, F., & Laguna, M. (1997). Tabu Search. Springer. https://doi.org/10.1007/978-1-4615-6089-0


## Sumber, audit, dan cara pakai

Jalankan `python kode/analisis_tabu_search_alfan_kasus_2.py` dari akar proyek (atau `python analisis_tabu_search_alfan_kasus_2.py` dari `kode`) hanya setelah semua artefak selesai. Input pickle harus berasal dari runner lokal tepercaya. Tidak ada pencarian atau statistik baru yang dijalankan. Semua angka berasal dari input atau agregasi deskriptifnya; tabel markdown dibulatkan untuk tampilan, Excel mempertahankan presisi numerik.

Workbook `ringkasan_tabu_search_alfan_kasus_2.xlsx` memuat seluruh run tuning/utama, ringkasan, contoh rute, seluruh riwayat, validasi per run, optimum, statistik bersama, dan hash sumber. Hash mengikat laporan pada input yang digunakan; kode eksperimen/model tetap mengikuti sumber proyek.

| berkas | sha256 |
| --- | --- |
| hasil_tbs/tuning_TS.xlsx | d7dfb98c3c893acad76f3c0d9d6b457b694e6376e1ebd4d5949bca8cf5d6c7c1 |
| hasil_tbs/hasil_TS.xlsx | c677321aac1a6ca012baefaf548f06e7b48be2b73e479b8e70c623d18955a1fb |
| hasil_tbs/riwayat_TS.pkl | db914c35af8d80bc257cec48872085f8f7add22419227eb1d8a7330cf72f205c |
| hasil_tbs/optimum.xlsx | 5e6506318e8f5059ec5fc2d768258ea0dc9a01393eb2bfdd32310652f4273551 |
| hasil_tbs/data_laporan_tbs.json | 575e90a43199c982d5a79d8dada8522d540bcdced4cb7160df9de5e8e82f0ffe |
| /home/alfan_ghofari/orca/workspaces/eksperimen_tabu_search/hammerhead/kode/analisis_tabu_search_alfan_kasus_2.py | 54cc705b8813a347c291cd76c6c6819ac60de11d802ad47c9943416d3a9f99a6 |
