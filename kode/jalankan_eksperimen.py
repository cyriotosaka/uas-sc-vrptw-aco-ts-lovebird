"""Script eksperimen bersama UAS (S1, S2a, S2b, S3 x 30 seed).

Cara pakai:
    python jalankan_eksperimen.py G0 GA0 ACO          # algoritma tertentu
    python jalankan_eksperimen.py TS                  # setelah Alfan menambahkan run_ts
Hasil: hasil/hasil_<ALGORITMA>.xlsx (format kolom seragam) dan hasil/riwayat_<ALGORITMA>.pkl.

TS dan Lovebird terdaftar otomatis lewat daftar_algoritma.py bila ts.py (run_ts)
dan lovebird.py (run_lb) sudah ada, masing-masing dengan dict PARAM_TERPILIH.
"""
import sys
from multiprocessing import Pool

import pandas as pd

import uas_core as uc
import vrptw_core as vc
from daftar_algoritma import ALGORITMA, BELUM_ADA, PARAM_ACO  # noqa: F401

DATA = "Data_Paper_Sun2022.xlsx"


def _kerja(arg):
    nama, kode_sk, seed = arg
    fungsi, params, _ = ALGORITMA[nama]
    d = vc.baca_excel(DATA)
    r = fungsi(d, uc.SKENARIO[kode_sk], seed, params)
    r["algoritma"] = nama
    return r


if __name__ == "__main__":
    pilih = sys.argv[1:] or list(ALGORITMA)
    for nama in pilih:
        if nama not in ALGORITMA:
            sys.exit(f"Algoritma {nama} belum tersedia: {BELUM_ADA.get(nama, 'nama tidak dikenal')}")
    for nama in pilih:
        stok = ALGORITMA[nama][2]
        tugas = [(nama, sk, s) for sk in uc.SKENARIO for s in (uc.SEEDS if stok else [None])]
        with Pool(15) as pool:
            hasil = pool.map(_kerja, tugas, chunksize=1)
        riwayat = {(r["skenario"], r["seed"]): r.pop("_riwayat") for r in hasil}
        df = pd.DataFrame(hasil)
        df.to_excel(f"hasil/hasil_{nama}.xlsx", index=False)
        pd.to_pickle(riwayat, f"hasil/riwayat_{nama}.pkl")
        print(nama, "selesai:", len(df), "baris")
        print(df.groupby("skenario")["Z"].agg(["mean", "std", "min", "max"]).round(3).to_string())
