"""Analisis tambahan S3: pengaruh penalti kendala keras di visibility ACO."""
from multiprocessing import Pool
import pandas as pd
import aco, uas_core as uc, vrptw_core as vc
from jalankan_eksperimen import PARAM_ACO

def kerja(a):
    q0, eta, seed = a
    d = vc.baca_excel("Data_Paper_Sun2022.xlsx")
    r = aco.run_aco(d, uc.SKENARIO["S3"], seed, {**PARAM_ACO, "q0": q0, "penalti_di_eta": eta})
    r.pop("_riwayat"); r["q0"] = q0; r["penalti_di_eta"] = eta
    return r

if __name__ == "__main__":
    tugas = [(q0, eta, s) for q0 in (0.9, 0.5) for eta in (True, False) for s in uc.SEEDS]
    with Pool(15) as p:
        df = pd.DataFrame(p.map(kerja, tugas, chunksize=1))
    df.to_excel("hasil/analisis_tambahan_S3_ACO.xlsx", index=False)
    b = 1004.068974358974
    print(df.groupby(["q0", "penalti_di_eta"]).agg(Z_rata=("Z", "mean"), Z_sd=("Z", "std"), Z_max=("Z", "max"),
          capai=("Z", lambda z: 100 * (z < b + 1e-6).mean()), eval_best=("eval_terbaik", "mean"),
          langgar=("pelanggaran_toleransi", "sum")).round(3).to_string())
