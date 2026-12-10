"""Analisis TS kasus TBS, tanpa menjalankan ulang pencarian atau uji statistik.

Jalankan setelah tuning_tbs.py TS, penetapan PARAM_TBS, jalankan_tbs.py TS,
dan analisis_tbs.py: python kode/analisis_tabu_search_alfan_kasus_2.py
Semua input/output relatif terhadap berkas ini, bukan direktori kerja.
"""
import ast
from datetime import datetime
import hashlib
import json
from pathlib import Path
import platform

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import kasus_tbs as kt
import vrptw_core as vc
from tuning_tbs import ringkas

ROOT = Path(__file__).resolve().parent
HASIL = ROOT / "hasil_tbs"
BUDGET = {"S1": 40200, "S2a": 2000, "S2b": 5000}
TOL = 1e-6


def wajib(kondisi, pesan):
    if not kondisi:
        raise ValueError(pesan)


def dekat(a, b, pesan):
    wajib(np.isfinite(a) and np.isfinite(b) and abs(a - b) <= TOL, pesan)


def parse_rute(teks):
    hasil = []
    for bagian in teks.split(" | "):
        node = [int(x) for x in bagian.split("-")]
        wajib(len(node) >= 3 and node[0] == node[-1] == 0, "Format depot/rute tidak sah")
        hasil.append(node[1:-1])
    return hasil


def evaluasi_rute(d, rute, z, kendaraan, konteks):
    pelanggan = [x for r in rute for x in r]
    wajib(sorted(pelanggan) == list(range(1, d.n_pel + 1)), f"Cakupan pelanggan: {konteks}")
    wajib(all(r and sum(d.q[x] for x in r) <= d.par["Q"] + TOL for r in rute),
          f"Kapasitas: {konteks}")
    sol = vc.evaluasi(rute, d)
    dekat(float(sol["Z"]), float(z), f"Z evaluator: {konteks}")
    wajib(sol["n"] == kendaraan, f"Jumlah kendaraan: {konteks}")
    return sol


def validasi_run(df, opt, tuning=False):
    kunci = ["param", "instance", "skenario", "seed"] if tuning else ["instance", "skenario", "seed"]
    seeds = range(1, 11) if tuning else range(2026, 2056)
    skenario = ["S1"] if tuning else list(BUDGET)
    params = [repr(dict(tenure=t, variasi=2)) for t in (3, 5, 7, 10, 15)]
    harap = {(p, i, s, n) for p in params for i in kt.INSTANCE for s in skenario for n in seeds} if tuning else {
        (i, s, n) for i in kt.INSTANCE for s in skenario for n in seeds}
    wajib(len(df) == (600 if tuning else 1080), "Jumlah run tidak sesuai protokol")
    wajib(not df.duplicated(kunci).any() and set(df[kunci].itertuples(index=False, name=None)) == harap,
          "Kunci instance/skenario/seed/parameter tidak lengkap atau duplikat")
    wajib(set(df.algoritma) == {"TS"}, "Artefak bukan khusus TS")
    audit = []
    for row in df.itertuples(index=False):
        konteks = f"{row.instance}/{row.skenario}/{row.seed}"
        wajib(row.n_evals == BUDGET[row.skenario], f"Anggaran: {konteks}")
        wajib(1 <= row.eval_terbaik <= row.n_evals and int(row.eval_terbaik) == row.eval_terbaik,
              f"Evaluasi terbaik: {konteks}")
        wajib(np.isfinite(row.waktu) and row.waktu >= 0, f"Waktu: {konteks}")
        p = ast.literal_eval(row.param) if tuning else kt.PARAM_TBS["TS"]
        if tuning:
            wajib(row.p_tenure == p["tenure"] and row.p_variasi == p["variasi"], f"Kolom parameter: {konteks}")
        konfigurasi = f"TS permutasi, tenure {p['tenure']}, variasi {p['variasi']}, aspiration best-global"
        wajib(row.konfigurasi == konfigurasi, f"Konfigurasi run: {konteks}")
        d = kt.instance(row.instance)
        rute = parse_rute(row.rute)
        sol = evaluasi_rute(d, rute, row.Z, row.kendaraan, konteks)
        dekat(sol["jarak"], row.jarak, f"Jarak: {konteks}")
        dekat(row.Z_model, row.Z, f"Z model: {konteks}")
        zo = float(opt.loc[row.instance, "Z_opt"])
        dekat(row.Z_opt, zo, f"Optimum rujukan: {konteks}")
        wajib(row.Z >= zo - TOL, f"Solusi di bawah optimum: {konteks}")
        gap = 100 * (row.Z - zo) / zo
        dekat(row.gap_opt, gap, f"Gap: {konteks}")
        capai = row.Z < zo + TOL
        dekat(float(row.capai_opt), float(capai) * (100 if tuning else 1), f"Capai optimum: {konteks}")
        audit.append(dict(tahap="tuning" if tuning else "utama", instance=row.instance,
                          skenario=row.skenario, seed=row.seed, tenure=p["tenure"],
                          Z_evaluator=sol["Z"], kapasitas_maks=max(sum(d.q[x] for x in r) for r in rute),
                          pelanggan=d.n_pel, status="lulus"))
    return audit


def tabel(df):
    def format_sel(x):
        if x is None or (isinstance(x, float) and not np.isfinite(x)):
            return "—"
        if isinstance(x, (float, np.floating)):
            return f"{x:.6g}"
        return str(x).replace("|", "\\|").replace("\n", " ")
    return "\n".join(["| " + " | ".join(map(str, df.columns)) + " |",
                       "| " + " | ".join(["---"] * len(df.columns)) + " |"] +
                      ["| " + " | ".join(format_sel(x) for x in row) + " |"
                       for row in df.itertuples(index=False, name=None)])


def main():
    sumber = [HASIL / n for n in ("tuning_TS.xlsx", "hasil_TS.xlsx", "riwayat_TS.pkl",
                                   "optimum.xlsx", "data_laporan_tbs.json")]
    for f in sumber:
        wajib(f.is_file(), f"Input belum tersedia: {f}")
    tun = pd.read_excel(sumber[0], sheet_name="Semua_ulangan")
    tr = pd.read_excel(sumber[0], sheet_name="Ringkasan")
    df = pd.read_excel(sumber[1])
    riw = pd.read_pickle(sumber[2])
    opt = pd.read_excel(sumber[3]).set_index("instance")
    bersama = json.loads(sumber[4].read_text(encoding="utf8"))
    wajib(len(opt) == 12 and opt.index.is_unique and set(opt.index) == set(kt.INSTANCE), "Daftar optimum")
    for nama, row in opt.iterrows():
        wajib(row.Z_opt > 0, f"Optimum tidak positif: {nama}")
        evaluasi_rute(kt.instance(nama), ast.literal_eval(row.rute_node), row.Z_opt,
                      row.kendaraan_opt, f"optimum/{nama}")
    wajib("TS" in kt.PARAM_TBS, "PARAM_TBS TS belum ditetapkan; fallback kasus1 dilarang")
    params, asal = kt.param_tbs("TS")
    wajib(asal == "tuning kasus TBS", "Sumber parameter bukan tuning kasus TBS")
    hitung_tr = ringkas(tun).reset_index(drop=True)
    wajib(len(tr) == 5, "Ringkasan tuning harus lima konfigurasi")
    for a, b in zip(tr.itertuples(index=False), hitung_tr.itertuples(index=False)):
        wajib(a.param == b.param and a.peringkat == b.peringkat, "Peringkat tuning tidak konsisten")
        for kol in ("gap_rata", "gap_maks", "capai_opt", "eval_terbaik_rata", "waktu_rata"):
            dekat(getattr(a, kol), getattr(b, kol), f"Ringkasan tuning: {kol}")
    wajib(ast.literal_eval(tr.iloc[0]["param"]) == params, "Pemenang tuning berbeda dari PARAM_TBS TS")
    wajib(set(df.param_sumber) == {asal}, "Sumber tuning pada run utama tidak sesuai")
    audit = validasi_run(tun, opt, tuning=True) + validasi_run(df, opt)
    wajib(set(riw) == set(df[["instance", "skenario", "seed"]].itertuples(index=False, name=None)),
          "Kunci riwayat tidak identik dengan hasil utama")
    sejarah = []
    for row in df.itertuples(index=False):
        h = np.asarray(riw[(row.instance, row.skenario, row.seed)], dtype=float)
        wajib(h.ndim == 2 and h.shape[1] == 2 and len(h) > 0 and np.isfinite(h).all(), "Format riwayat")
        wajib(h[0, 0] == 1 and np.equal(h[:, 0], np.floor(h[:, 0])).all()
              and (np.diff(h[:, 0]) > 0).all() and (np.diff(h[:, 1]) < -1e-9).all()
              and (h[:, 0] <= row.n_evals).all(), "Riwayat bukan perbaikan best-so-far yang sah")
        dekat(h[-1, 1], row.Z, "Terminal riwayat berbeda dari Z akhir")
        wajib(h[-1, 0] == row.eval_terbaik, "Terminal riwayat berbeda dari eval_terbaik")
        wajib((h[:, 1] >= row.Z_opt - TOL).all(), "Riwayat di bawah optimum")
        sejarah.extend(dict(instance=row.instance, skenario=row.skenario, seed=row.seed,
                            evaluasi=int(e), Z_best=z) for e, z in h)
    agregat = df.groupby("skenario", sort=False).agg(
        n=("Z", "size"), gap_rata=("gap_opt", "mean"), gap_sd=("gap_opt", "std"),
        gap_maks=("gap_opt", "max"), capai_opt=("capai_opt", lambda x: 100 * x.mean()),
        eval_terbaik_rata=("eval_terbaik", "mean"), waktu_rata=("waktu", "mean")).reset_index()
    per = df.groupby(["skenario", "instance"], sort=False).agg(
        n=("Z", "size"), Z_rata=("Z", "mean"), Z_sd=("Z", "std"), Z_terbaik=("Z", "min"),
        Z_terburuk=("Z", "max"), gap_rata=("gap_opt", "mean"),
        capai_opt=("capai_opt", lambda x: 100 * x.mean()),
        eval_terbaik_rata=("eval_terbaik", "mean")).reset_index()
    # Pastikan interpretasi statistik bersama merujuk hasil TS yang sama, tanpa menghitung uji baru.
    for bagian, lokal, kunci, kolom in (
        ("ringkasan", agregat, ["skenario"], ["n", "gap_rata", "gap_sd", "gap_maks", "capai_opt", "eval_terbaik_rata", "waktu_rata"]),
        ("per_instance", per, ["skenario", "instance"], ["Z_rata", "Z_sd", "Z_terbaik", "Z_terburuk", "gap_rata", "capai_opt", "eval_terbaik_rata"]),
    ):
        shared = pd.DataFrame(bersama[bagian])
        shared = shared[shared.algoritma == "TS"].set_index(kunci)
        wajib(len(shared) == len(lokal) and shared.index.is_unique, f"Ringkasan bersama {bagian} tidak lengkap")
        for idx, row in lokal.set_index(kunci).iterrows():
            for kol in kolom:
                dekat(row[kol], shared.loc[idx, kol], f"Artefak bersama tidak sinkron: {bagian}/{idx}/{kol}")
    statistik = []
    for sk in BUDGET:
        u = bersama["uji"][sk]
        wajib(u["n_blok"] == 360, f"Jumlah blok statistik bersama: {sk}")
        w = u["wilcoxon"]["TS"]
        statistik.append(dict(skenario=sk, n_blok=u["n_blok"], friedman_chi2=u["friedman_chi2"],
                              friedman_p=u["friedman_p"], rank_TS=u["rank_rata"]["TS"],
                              wilcoxon_ACO_TS_p=w["p"], ACO_lebih_baik=w["aco_lebih_baik"],
                              sama=w["sama"], TS_lebih_baik=w["aco_lebih_buruk"]))
    statistik = pd.DataFrame(statistik)
    provenance = pd.DataFrame([dict(berkas=str(f.relative_to(ROOT)), sha256=hashlib.sha256(f.read_bytes()).hexdigest())
                               for f in sumber] + [dict(berkas=__file__, sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())])
    gambar = HASIL / "gambar"
    gambar.mkdir(exist_ok=True)
    grid = np.unique(np.rint(np.logspace(0, np.log10(BUDGET["S1"]), 300)).astype(int))
    curves = []
    for (nama, sk, seed), hist in riw.items():
        if sk == "S1":
            h = np.asarray(hist, dtype=float)
            idx = np.searchsorted(h[:, 0], grid, side="right") - 1
            zo = opt.loc[nama, "Z_opt"]
            curves.append(100 * (h[idx, 1] - zo) / zo)
    curves = np.asarray(curves)
    fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=200)
    ax.fill_between(grid, curves.min(axis=0), curves.max(axis=0), alpha=.15, color="#e4572e", label="Rentang instance × seed")
    ax.plot(grid, curves.mean(axis=0), color="#e4572e", label="Rata-rata gap TS (360 run)")
    ax.set(xscale="log", xlim=(1, 40200), xlabel="Evaluasi fungsi objektif (log)",
           ylabel="Gap best-so-far terhadap optimum (%)", title="TS TBS — konvergensi S1")
    ax.grid(alpha=.2); ax.legend(frameon=False)
    fig.tight_layout(); fig.savefig(gambar / "konvergensi_tabu_search_alfan_kasus_2.png"); plt.close(fig)
    contoh = df.sort_values(["skenario", "instance", "Z", "seed"]).groupby(["skenario", "instance"], sort=False).head(1)
    excel = HASIL / "ringkasan_tabu_search_alfan_kasus_2.xlsx"
    with pd.ExcelWriter(excel) as xw:
        for nama, data in (("Ringkasan", agregat), ("Per_instance", per), ("Tuning_ringkasan", tr),
                           ("Tuning_semua", tun), ("Semua_ulangan", df), ("Contoh_terbaik", contoh),
                           ("Riwayat", pd.DataFrame(sejarah)), ("Validasi", pd.DataFrame(audit)),
                           ("Statistik_bersama", statistik), ("Optimum", opt.reset_index()), ("Sumber", provenance)):
            data.to_excel(xw, sheet_name=nama, index=False)
    waktu = datetime.now().astimezone().isoformat(timespec="seconds")
    teks = ["# Laporan hasil TS TBS — Alfan", f"\nDibuat {waktu}. Runtime analisis: Python {platform.python_version()}, pandas {pd.__version__}, NumPy {np.__version__}.",
            "\n## Ruang lingkup dan validasi",
            "Analisis memakai artefak bersama, bukan mengulang eksperimen. Pemeriksaan lulus sebelum keluaran ditulis: 600 tuning (5 konfigurasi × 12 instance × 10 seed 1–10, S1), 1.080 run utama (12 instance × 3 skenario × 30 seed 2026–2055), seluruh kunci unik/lengkap, parameter dan sumber tuning, anggaran tepat, serta seluruh rute tuning/utama/optimum dievaluasi ulang. Cakupan pelanggan tepat sekali, kapasitas maksimum 10 ton, Z, jarak, gap dan pencapaian optimum konsisten. Riwayat mulai evaluasi 1, evaluasi meningkat dan best menurun; terminal identik dengan Z serta eval_terbaik. Riwayat hanya menyimpan perbaikan, sehingga terminal tidak harus di batas anggaran.",
            "\n## 2.4 Teori Tabu Search",
            "TS adalah pencarian lokal berbasis memori jangka pendek: dari solusi saat ini dipilih tetangga admissible terbaik, termasuk langkah yang memperburuk solusi, untuk keluar dari optimum lokal. Tabu melarang pemasukan kembali arc yang baru dihapus selama tenure tertentu. Aspiration mengizinkan langkah tabu jika mengalahkan best-global sebelum kandidat dievaluasi. Best-so-far disimpan terpisah dari current. Mekanisme ini mengurangi siklus, tetapi tidak menjamin optimum global pada anggaran terbatas.",
            "\n## 3.5 Implementasi TS pada TBS",
            "Implementasi `algoritma_alfan_tabu_search.py` memakai permutasi pelanggan dan split decoder bersama (`uas_core.Dekoder`). Solusi awal diacak dengan `random.Random(seed)`; neighborhood relocate, swap, dan 2-opt tanpa kandidat identik/duplikat. Urutan kandidat diacak, ties dipilih reservoir sampling. Arc tabu dibentuk pada giant tour permutasi (termasuk depot), bukan pada batas rute hasil split. Durasi tabu acak antara max(1, tenure−variasi) dan tenure+variasi. Saat semua kandidat tabu, expiry ditunggu tanpa reset atau evaluasi fiktif. Evaluasi kandidat, termasuk tabu dan cache hit, tetap dihitung; pemindaian terakhir boleh parsial karena batas evaluasi.",
            "TBS meminimalkan total jarak (Z dalam km), tanpa penalti jendela waktu dan tanpa skenario S3. Produksi telah dipisahkan menjadi trip penuh 10 ton dan muatan sisa; node hanya TPH bermuatan sisa positif. Optimum eksak dari Held–Karp subset dan partisi subset layak berlaku untuk CVRP muatan sisa ini, bukan bukti optimum SDVRP umum ataupun keseluruhan operasi kebun.",
            f"Parameter aktif: `{params}`; sumber: `{asal}`. Anggaran S1=40.200, S2a=2.000, S2b=5.000 evaluasi per run.",
            "\n## 4.3 Hasil tuning dan eksperimen TS",
            "Tuning memakai grid tenure 3/5/7/10/15 dengan variasi tetap 2. Peringkat sesuai protokol bersama: gap dibulatkan enam desimal, rata-rata gap terkecil, persentase optimum terbesar, lalu evaluasi terbaik rata-rata terkecil. Waktu bukan kriteria pemilihan. Konfigurasi peringkat pertama telah dicocokkan dengan PARAM_TBS TS.",
            tabel(tr), "\n### Seluruh skenario (gap dalam %, waktu dalam detik)", tabel(agregat),
            "\n### Seluruh instance dan skenario", tabel(per),
            "Mean Z hanya diinterpretasikan pada instance yang sama; jarak dasar antarinstance berbeda. Untuk agregasi lintas instance digunakan gap relatif terhadap optimum, bukan perbandingan mean Z mentah.",
            "\n### Konvergensi dan contoh rute",
            "![Konvergensi TS S1](gambar/konvergensi_tabu_search_alfan_kasus_2.png)",
            "Pita menunjukkan rentang run, bukan interval kepercayaan. Nilai sesudah catatan perbaikan terakhir diteruskan sebagai best-so-far hingga anggaran. Contoh terbaik tiap instance/skenario di bawah dipilih berdasarkan Z lalu seed terkecil; rute seri lain dapat berbeda.",
            tabel(contoh[["skenario", "instance", "seed", "Z", "kendaraan", "rute_label"]]),
            "\n### Kelebihan dan kekurangan",
            "Kelebihan: memori tabu dan aspiration memungkinkan eksplorasi non-greedy; neighborhood beragam; evaluator, decoder, dan anggaran yang sama membuat kualitas solusi dapat dianalisis bersama. Pencapaian optimum dan gap pada tabel menunjukkan kualitas aktual pada seed yang diuji, bukan jaminan universal. Kekurangan: pemindaian neighborhood mahal dan dapat terpotong pada budget kecil; tenure dipilih hanya pada grid/protokol ini; tabu giant tour tidak identik dengan arc rute fisik; solusi optimal yang sama tidak berarti jalur pencarian sama. Dispersi nol bukan bukti bahwa semua instance baru akan mudah.",
            "\n## 4.5 Interpretasi statistik bersama",
            "Tidak ada uji statistik baru. Tabel berikut disalin dari `data_laporan_tbs.json`; ringkasan TS agregat dan per-instance telah dicocokkan agar analisis bersama merujuk run yang sama. Friedman menguji perbedaan global algoritma dalam analisis bersama; p kecil tidak otomatis membuktikan TS mengalahkan setiap algoritma. Rank lebih kecil berarti gap lebih baik. Wilcoxon di sini adalah pasangan ACO–TS; arah perbedaan ditunjukkan jumlah blok ACO/TS lebih baik, bukan oleh p saja.",
            tabel(statistik)]
    for row in statistik.itertuples(index=False):
        if row.wilcoxon_ACO_TS_p is None or pd.isna(row.wilcoxon_ACO_TS_p):
            hasil_uji = "p Wilcoxon tidak tersedia; jangan dibaca sebagai bukti beda atau p=1"
        else:
            hasil_uji = ("ada indikasi perbedaan pada ambang nominal 0,05" if row.wilcoxon_ACO_TS_p < .05
                         else "tidak ada bukti cukup untuk perbedaan pada ambang nominal 0,05; ini bukan bukti ekuivalensi")
        teks.append(f"- {row.skenario}: {hasil_uji}. ACO lebih baik {row.ACO_lebih_baik}, sama {row.sama}, TS lebih baik {row.TS_lebih_baik} blok.")
    teks.extend(["P-value belum dikoreksi untuk pengujian berganda; interpretasi bersifat nominal/eksploratif, bukan klaim konfirmatori seluruh pasangan. Blok instance × seed berjumlah 360 per skenario, tetapi bukan 360 dataset independen: hanya 12 instance dasar, masing-masing diulang 30 seed pada struktur/matriks jarak yang sama. Ketergantungan ini membatasi generalisasi dan kekuatan inferensi. Pasangan lain, effect size baru, koreksi baru, dan perubahan protokol tidak ditambahkan.",
                 "\n## Runtime dan keterbatasan reproduksi",
                 "Run tuning dan eksperimen TS baru dijalankan dengan Python 3.14.4 dan 11 proses (cpu_count=12; min(15, cpu_count−1)=11). Run lama algoritma lain menggunakan 15 proses. Waktu pada tabel adalah waktu per run yang tercatat, bukan waktu wall-clock keseluruhan. Runtime baru tidak dibandingkan langsung dengan run lama/algoritma lain yang lingkungan atau konkurensinya berbeda; waktu tuning juga bukan ukuran speedup. Versi runtime analisis dan tanggal pembuatan tercantum di awal; keduanya bukan pengganti metadata runtime eksperimen.",
                 "\n## Referensi teori TS",
                 "- Glover, F. (1989). Tabu Search—Part I. ORSA Journal on Computing, 1(3), 190–206. https://doi.org/10.1287/ijoc.1.3.190\n- Glover, F., & Laguna, M. (1997). Tabu Search. Springer. https://doi.org/10.1007/978-1-4615-6089-0",
                 "\n## Sumber, audit, dan cara pakai",
                 "Jalankan `python kode/analisis_tabu_search_alfan_kasus_2.py` dari akar proyek (atau `python analisis_tabu_search_alfan_kasus_2.py` dari `kode`) hanya setelah semua artefak selesai. Input pickle harus berasal dari runner lokal tepercaya. Tidak ada pencarian atau statistik baru yang dijalankan. Semua angka berasal dari input atau agregasi deskriptifnya; tabel markdown dibulatkan untuk tampilan, Excel mempertahankan presisi numerik.",
                 "Workbook `ringkasan_tabu_search_alfan_kasus_2.xlsx` memuat seluruh run tuning/utama, ringkasan, contoh rute, seluruh riwayat, validasi per run, optimum, statistik bersama, dan hash sumber. Hash mengikat laporan pada input yang digunakan; kode eksperimen/model tetap mengikuti sumber proyek.", tabel(provenance)])
    laporan = HASIL / "laporan_tabu_search_alfan_kasus_2.md"
    laporan.write_text("\n\n".join(teks) + "\n", encoding="utf8")
    print(laporan)
    print(excel)


if __name__ == "__main__":
    main()
