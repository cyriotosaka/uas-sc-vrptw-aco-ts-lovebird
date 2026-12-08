"""Model VRPTW Sun dkk. (2022): fungsi biaya, kepuasan fuzzy, GA, dan algoritma greedy.

Modul ini dipakai bersama oleh notebook `VRPTW_GA_vs_Greedy.ipynb` dan GUI `app_dashboard.py`.
Data hanya berasal dari paper (Tabel 4 sampai 10), dibaca dari berkas Excel berformat
`Data_Paper_Sun2022.xlsx`.
"""
from __future__ import annotations

import random
import time
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

EPS = 1e-9
INF = float("inf")


# ---------------------------------------------------------------------------
# 1. Data
# ---------------------------------------------------------------------------
@dataclass
class DataVRPTW:
    D: np.ndarray            # matriks jarak D_ij (km), node 0 = depot
    q: np.ndarray            # permintaan q_i (ton)
    e: np.ndarray            # awal jendela optimal e_i (jam)
    l: np.ndarray            # akhir jendela optimal l_i (jam)
    E: np.ndarray            # awal jendela toleransi E_i (jam)
    L: np.ndarray            # akhir jendela toleransi L_i (jam)
    s: np.ndarray            # waktu layanan s_i (jam)
    lat: np.ndarray
    lon: np.ndarray
    par: dict                # parameter model dan GA
    rute_awal: list = field(default_factory=list)    # Tabel 10 (sebelum optimasi)
    rute_paper: list = field(default_factory=list)   # Tabel 9 (hasil GA paper)

    @property
    def n_pel(self) -> int:
        return len(self.q) - 1


def _parse_rute(teks) -> list[int]:
    """'0-2-8-1-0' -> [2, 8, 1]"""
    node = [int(x) for x in str(teks).replace(" ", "").split("-") if x != ""]
    return [n for n in node if n != 0]


def baca_excel(sumber) -> DataVRPTW:
    """Membaca berkas Excel (path atau file-like) dengan sheet Parameter, Pelanggan, Jarak, Rute."""
    xl = pd.ExcelFile(sumber)
    kurang = {"Parameter", "Pelanggan", "Jarak"} - set(xl.sheet_names)
    if kurang:
        raise ValueError(f"Sheet wajib tidak ditemukan: {', '.join(sorted(kurang))}")

    p = pd.read_excel(xl, "Parameter")
    par = {str(k).strip(): float(v) for k, v in zip(p["Kode"], p["Nilai"])}
    for k in ["f1", "f2", "f3", "f4", "Q", "v", "t0", "pop", "pc", "pm", "iterasi"]:
        if k not in par:
            raise ValueError(f"Parameter '{k}' tidak ada di sheet Parameter")
    par.setdefault("n_maks", 13)
    par.setdefault("menunggu", 0)

    c = pd.read_excel(xl, "Pelanggan").sort_values("Node").reset_index(drop=True)
    for k in ["Node", "Lintang", "Bujur", "Permintaan", "e", "l", "E", "L", "Layanan"]:
        if k not in c.columns:
            raise ValueError(f"Kolom '{k}' tidak ada di sheet Pelanggan")
    if list(c["Node"]) != list(range(len(c))):
        raise ValueError("Kolom Node harus berurutan 0, 1, 2, ... dengan 0 sebagai depot")

    D = pd.read_excel(xl, "Jarak", index_col=0).to_numpy(dtype=float)
    n = len(c)
    if D.shape != (n, n):
        raise ValueError(f"Matriks jarak berukuran {D.shape}, seharusnya {n} x {n}")
    if not np.allclose(np.diag(D), 0):
        raise ValueError("Diagonal matriks jarak harus 0")

    rute_awal, rute_paper = [], []
    if "Rute" in xl.sheet_names:
        for _, b in pd.read_excel(xl, "Rute").iterrows():
            target = rute_awal if str(b["Jenis"]).strip().lower().startswith("awal") else rute_paper
            target.append(_parse_rute(b["Rute"]))

    d = DataVRPTW(D=D, q=c["Permintaan"].to_numpy(float), e=c["e"].to_numpy(float),
                  l=c["l"].to_numpy(float), E=c["E"].to_numpy(float), L=c["L"].to_numpy(float),
                  s=c["Layanan"].to_numpy(float), lat=c["Lintang"].to_numpy(float),
                  lon=c["Bujur"].to_numpy(float), par=par, rute_awal=rute_awal, rute_paper=rute_paper)
    if (d.q[1:] > par["Q"] + EPS).any():
        raise ValueError("Ada permintaan pelanggan yang melebihi kapasitas kendaraan Q")
    return d


# ---------------------------------------------------------------------------
# 2. Persamaan model (Eq. 1 sampai 7)
# ---------------------------------------------------------------------------
def kepuasan(A, E, e, l, L) -> float:
    """Eq. 4: fungsi keanggotaan trapesium dengan titik E_i, e_i, l_i, L_i."""
    if A <= E or A >= L:
        return 0.0
    if A < e:
        return (A - E) / (e - E)
    if A <= l:
        return 1.0
    return (L - A) / (L - l)


def jalankan_rute(rute, d: DataVRPTW) -> dict:
    """Simulasi satu kendaraan 0 -> rute -> 0. A_ik = waktu tiba."""
    P = d.par
    waktu, pos = P["t0"], 0
    jarak = denda = puas = muatan = 0.0
    kunj = []
    for c in rute:
        jarak += d.D[pos, c]
        tiba = waktu + d.D[pos, c] / P["v"]
        tunggu = max(0.0, d.e[c] - tiba)
        telat = max(0.0, tiba - d.l[c])
        biaya_tw = P["f3"] * tunggu + P["f4"] * telat              # Eq. 3
        denda += biaya_tw
        f = kepuasan(tiba, d.E[c], d.e[c], d.l[c], d.L[c])         # Eq. 4
        puas += f
        muatan += d.q[c]
        mulai = max(tiba, d.e[c]) if P["menunggu"] else tiba
        selesai = mulai + d.s[c]
        kunj.append(dict(pelanggan=c, berangkat=waktu, tiba=tiba, mulai=mulai, selesai=selesai,
                         tunggu=tunggu, telat=telat, denda=biaya_tw, kepuasan=f))
        waktu, pos = selesai, c
    jarak += d.D[pos, 0]
    kembali = waktu + d.D[pos, 0] / P["v"]
    return dict(rute=list(rute), jarak=jarak, denda=denda, puas=puas, muatan=muatan,
                kembali=kembali, kunjungan=kunj)


def evaluasi(daftar_rute, d: DataVRPTW) -> dict:
    """C1, C2, C3, F(A), F'(A), Z untuk satu solusi (Eq. 1 sampai 7)."""
    P = d.par
    det = [jalankan_rute(r, d) for r in daftar_rute]
    n = len(det)
    m = sum(len(r) for r in daftar_rute)
    jarak = sum(x["jarak"] for x in det)
    C1 = n * P["f1"]                                   # Eq. 1
    C2 = jarak * P["f2"]                               # Eq. 2
    C3 = sum(x["denda"] for x in det)                  # Eq. 3
    F = sum(x["puas"] for x in det) / m                # Eq. 5
    muatan = sum(x["muatan"] for x in det)
    return dict(rute=[list(r) for r in daftar_rute], detail=det, n=n, jarak=jarak, C1=C1, C2=C2,
                C3=C3, biaya=C1 + C2 + C3, F=F, F_tak=1 - F, Z=C1 + C2 + C3 + (1 - F),   # Eq. 6, 7
                muatan=muatan, tingkat_muatan=muatan / (n * P["Q"]),
                durasi=sum(x["kembali"] - P["t0"] for x in det))


def cek_kendala(sol: dict, d: DataVRPTW) -> pd.DataFrame:
    """Pemeriksaan kendala Eq. 8 sampai 17."""
    P = d.par
    semua = sorted(c for r in sol["rute"] for c in r)
    mk = max(x["muatan"] for x in sol["detail"])
    kunj = [k for x in sol["detail"] for k in x["kunjungan"]]
    luar = sum(1 for k in kunj if k["tunggu"] > EPS or k["telat"] > EPS)
    luar_tol = sum(1 for k in kunj if not (d.E[k["pelanggan"]] < k["tiba"] < d.L[k["pelanggan"]]))
    ok = lambda b: "Terpenuhi" if b else "Dilanggar"
    return pd.DataFrame([
        ("Eq. 8, 9, 13, 14", "Rute berawal dan berakhir di depot, variabel biner", "Terpenuhi"),
        ("Eq. 10, 11", f"Muatan terbesar {mk:.3f} t <= Q = {P['Q']:.2f} t", ok(mk <= P["Q"] + EPS)),
        ("Eq. 12, 15", "Setiap pelanggan dilayani tepat satu kali", ok(semua == list(range(1, d.n_pel + 1)))),
        ("Eq. 16", f"Jumlah kendaraan {sol['n']} <= {int(P['n_maks'])}", ok(sol["n"] <= P["n_maks"])),
        ("Eq. 17 (lunak)", f"{luar} kunjungan di luar [e_i, l_i], dikenai denda Eq. 3",
         "Terpenuhi" if luar == 0 else "Didenda"),
        ("Toleransi [E_i, L_i]", f"{luar_tol} kunjungan di luar jendela toleransi",
         "Terpenuhi" if luar_tol == 0 else "Kepuasan 0"),
    ], columns=["Kendala", "Keterangan", "Status"])


# ---------------------------------------------------------------------------
# 3. Algoritma greedy (pembanding)
# ---------------------------------------------------------------------------
def greedy(d: DataVRPTW) -> dict:
    """Greedy biaya-tambahan terkecil (nearest neighbour yang memperhitungkan jendela waktu).

    Setiap kendaraan berangkat dari depot. Dari posisi sekarang, pilih pelanggan belum
    terlayani yang muat di sisa kapasitas dan memberi biaya tambahan terkecil:
    f2 * D_ij + denda jendela waktu (Eq. 3) - kepuasan/m. Bila tidak ada yang muat,
    kendaraan kembali ke depot dan kendaraan baru dibuka. Keputusan tidak pernah direvisi.
    """
    t0 = time.perf_counter()
    P = d.par
    sisa = set(range(1, d.n_pel + 1))
    rute_semua, langkah = [], []
    while sisa:
        rute, pos, waktu, muat = [], 0, P["t0"], 0.0
        while True:
            calon = []
            for c in sorted(sisa):
                if muat + d.q[c] > P["Q"] + EPS:
                    continue
                tiba = waktu + d.D[pos, c] / P["v"]
                pen = P["f3"] * max(0.0, d.e[c] - tiba) + P["f4"] * max(0.0, tiba - d.l[c])
                f = kepuasan(tiba, d.E[c], d.e[c], d.l[c], d.L[c])
                calon.append((P["f2"] * d.D[pos, c] + pen - f / d.n_pel, d.D[pos, c], c, tiba))
            if not calon:
                break
            biaya, jrk, c, tiba = min(calon)
            langkah.append(dict(kendaraan=len(rute_semua) + 1, dari=pos, ke=c, jarak=jrk,
                                biaya_tambahan=round(biaya, 3), kandidat=len(calon)))
            rute.append(c)
            sisa.remove(c)
            muat += d.q[c]
            mulai = max(tiba, d.e[c]) if P["menunggu"] else tiba
            waktu, pos = mulai + d.s[c], c
        rute_semua.append(rute)
    sol = evaluasi(rute_semua, d)
    sol["langkah"] = pd.DataFrame(langkah)
    sol["waktu_komputasi"] = time.perf_counter() - t0
    return sol


# ---------------------------------------------------------------------------
# 4. Algoritma genetika
# ---------------------------------------------------------------------------
class GA:
    """GA untuk VRPTW: kromosom permutasi, dekode split (Prins, 2004), OX, mutasi, elitisme."""

    def __init__(self, d: DataVRPTW, turnamen_k: int = 3, elit: int = 2):
        self.d, self.P = d, d.par
        self.k, self.elit = turnamen_k, elit
        self.Dp = d.D.tolist()
        self.qp, self.ep, self.lp = d.q.tolist(), d.e.tolist(), d.l.tolist()
        self.Ep, self.Lp, self.sp = d.E.tolist(), d.L.tolist(), d.s.tolist()

    def _biaya_segmen(self, perm):
        """B[i][j] = biaya satu kendaraan yang melayani perm[i:j] (C1+C2+C3 - F/m)."""
        P, m = self.P, len(perm)
        B = [[INF] * (m + 1) for _ in range(m + 1)]
        for i in range(m):
            waktu, pos, jarak, denda, puas, muat = P["t0"], 0, 0.0, 0.0, 0.0, 0.0
            for j in range(i, m):
                c = perm[j]
                muat += self.qp[c]
                if muat > P["Q"] + EPS:           # Eq. 11
                    break
                jarak += self.Dp[pos][c]
                tiba = waktu + self.Dp[pos][c] / P["v"]
                denda += P["f3"] * max(0.0, self.ep[c] - tiba) + P["f4"] * max(0.0, tiba - self.lp[c])
                puas += kepuasan(tiba, self.Ep[c], self.ep[c], self.lp[c], self.Lp[c])
                mulai = max(tiba, self.ep[c]) if P["menunggu"] else tiba
                waktu, pos = mulai + self.sp[c], c
                B[i][j + 1] = P["f1"] + P["f2"] * (jarak + self.Dp[pos][0]) + denda - puas / self.d.n_pel
        return B

    def dekode(self, perm):
        """Pecah permutasi menjadi rute dengan Z minimum, dengan batas armada n_maks (Eq. 16)."""
        m, K = len(perm), int(self.P["n_maks"])
        B = self._biaya_segmen(perm)
        V = [[INF] * (m + 1) for _ in range(K + 1)]
        Pr = [[-1] * (m + 1) for _ in range(K + 1)]
        V[0][0] = 0.0
        for k in range(1, K + 1):
            for j in range(1, m + 1):
                for i in range(j):
                    if V[k - 1][i] + B[i][j] < V[k][j]:
                        V[k][j], Pr[k][j] = V[k - 1][i] + B[i][j], i
        kb = min(range(1, K + 1), key=lambda k: V[k][m])
        if V[kb][m] == INF:
            return INF, None
        rute, j, k = [], m, kb
        while k > 0:
            i = Pr[k][j]
            rute.append(list(perm[i:j]))
            j, k = i, k - 1
        return 1.0 + V[kb][m], rute[::-1]

    @staticmethod
    def _ox(p1, p2, rng):
        """Order crossover (OX)."""
        m = len(p1)
        a, b = sorted(rng.sample(range(m), 2))
        seg = p1[a:b + 1]
        ada = set(seg)
        isi = [g for g in p2[b + 1:] + p2[:b + 1] if g not in ada]
        anak = [None] * m
        anak[a:b + 1] = seg
        for pos, g in zip(list(range(b + 1, m)) + list(range(a)), isi):
            anak[pos] = g
        return anak

    @staticmethod
    def _mutasi(p, rng):
        """Salah satu dari: tukar dua gen, balik segmen, sisip gen."""
        p = p[:]
        i, j = sorted(rng.sample(range(len(p)), 2))
        jenis = rng.choice(("tukar", "balik", "sisip"))
        if jenis == "tukar":
            p[i], p[j] = p[j], p[i]
        elif jenis == "balik":
            p[i:j + 1] = p[i:j + 1][::-1]
        else:
            p.insert(i, p.pop(j))
        return p

    def jalankan(self, seed: int = 2026, progres=None) -> dict:
        P, rng = self.P, random.Random(seed)
        N, iters = int(P["pop"]), int(P["iterasi"])
        t0 = time.perf_counter()
        cache = {}

        def nilai(perm):
            k = tuple(perm)
            if k not in cache:
                z, r = self.dekode(perm)
                cache[k] = z if r is not None else 1e12
            return cache[k]

        pel = list(range(1, self.d.n_pel + 1))
        pop = [rng.sample(pel, len(pel)) for _ in range(N)]          # populasi awal acak
        fit = [nilai(p) for p in pop]
        ib = min(range(N), key=fit.__getitem__)
        best_z, best_p = fit[ib], pop[ib][:]
        hist_best, hist_mean = [best_z], [sum(fit) / N]
        for it in range(iters):
            urut = sorted(range(N), key=fit.__getitem__)
            baru = [pop[i][:] for i in urut[:self.elit]]                # elitisme
            while len(baru) < N:
                a = pop[min(rng.sample(range(N), self.k), key=fit.__getitem__)]   # turnamen
                b = pop[min(rng.sample(range(N), self.k), key=fit.__getitem__)]
                anak = self._ox(a, b, rng) if rng.random() < P["pc"] else a[:]
                if rng.random() < P["pm"]:
                    anak = self._mutasi(anak, rng)
                baru.append(anak)
            pop = baru
            fit = [nilai(p) for p in pop]
            ib = min(range(N), key=fit.__getitem__)
            if fit[ib] < best_z - 1e-12:
                best_z, best_p = fit[ib], pop[ib][:]
            hist_best.append(best_z)
            hist_mean.append(sum(fit) / N)
            if progres:
                progres(it + 1, iters, best_z)
        _, rute = self.dekode(best_p)
        sol = evaluasi(rute, self.d)
        assert abs(sol["Z"] - best_z) < 1e-6, "Z dekoder tidak sama dengan Z evaluasi"
        sol.update(seed=seed, kromosom=best_p, riwayat_terbaik=hist_best, riwayat_rata=hist_mean,
                   waktu_komputasi=time.perf_counter() - t0)
        return sol


def jalankan_ga_berulang(d: DataVRPTW, ulangan: int = 10, seed_awal: int = 2026, progres=None):
    """Menjalankan GA beberapa kali dengan seed berbeda; mengembalikan (terbaik, semua)."""
    ga = GA(d)
    semua = []
    for r in range(ulangan):
        cb = (lambda it, n, z, r=r: progres(r, ulangan, it, n, z)) if progres else None
        semua.append(ga.jalankan(seed_awal + r, cb))
    return min(semua, key=lambda s: s["Z"]), semua


# ---------------------------------------------------------------------------
# 5. Tabel hasil
# ---------------------------------------------------------------------------
def jam(h: float) -> str:
    m = int(round(h * 60))
    return f"{m // 60:02d}:{m % 60:02d}"


def indikator(sol: dict) -> dict:
    return {
        "Jumlah kendaraan": sol["n"],
        "Biaya tetap C1 (CNY)": sol["C1"],
        "Biaya transportasi C2 (CNY)": sol["C2"],
        "Biaya denda C3 (CNY)": sol["C3"],
        "Total biaya C1+C2+C3 (CNY)": sol["biaya"],
        "Total jarak (km)": sol["jarak"],
        "Tingkat muatan rata-rata (%)": 100 * sol["tingkat_muatan"],
        "Kepuasan F(A) (%)": 100 * sol["F"],
        "Fungsi objektif Z": sol["Z"],
    }


PAPER_LAPOR = {   # angka yang dicetak paper (Tabel 17)
    "sebelum": {"Jumlah kendaraan": 6, "Biaya tetap C1 (CNY)": 900.0, "Biaya transportasi C2 (CNY)": 247.4,
                "Biaya denda C3 (CNY)": 150.0, "Total biaya C1+C2+C3 (CNY)": 1294.4, "Total jarak (km)": 123.7,
                "Tingkat muatan rata-rata (%)": 68.0, "Kepuasan F(A) (%)": 87.9},
    "sesudah": {"Jumlah kendaraan": 5, "Biaya tetap C1 (CNY)": 750.0, "Biaya transportasi C2 (CNY)": 214.4,
                "Biaya denda C3 (CNY)": 110.0, "Total biaya C1+C2+C3 (CNY)": 1074.4, "Total jarak (km)": 107.2,
                "Tingkat muatan rata-rata (%)": 82.0, "Kepuasan F(A) (%)": 88.3},
}


def tabel_rute(sol: dict, d: DataVRPTW) -> pd.DataFrame:
    P = d.par
    baris = []
    for k, x in enumerate(sol["detail"], 1):
        baris.append({"Kendaraan": k, "Rute": "-".join(map(str, [0] + x["rute"] + [0])),
                      "Muatan (t)": round(x["muatan"], 3),
                      "Tingkat muatan (%)": round(100 * x["muatan"] / P["Q"], 1),
                      "Jarak (km)": round(x["jarak"], 2), "Durasi (jam)": round(x["kembali"] - P["t0"], 2),
                      "Biaya tetap": P["f1"], "Biaya transportasi": round(P["f2"] * x["jarak"], 2),
                      "Biaya denda": round(x["denda"], 2),
                      "Total biaya": round(P["f1"] + P["f2"] * x["jarak"] + x["denda"], 2)})
    return pd.DataFrame(baris)


def tabel_jadwal(sol: dict, d: DataVRPTW) -> pd.DataFrame:
    baris = []
    for k, x in enumerate(sol["detail"], 1):
        for v in x["kunjungan"]:
            c = v["pelanggan"]
            status = "Terlalu awal" if v["tunggu"] > EPS else "Terlambat" if v["telat"] > EPS else "Tepat waktu"
            baris.append({"Kendaraan": k, "Pelanggan": c, "Tiba": jam(v["tiba"]), "Mulai": jam(v["mulai"]),
                          "Selesai": jam(v["selesai"]), "Jendela [e,l]": f"{jam(d.e[c])}-{jam(d.l[c])}",
                          "Status": status, "Denda (CNY)": round(v["denda"], 2),
                          "Kepuasan": round(v["kepuasan"], 3)})
    return pd.DataFrame(baris)