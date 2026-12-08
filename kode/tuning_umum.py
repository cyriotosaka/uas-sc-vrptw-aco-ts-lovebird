"""Penyetelan parameter dengan protokol yang SAMA dengan ACO (Okky), untuk TS dan Lovebird.

Protokol (jangan diubah, supaya adil):
- skenario S1 (anggaran 40.200 evaluasi), seed 1-10 (BUKAN seed eksperimen utama 2026-2055)
- setiap konfigurasi dijalankan 10 kali; peringkat: Z rata-rata terkecil, lalu % capai Z* terbesar,
  lalu rata-rata evaluasi ke solusi terbaik terkecil (sama dengan tuning_aco.py)

Cara pakai:
1. Di ts.py / lovebird.py, buat list GRID_TUNING berisi dict parameter yang mau dicoba, misalnya
       GRID_TUNING = [dict(panjang_tabu=t, n_tetangga=n) for t in (5, 10, 15) for n in (20, 50)]
2. python tuning_umum.py TS        (atau LB)
3. Salin konfigurasi peringkat 1 ke PARAM_TERPILIH di ts.py / lovebird.py.
Hasil: hasil/tuning_<ALG>.xlsx (sheet Ringkasan dan Semua_ulangan)
"""
import importlib
import os
import sys
from multiprocessing import Pool

import pandas as pd

import uas_core as uc
import vrptw_core as vc

MODUL = {"TS": ("ts", "run_ts"), "LB": ("lovebird", "run_lb")}
SEED_TUNING = list(range(1, 11))
N_PROSES = max(1, min(15, (os.cpu_count() or 2) - 1))


def _kerja(arg):
    alg, params, seed = arg
    modul, fungsi = MODUL[alg]
    run = getattr(importlib.import_module(modul), fungsi)
    d = vc.baca_excel("Data_Paper_Sun2022.xlsx")
    r = run(d, uc.SKENARIO["S1"], seed, params)
    r.pop("_riwayat", None)
    return {"konfigurasi": repr(params), **{f"p_{k}": v for k, v in params.items()}, **r}


def ringkas(df):
    bks = df["Z"].min()
    r = df.groupby("konfigurasi", dropna=False).agg(
        Z_rata=("Z", "mean"), Z_sd=("Z", "std"), Z_terbaik=("Z", "min"), Z_terburuk=("Z", "max"),
        capai_bks=("Z", lambda z: (z < bks + 1e-6).mean() * 100),
        eval_terbaik_rata=("eval_terbaik", "mean"), waktu_rata=("waktu", "mean")).reset_index()
    r = r.sort_values(["Z_rata", "capai_bks", "eval_terbaik_rata"], ascending=[True, False, True])
    r.insert(0, "peringkat", range(1, len(r) + 1))
    return r


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in MODUL:
        sys.exit("Pakai: python tuning_umum.py TS   atau   python tuning_umum.py LB")
    alg = sys.argv[1]
    modul = importlib.import_module(MODUL[alg][0])
    grid = getattr(modul, "GRID_TUNING", None)
    if not grid:
        sys.exit(f"Buat dulu GRID_TUNING (list of dict parameter) di {MODUL[alg][0]}.py")
    tugas = [(alg, p, s) for p in grid for s in SEED_TUNING]
    print(f"{alg}: {len(grid)} konfigurasi x {len(SEED_TUNING)} seed = {len(tugas)} run, {N_PROSES} proses paralel")
    with Pool(N_PROSES) as pool:
        semua = pd.DataFrame(pool.map(_kerja, tugas, chunksize=1))
    R = ringkas(semua)
    with pd.ExcelWriter(f"hasil/tuning_{alg}.xlsx") as xw:
        R.to_excel(xw, sheet_name="Ringkasan", index=False)
        semua.drop(columns=["rute"], errors="ignore").to_excel(xw, sheet_name="Semua_ulangan", index=False)
    pd.set_option("display.width", 200, "display.max_colwidth", 80)
    print(R.head(10).round(3).to_string(index=False))
    print(f"\nTersimpan hasil/tuning_{alg}.xlsx. Salin konfigurasi peringkat 1 ke PARAM_TERPILIH:\n  {R.iloc[0]['konfigurasi']}")
