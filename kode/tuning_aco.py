"""Uji pendahuluan (penyetelan parameter) ACO pada skenario S1, 10 ulangan (seed 1-10)."""
import itertools
from multiprocessing import Pool

import pandas as pd

import aco
import uas_core as uc
import vrptw_core as vc

SEED_TUNING = list(range(1, 11))


def _kerja(arg):
    params, seed = arg
    d = vc.baca_excel("Data_Paper_Sun2022.xlsx")
    r = aco.run_aco(d, uc.SKENARIO["S1"], seed, params)
    r.pop("_riwayat")
    return {**{f"p_{k}": v for k, v in params.items()}, **r}


def grid_tahap1():
    g = []
    for b, rho in itertools.product([2, 3, 5], [0.1, 0.3, 0.5]):
        g.append(dict(varian="AS", n_semut=20, beta=b, rho=rho))
        for v, q0 in itertools.product(["ACS", "ACS+LS"], [0.5, 0.9]):
            g.append(dict(varian=v, n_semut=20, beta=b, rho=rho, q0=q0))
    return g


def ringkas(df):
    bks = df["Z"].min()
    kunci = [c for c in df.columns if c.startswith("p_")]
    r = df.groupby(kunci, dropna=False).agg(Z_rata=("Z", "mean"), Z_sd=("Z", "std"), Z_terbaik=("Z", "min"),
                                             Z_terburuk=("Z", "max"),
                                             capai_bks=("Z", lambda z: (z < bks + 1e-6).mean() * 100),
                                             eval_terbaik_rata=("eval_terbaik", "mean"),
                                             waktu_rata=("waktu", "mean")).reset_index()
    return r.sort_values(["Z_rata", "capai_bks", "eval_terbaik_rata"], ascending=[True, False, True])


if __name__ == "__main__":
    tugas = [(p, s) for p in grid_tahap1() for s in SEED_TUNING]
    with Pool(15) as pool:
        df1 = pd.DataFrame(pool.map(_kerja, tugas, chunksize=1))
    r1 = ringkas(df1)
    terbaik = {k[2:]: (v.item() if hasattr(v, "item") else v) for k, v in r1.iloc[0].items() if k.startswith("p_") and pd.notna(v)}
    df1.to_pickle("hasil/_tuning1.pkl")
    print("Terbaik tahap 1:", terbaik)
    # tahap 2: jumlah semut
    grid2 = [{**terbaik, "n_semut": m} for m in (10, 20, 30)]
    with Pool(15) as pool:
        df2 = pd.DataFrame(pool.map(_kerja, [(p, s) for p in grid2 for s in SEED_TUNING], chunksize=1))
    r2 = ringkas(df2)
    with pd.ExcelWriter("hasil/tuning_aco.xlsx") as xw:
        r1.to_excel(xw, sheet_name="Tahap1_ringkasan", index=False)
        r2.to_excel(xw, sheet_name="Tahap2_semut", index=False)
        df1.to_excel(xw, sheet_name="Tahap1_semua_ulangan", index=False)
        df2.to_excel(xw, sheet_name="Tahap2_semua_ulangan", index=False)
    pd.set_option("display.width", 220)
    print(r1.to_string(index=False))
    print(r2.to_string(index=False))
