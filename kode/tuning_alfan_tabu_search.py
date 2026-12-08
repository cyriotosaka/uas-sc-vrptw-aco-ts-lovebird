"""Tuning khusus TS: S1, 5 tenure x 10 seed; tidak mengubah file Okky."""
from multiprocessing import Pool
from pathlib import Path

import pandas as pd

import algoritma_alfan_tabu_search as ts
import uas_core as uc
import vrptw_core as vc

ROOT = Path(__file__).resolve().parent
SEED_TUNING = list(range(1, 11))


def kerja(arg):
    tenure, seed = arg
    d = vc.baca_excel(ROOT / "Data_Paper_Sun2022.xlsx")
    r = ts.run_ts(d, uc.SKENARIO["S1"], seed, dict(tenure=tenure, variasi=2))
    r.pop("_riwayat")
    return dict(tenure=tenure, variasi=2, **r)


def ringkas(df):
    bks = df.Z.min()
    result = df.groupby(["tenure", "variasi"]).agg(
        Z_rata=("Z", "mean"), Z_sd=("Z", "std"), Z_terbaik=("Z", "min"),
        Z_terburuk=("Z", "max"), capai_bks=("Z", lambda z: 100 * (z < bks + 1e-6).mean()),
        eval_terbaik_rata=("eval_terbaik", "mean"), waktu_rata=("waktu", "mean")).reset_index()
    # Abaikan noise floating point untuk tie-break kualitas yang setara.
    return result.assign(_z=result.Z_rata.round(8)).sort_values(
        ["_z", "capai_bks", "eval_terbaik_rata", "tenure"],
        ascending=[True, False, True, True]).drop(columns="_z")


if __name__ == "__main__":
    tasks = [(t, s) for t in (3, 5, 7, 10, 15) for s in SEED_TUNING]
    with Pool(15) as pool:
        df = pd.DataFrame(pool.map(kerja, tasks, chunksize=1))
    summary = ringkas(df)
    (ROOT / "hasil").mkdir(exist_ok=True)
    with pd.ExcelWriter(ROOT / "hasil" / "tuning_alfan_tabu_search.xlsx") as writer:
        summary.to_excel(writer, sheet_name="Ringkasan", index=False)
        df.to_excel(writer, sheet_name="Semua_ulangan", index=False)
    print(summary.to_string(index=False))
    print("Salin tenure dan variasi baris pertama ke PARAM_TERPILIH di ts.py.", flush=True)
