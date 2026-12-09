"""Penyetelan parameter pada studi kasus TBS dengan protokol yang SAMA dengan studi kasus 1.

- skenario S1 (40.200 evaluasi), seed 1-10, di SEMUA 12 instance (2 blok x 6 hari)
- peringkat: gap rata-rata terhadap optimum terkecil, lalu % ulangan mencapai optimum terbesar,
  lalu rata-rata evaluasi ke solusi terbaik terkecil
Cara pakai:
    python tuning_tbs.py ACO     # grid sama dengan tuning_aco.py (45 konfigurasi + jumlah semut)
    python tuning_tbs.py TS      # tenure 3/5/7/10/15, variasi 2 (sama dengan tuning Alfan studi kasus 1)
    python tuning_tbs.py LB      # memakai GRID_TUNING di lovebird.py
Hasil: hasil_tbs/tuning_<ALG>.xlsx. Salin konfigurasi peringkat 1 (dicetak di baris terakhir) ke
dict PARAM_TBS di kasus_tbs.py dengan kunci "ACO", "TS", atau "LB".
"""
import importlib
import os
import sys
from multiprocessing import Pool

import pandas as pd

import kasus_tbs as kt

MODUL = {"ACO": ("aco", "run_aco"), "TS": ("ts", "run_ts"), "LB": ("lovebird", "run_lb")}
SEED_TUNING = list(range(1, 11))
N_PROSES = max(1, min(15, (os.cpu_count() or 2) - 1))


def _kerja(arg):
    alg, params, nama, seed = arg
    modul, fungsi = MODUL[alg]
    run = getattr(importlib.import_module(modul), fungsi)
    d = kt.instance(nama)
    r = run(d, kt.SKENARIO["S1"], seed, params)
    r.pop("_riwayat", None)
    # kunci "param" ditaruh SETELAH **r karena hasil run_* juga punya kolom "konfigurasi" (label teks)
    return {**{f"p_{k}": v for k, v in params.items()}, "instance": nama, **r, "param": repr(params)}


def jalankan(alg, grid, opt):
    tugas = [(alg, p, nama, s) for p in grid for nama in kt.INSTANCE for s in SEED_TUNING]
    print(f"{alg}: {len(grid)} konfigurasi x 12 instance x 10 seed = {len(tugas)} run", flush=True)
    with Pool(N_PROSES) as pool:
        df = pd.DataFrame(pool.map(_kerja, tugas, chunksize=4))
    df["Z_opt"] = df["instance"].map(opt)
    df["gap_opt"] = 100 * (df["Z"] - df["Z_opt"]) / df["Z_opt"]
    df["capai_opt"] = (df["Z"] < df["Z_opt"] + 1e-6) * 100.0
    return df


def ringkas(df):
    # gap dibulatkan: selisih ~1e-15 hanyalah galat pembulatan floating point, bukan beda kualitas.
    # Tanpa pembulatan, konfigurasi yang sama-sama 100% mencapai optimum diurutkan secara acak.
    df = df.assign(gap_opt=df["gap_opt"].round(6))
    r = df.groupby("param", dropna=False).agg(
        gap_rata=("gap_opt", "mean"), gap_maks=("gap_opt", "max"), capai_opt=("capai_opt", "mean"),
        eval_terbaik_rata=("eval_terbaik", "mean"), waktu_rata=("waktu", "mean")).reset_index()
    r = r.sort_values(["gap_rata", "capai_opt", "eval_terbaik_rata"], ascending=[True, False, True])
    r.insert(0, "peringkat", range(1, len(r) + 1))
    return r


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in MODUL:
        sys.exit("Pakai: python tuning_tbs.py ACO | TS | LB")
    alg = sys.argv[1]
    os.makedirs("hasil_tbs", exist_ok=True)
    from jalankan_tbs import tabel_optimum
    opt = tabel_optimum()["Z_opt"]
    if alg == "ACO":
        from tuning_aco import grid_tahap1
        if os.path.exists("hasil_tbs/_tuning_ACO_tahap1.pkl"):
            df1 = pd.read_pickle("hasil_tbs/_tuning_ACO_tahap1.pkl")
        else:
            df1 = jalankan(alg, grid_tahap1(), opt)
            df1.to_pickle("hasil_tbs/_tuning_ACO_tahap1.pkl")
        r1 = ringkas(df1)
        terbaik = eval(r1.iloc[0]["param"])
        print("Terbaik tahap 1:", terbaik, flush=True)
        df2 = jalankan(alg, [{**terbaik, "n_semut": m} for m in (10, 20, 30)], opt)
        r2 = ringkas(df2)
        with pd.ExcelWriter("hasil_tbs/tuning_ACO.xlsx") as xw:
            r1.to_excel(xw, sheet_name="Tahap1_ringkasan", index=False)
            r2.to_excel(xw, sheet_name="Tahap2_semut", index=False)
            df1.to_excel(xw, sheet_name="Tahap1_semua_ulangan", index=False)
            df2.to_excel(xw, sheet_name="Tahap2_semua_ulangan", index=False)
        print(r1.head(15).to_string(index=False)); print(r2.to_string(index=False))
        print('PARAM_TBS["ACO"] =', eval(r2.iloc[0]["param"]), "  # salin ke PARAM_TBS di kasus_tbs.py")
    else:
        modul = importlib.import_module(MODUL[alg][0])
        grid = getattr(modul, "GRID_TUNING", None)
        if not grid and alg == "TS":       # grid tuning Alfan di studi kasus 1 (panduan_alfan_tabu_search.md)
            grid = [dict(tenure=t, variasi=2) for t in (3, 5, 7, 10, 15)]
        if not grid:
            sys.exit(f"Buat dulu GRID_TUNING di {MODUL[alg][0]}.py")
        df = jalankan(alg, grid, opt)
        r = ringkas(df)
        with pd.ExcelWriter(f"hasil_tbs/tuning_{alg}.xlsx") as xw:
            r.to_excel(xw, sheet_name="Ringkasan", index=False)
            df.to_excel(xw, sheet_name="Semua_ulangan", index=False)
        print(r.to_string(index=False))
        print(f'PARAM_TBS["{alg}"] = {eval(r.iloc[0]["param"])}   # salin ke PARAM_TBS di kasus_tbs.py')
