"""Model VRPTW paper Sun (2022), tanpa algoritma pembanding."""
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

EPS = 1e-9


@dataclass
class DataVRPTW:
    pelanggan: pd.DataFrame
    D: np.ndarray
    par: dict
    rute_awal: list

    @property
    def n(self):
        return len(self.pelanggan) - 1


def baca_excel(path: Path) -> DataVRPTW:
    with pd.ExcelFile(path) as xl:
        p = pd.read_excel(xl, "Parameter")
        par = dict(zip(p["Kode"], p["Nilai"]))
        wajib = ("f1", "f2", "f3", "f4", "Q", "v", "t0", "n_maks", "menunggu")
        par = {k: float(par[k]) for k in wajib}
        c = pd.read_excel(xl, "Pelanggan").sort_values("Node").reset_index(drop=True)
        D = pd.read_excel(xl, "Jarak", index_col=0).to_numpy(float)
        awal = pd.read_excel(xl, "Rute")
    cols = ["Permintaan", "e", "l", "E", "L", "Layanan", "Lintang", "Bujur"]
    if list(c["Node"]) != list(range(len(c))) or len(c) < 2:
        raise ValueError("Node harus berurutan dari depot 0 dan memiliki pelanggan")
    if D.shape != (len(c), len(c)) or not np.isfinite(D).all() or (D < 0).any():
        raise ValueError("Matriks jarak tidak valid")
    if not np.allclose(np.diag(D), 0) or not np.isfinite(c[cols].to_numpy(float)).all():
        raise ValueError("Diagonal jarak atau data pelanggan tidak valid")
    if not all(np.isfinite(v) for v in par.values()):
        raise ValueError("Parameter harus bernilai hingga")
    if par["Q"] <= 0 or par["v"] <= 0 or par["n_maks"] < 1 or par["n_maks"] % 1:
        raise ValueError("Kapasitas, kecepatan, dan batas kendaraan tidak valid")
    if any(par[k] < 0 for k in ("f1", "f2", "f3", "f4")) or par["menunggu"] not in (0, 1):
        raise ValueError("Biaya atau pengaturan menunggu tidak valid")
    if (c["Permintaan"] < 0).any() or (c["Permintaan"] > par["Q"] + EPS).any():
        raise ValueError("Permintaan tidak valid atau melebihi kapasitas")
    if (c["Layanan"] < 0).any() or not ((c.E <= c.e) & (c.e <= c.l) & (c.l <= c.L)).all():
        raise ValueError("Jendela waktu atau layanan tidak valid")
    rute = []
    for _, row in awal.iterrows():
        if str(row["Jenis"]).lower().startswith("awal"):
            rute.append([int(x) for x in str(row["Rute"]).split("-") if int(x) != 0])
    data = DataVRPTW(c, D, par, rute)
    validasi_rute(rute, data)
    return data


def validasi_rute(rute, d):
    if not rute or any(not r for r in rute):
        raise ValueError("Solusi tidak boleh kosong atau memiliki rute kosong")
    if sorted(x for r in rute for x in r) != list(range(1, d.n + 1)):
        raise ValueError("Setiap pelanggan harus dikunjungi tepat sekali")
    if len(rute) > d.par["n_maks"]:
        raise ValueError("Jumlah kendaraan melampaui batas")
    q = d.pelanggan.Permintaan.to_numpy()
    if any(sum(q[x] for x in r) > d.par["Q"] + EPS for r in rute):
        raise ValueError("Kapasitas kendaraan terlampaui")


def kepuasan(a, E, e, l, L):
    if a <= E or a >= L:
        return 0.0
    if a < e:
        return (a - E) / (e - E)
    if a <= l:
        return 1.0
    return (L - a) / (L - l)


def evaluasi_rute(rute, d):
    p, c = d.par, d.pelanggan
    waktu, pos, jarak, penalti, puas = p["t0"], 0, 0.0, 0.0, 0.0
    jadwal = []
    for x in rute:
        jarak += d.D[pos, x]
        tiba = waktu + d.D[pos, x] / p["v"]
        row = c.iloc[x]
        denda = p["f3"] * max(0, row.e - tiba) + p["f4"] * max(0, tiba - row.l)
        f = kepuasan(tiba, row.E, row.e, row.l, row.L)
        mulai = max(tiba, row.e) if p["menunggu"] else tiba
        waktu = mulai + row.Layanan
        jadwal.append(dict(pelanggan=x, tiba=tiba, mulai=mulai, selesai=waktu,
                           penalti=denda, kepuasan=f, dalam_toleransi=row.E <= tiba <= row.L))
        penalti += denda
        puas += f
        pos = x
    jarak += d.D[pos, 0]
    return dict(jarak=float(jarak), penalti=float(penalti), puas=float(puas),
                muatan=float(c.iloc[list(rute)].Permintaan.sum()),
                kembali=float(waktu + d.D[pos, 0] / p["v"]), jadwal=jadwal)


def evaluasi(rute, d, penalti_toleransi=0.0):
    validasi_rute(rute, d)
    detail = [evaluasi_rute(r, d) for r in rute]
    jarak = sum(x["jarak"] for x in detail)
    C1, C2 = len(rute) * d.par["f1"], jarak * d.par["f2"]
    C3 = sum(x["penalti"] for x in detail)
    F = sum(x["puas"] for x in detail) / d.n
    if not np.isfinite(penalti_toleransi) or penalti_toleransi < 0:
        raise ValueError("Penalti toleransi harus hingga dan nonnegatif")
    luar = sum(not k["dalam_toleransi"] for v in detail for k in v["jadwal"])
    tambahan = float(penalti_toleransi * luar)
    dasar = C1 + C2 + C3 + 1 - F
    return dict(rute=[list(r) for r in rute], detail=detail, kendaraan=len(rute),
                jarak=jarak, C1=C1, C2=C2, C3=C3, F=F, Z_dasar=dasar,
                pelanggaran_toleransi=int(luar), penalti_toleransi=tambahan, Z=dasar + tambahan)
