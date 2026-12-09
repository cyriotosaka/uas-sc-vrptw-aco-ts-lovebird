"""Eksperimen studi kasus 2 (TBS kelapa sawit, Yuliza dkk., 2025): 12 instance x S1/S2a/S2b x 30 seed.

Cara pakai (dari folder kode):
    python jalankan_tbs.py OPT SM G0 GA0 ACO      # acuan + baseline + ACO
    python jalankan_tbs.py TS                     # Alfan
    python jalankan_tbs.py LB                     # Hafidz
Hasil: hasil_tbs/hasil_<ALG>.xlsx dan hasil_tbs/riwayat_<ALG>.pkl (format kolom sama dengan studi kasus 1,
ditambah kolom instance, Z_opt, gap_opt, capai_opt). OPT = optimum eksak, SM = Saving Matrix (metode paper).
Parameter: dict PARAM_TBS di kasus_tbs.py (hasil tuning_tbs.py); bila kuncinya belum ada dipakai
parameter terpilih studi kasus 1.
"""
import os
import sys
from multiprocessing import Pool

import pandas as pd

import kasus_tbs as kt
import uas_core as uc
from daftar_algoritma import ALGORITMA

N_PROSES = max(1, min(15, (os.cpu_count() or 2) - 1))
FOLDER = "hasil_tbs"


def tabel_optimum():
    f = f"{FOLDER}/optimum.xlsx"
    if os.path.exists(f):
        return pd.read_excel(f).set_index("instance")
    rows = []
    for nama in kt.INSTANCE:
        d = kt.instance(nama)
        o = kt.optimum(d)
        rows.append(dict(instance=nama, n_tph=d.n_pel, muatan_total=round(float(d.q.sum()), 2),
                         Z_opt=round(o["Z"], 6), kendaraan_opt=len(o["rute"]), waktu=o["waktu"],
                         rute_opt=kt.label_rute(d, o["rute"]), rute_node=repr(o["rute"])))
    df = pd.DataFrame(rows)
    df.to_excel(f, index=False)
    return df.set_index("instance")


def _kerja(arg):
    alg, nama, kode_sk, seed = arg
    d = kt.instance(nama)
    sk = kt.SKENARIO[kode_sk]
    if alg == "SM":
        r = kt.run_sm(d, sk)
    else:
        fungsi = ALGORITMA[alg][0]
        params, _ = kt.param_tbs(alg)
        r = fungsi(d, sk, seed, params)
    r["algoritma"] = alg
    r["instance"] = nama
    r["rute_label"] = kt.label_rute(d, [[int(x) for x in t.split("-")[1:-1]] for t in r["rute"].split(" | ")])
    return r


if __name__ == "__main__":
    os.makedirs(FOLDER, exist_ok=True)
    pilih = sys.argv[1:] or ["OPT", "SM", "G0", "GA0", "ACO"]
    opt = tabel_optimum()
    for alg in pilih:
        if alg == "OPT":
            print(opt[["n_tph", "muatan_total", "Z_opt", "kendaraan_opt"]].to_string())
            continue
        if alg != "SM" and alg not in ALGORITMA:
            sys.exit(f"Algoritma {alg} tidak dikenal / belum terdaftar")
        stok = alg not in ("SM", "G0")
        params, sumber = kt.param_tbs(alg) if alg != "SM" else (None, "-")
        print(f"{alg}: parameter = {params} ({sumber})")
        tugas = [(alg, nama, sk, s) for nama in kt.INSTANCE for sk in kt.SKENARIO
                 for s in (uc.SEEDS if stok else [None])]
        with Pool(N_PROSES) as pool:
            hasil = pool.map(_kerja, tugas, chunksize=1)
        riwayat = {(r["instance"], r["skenario"], r["seed"]): r.pop("_riwayat") for r in hasil}
        df = pd.DataFrame(hasil)
        df.insert(1, "instance", df.pop("instance"))
        df["param_sumber"] = sumber
        df["Z_opt"] = df["instance"].map(opt["Z_opt"])
        df["gap_opt"] = 100 * (df["Z"] - df["Z_opt"]) / df["Z_opt"]
        df["capai_opt"] = df["Z"] < df["Z_opt"] + 1e-6
        df.to_excel(f"{FOLDER}/hasil_{alg}.xlsx", index=False)
        pd.to_pickle(riwayat, f"{FOLDER}/riwayat_{alg}.pkl")
        print(alg, "selesai:", len(df), "baris")
        print(df.groupby("skenario").agg(gap_rata=("gap_opt", "mean"), capai_opt=("capai_opt", "mean"),
                                         waktu=("waktu", "mean")).round(4).to_string())
