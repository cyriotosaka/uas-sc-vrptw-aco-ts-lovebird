"""Script eksperimen bersama UAS (S1, S2a, S2b, S3 x 30 seed).

Cara pakai:
    python jalankan_eksperimen.py G0 GA0 ACO          # algoritma tertentu
    python jalankan_eksperimen.py TS                  # setelah Alfan menambahkan run_ts
Hasil: hasil/hasil_<ALGORITMA>.xlsx (format kolom seragam) dan hasil/riwayat_<ALGORITMA>.pkl.

Untuk menambahkan algoritma baru (TS, Lovebird), buat fungsi
    run_xxx(d, skenario, seed, params) -> uas_core.hasil_standar(...)
lalu daftarkan di ALGORITMA di bawah.
"""
import sys
from multiprocessing import Pool

import pandas as pd

import aco
import uas_core as uc
import vrptw_core as vc

DATA = "Data_Paper_Sun2022.xlsx"

PARAM_ACO = dict(varian="ACS+LS", n_semut=20, alpha=1.0, beta=3.0, rho=0.3, q0=0.9, xi=0.1)

ALGORITMA = {
    # nama: (fungsi, params, stokastik?)
    "G0": (uc.run_g0, None, False),
    "GA0": (uc.run_ga0, None, True),
    "ACO": (aco.run_aco, PARAM_ACO, True),
    # varian pembanding untuk pembahasan ACO (bukan peserta utama)
    "ACO-AS": (aco.run_aco, dict(varian="AS", n_semut=20, beta=2.0, rho=0.1), True),
    "ACO-ACS": (aco.run_aco, dict(varian="ACS", n_semut=20, beta=2.0, rho=0.3, q0=0.5), True),
    # "TS": (ts.run_ts, PARAM_TS, True),          # diisi Alfan
    # "LB": (lovebird.run_lb, PARAM_LB, True),    # diisi Hafidz
}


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
