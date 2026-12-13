"""Studi kasus 2: distribusi TBS kelapa sawit Blok P dan Blok Q (Yuliza dkk., 2025, CAUCHY 10(2)).

Masalahnya CVRP (hanya kendala kapasitas): setiap titik pengumpulan (TPH) dikunjungi sekali untuk
mengangkut muatan sisa, yaitu produksi harian dikurangi muatan trip penuh 10 ton (Tabel 3 dan 4 paper).
Tujuan: meminimalkan total jarak tempuh (km).

Kasus ini dipetakan ke kerangka VRPTW yang sama (vrptw_core + uas_core) tanpa mengubah kode algoritma:
    f1 = 0 (biaya tetap), f2 = 1 (per km), f3 = f4 = 0 (tanpa denda waktu),
    jendela waktu dibuka lebar sehingga kepuasan F = 1.
Akibatnya Z = C1 + C2 + C3 + (1 - F) = total jarak (km), persis fungsi tujuan paper.

Sumber data (disalin apa adanya dari paper):
    Tabel 1 dan 2  rata-rata produksi harian (ton) per TPH, Senin sampai Sabtu
    Tabel 5 dan 6  matriks jarak (km) pabrik F dan 14 TPH per blok (Google Maps)
    Kapasitas dump truck Q = 10 ton
12 instance = 2 blok x 6 hari. TPH dengan muatan sisa 0 tidak perlu dikunjungi.
"""
from __future__ import annotations

import time
from functools import lru_cache

import numpy as np

import uas_core as uc
import vrptw_core as vc

HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu"]
BLOK = ["P", "Q"]
Q_TRUK = 10.0

# Tabel 1 (Blok P) dan Tabel 2 (Blok Q): produksi rata-rata per hari (ton), kolom Senin..Sabtu
PRODUKSI = {
    "P": [
        [32.79, 39.10, 119.17, 138.21, 119.85, 82.66],
        [87.61, 69.65, 146.48, 149.10, 223.10, 98.31],
        [99.34, 39.88, 41.87, 129.68, 144.01, 221.90],
        [75.53, 35.88, 23.00, 28.13, 55.79, 119.46],
        [80.34, 67.11, 16.52, 12.06, 41.86, 80.74],
        [100.81, 141.73, 73.89, 28.63, 47.27, 72.11],
        [69.88, 133.05, 115.80, 93.33, 22.35, 33.44],
        [70.45, 80.05, 69.58, 104.06, 43.04, 37.37],
        [30.28, 23.44, 53.82, 54.86, 76.32, 31.11],
        [15.28, 16.87, 42.59, 33.96, 40.67, 21.53],
        [11.30, 19.30, 34.21, 20.44, 51.02, 19.16],
        [15.29, 20.95, 37.20, 22.50, 54.54, 15.95],
        [39.11, 32.77, 49.64, 31.29, 65.21, 17.05],
        [12.00, 7.47, 6.32, 9.22, 7.61, 9.27],
    ],
    "Q": [
        [67.20, 119.16, 78.98, 102.93, 101.53, 56.13],
        [107.11, 204.65, 118.17, 168.03, 96.59, 62.26],
        [91.37, 197.36, 147.74, 103.16, 57.10, 145.05],
        [112.83, 100.53, 132.13, 117.27, 115.31, 169.41],
        [53.82, 93.33, 121.40, 109.68, 182.33, 154.95],
        [46.21, 137.53, 116.86, 156.41, 100.41, 31.90],
        [83.13, 162.43, 109.08, 128.01, 22.62, 43.58],
        [207.56, 112.11, 88.24, 83.38, 32.05, 69.04],
        [142.57, 71.31, 61.89, 45.90, 96.53, 121.48],
        [76.10, 54.61, 44.20, 73.09, 106.46, 151.70],
        [38.14, 49.08, 47.76, 94.35, 83.91, 128.24],
        [34.08, 37.21, 76.01, 121.34, 84.81, 49.70],
        [5.08, 60.94, 41.81, 83.86, 68.48, 72.79],
        [6.75, 13.26, 3.86, 11.30, 6.01, 12.50],
    ],
}

# Tabel 5 (Blok P) dan Tabel 6 (Blok Q): matriks jarak (km), baris/kolom F, 1..14
JARAK = {
    "P": [
        [0, 38.8, 38.5, 38.2, 37.5, 37.2, 37.1, 37, 35.9, 36.7, 36.8, 36.9, 37.2, 37.5, 37.6],
        [38.8, 0, 0.9, 2, 2.5, 3.1, 3.7, 4.5, 5.2, 5.6, 6, 6.3, 6.5, 6.8, 7.1],
        [38.5, 0.9, 0, 1, 1.6, 2.4, 2.7, 3.5, 4.2, 4.7, 5.1, 5.3, 5.5, 5.8, 6.1],
        [38.2, 2, 1, 0, 0.6, 1.4, 1.7, 2.5, 3.2, 3.7, 4.1, 4.3, 4.5, 4.8, 5.1],
        [37.5, 2.5, 1.6, 0.6, 0, 0.5, 1.2, 2, 2.7, 3.2, 3.5, 3.8, 4, 4.3, 4.6],
        [37.2, 3.1, 2.4, 1.4, 0.5, 0, 0.7, 1.5, 2.1, 2.6, 3, 3.2, 3.5, 3.8, 4.1],
        [37.1, 3.7, 2.7, 1.7, 1.2, 0.7, 0, 0.8, 1.4, 1.9, 2.3, 2.5, 2.8, 3.1, 3.4],
        [37, 4.5, 3.5, 2.5, 2, 1.5, 0.8, 0, 0.7, 1.2, 1.5, 1.8, 2, 2.3, 2.6],
        [35.9, 5.2, 4.2, 3.2, 2.7, 2.1, 1.4, 0.7, 0, 0.5, 0.9, 1.1, 1.3, 1.6, 1.9],
        [36.7, 5.6, 4.7, 3.7, 3.2, 2.6, 1.9, 1.2, 0.5, 0, 0.4, 0.6, 0.9, 1.1, 1.4],
        [36.8, 6, 5.1, 4.1, 3.5, 3, 2.3, 1.5, 0.9, 0.4, 0, 0.2, 0.5, 0.8, 1.1],
        [36.9, 6.3, 5.3, 4.3, 3.8, 3.2, 2.5, 1.8, 1.1, 0.6, 0.2, 0, 0.2, 0.5, 0.8],
        [37.2, 6.5, 5.5, 4.5, 4, 3.5, 2.8, 2, 1.3, 0.9, 0.5, 0.2, 0, 0.3, 0.6],
        [37.5, 6.8, 5.8, 4.8, 4.3, 3.8, 3.1, 2.3, 1.6, 1.1, 0.8, 0.5, 0.3, 0, 0.3],
        [37.6, 7.1, 6.1, 5.1, 4.6, 4.1, 3.4, 2.6, 1.9, 1.4, 1.1, 0.8, 0.6, 0.3, 0],
    ],
    "Q": [
        [0, 38.6, 38.4, 38.2, 38, 37.7, 37.4, 37.1, 36.8, 37, 37.2, 37.4, 37.6, 37.8, 37.6],
        [38.6, 0, 0.9, 2, 3, 4, 5, 5.9, 6.7, 7.6, 8.3, 9, 9.7, 10.3, 10.6],
        [38.4, 0.9, 0, 1, 2.1, 3.1, 4.1, 5, 5.8, 6.7, 7.5, 8.2, 8.8, 9.4, 9.7],
        [38.2, 2, 1, 0, 1.1, 2.1, 3, 3.9, 4.8, 5.6, 6.4, 7.1, 7.8, 8.4, 8.7],
        [38, 3, 2.1, 1.1, 0, 1, 2, 3, 3.8, 4.6, 5.4, 6.1, 6.7, 7.3, 7.6],
        [37.7, 4, 3.1, 2.1, 1, 0, 1, 1.9, 2.7, 3.5, 4.4, 5.1, 5.7, 6.3, 6.7],
        [37.4, 5, 4.1, 3, 2, 1, 0, 0.9, 1.8, 2.6, 3.4, 4.1, 4.7, 5.3, 5.7],
        [37.1, 5.9, 5, 3.9, 3, 1.9, 0.9, 0, 0.8, 1.7, 2.5, 3.2, 3.8, 4.4, 4.7],
        [36.8, 6.7, 5.8, 4.8, 3.8, 2.7, 1.8, 0.8, 0, 0.8, 1.6, 2.3, 3, 3.5, 3.9],
        [37, 7.6, 6.7, 5.6, 4.6, 3.5, 2.6, 1.7, 0.8, 0, 0.8, 1.5, 2.1, 2.7, 3.1],
        [37.2, 8.3, 7.5, 6.4, 5.4, 4.4, 3.4, 2.5, 1.6, 0.8, 0, 0.7, 1.4, 2, 2.3],
        [37.4, 9, 8.2, 7.1, 6.1, 5.1, 4.1, 3.2, 2.3, 1.5, 0.7, 0, 0.6, 1.2, 1.6],
        [37.6, 9.7, 8.8, 7.8, 6.7, 5.7, 4.7, 3.8, 3, 2.1, 1.4, 0.6, 0, 0.6, 0.9],
        [37.8, 10.3, 9.4, 8.4, 7.3, 6.3, 5.3, 4.4, 3.5, 2.7, 2, 1.2, 0.6, 0, 0.3],
        [37.6, 10.6, 9.7, 8.7, 7.6, 6.7, 5.7, 4.7, 3.9, 3.1, 2.3, 1.6, 0.9, 0.3, 0],
    ],
}

# Hasil yang dilaporkan paper (Tabel 9, 10, 15, 16): total jarak (km) dan jumlah rute per hari
PAPER = {
    ("P", "SM"): [(530.9, 7), (680.0, 9), (749.1, 10), (679.1, 9), (529.5, 7), (676.6, 9)],
    ("Q", "SM"): [(681.5, 9), (610.4, 8), (755.9, 10), (682.0, 9), (681.2, 9), (682.0, 9)],
    ("P", "GA"): [(604.9, 8), (680.6, 9), (749.5, 10), (754.2, 8), (603.9, 8), (752.9, 10)],
    ("Q", "GA"): [(756.9, 10), (685.2, 9), (755.9, 10), (684.5, 9), (682.2, 9), (682.9, 9)],
}

INSTANCE = [f"{b}-{h}" for b in BLOK for h in HARI]          # "P-Senin", ..., "Q-Sabtu"
SKENARIO = {k: uc.SKENARIO[k] for k in ("S1", "S2a", "S2b")}  # S3 (jendela tegas) tidak berlaku: tanpa jendela waktu


def muatan_sisa(blok: str, hari: str) -> dict[int, float]:
    """{nomor TPH: muatan sisa (ton)} = produksi - 10 x jumlah trip penuh (aturan Tabel 3 dan 4 paper)."""
    j = HARI.index(hari)
    sisa = {}
    for i, baris in enumerate(PRODUKSI[blok], start=1):
        prod = baris[j]
        r = round(prod - Q_TRUK * int(prod // Q_TRUK), 2)
        if r > 1e-9:
            sisa[i] = r
    return sisa


@lru_cache(maxsize=None)
def instance(nama: str) -> vc.DataVRPTW:
    """DataVRPTW untuk instance 'P-Senin' dst. Node 0 = pabrik F; node k = TPH ke-k yang punya muatan sisa."""
    blok, hari = nama.split("-")
    sisa = muatan_sisa(blok, hari)
    tph = sorted(sisa)                      # nomor TPH asli, urut
    idx = [0] + tph
    Dfull = np.array(JARAK[blok], dtype=float)
    D = Dfull[np.ix_(idx, idx)]
    n = len(tph)
    besar = 1e6
    par = dict(f1=0.0, f2=1.0, f3=0.0, f4=0.0, Q=Q_TRUK, v=40.0, t0=0.0, pop=200, pc=0.9, pm=0.1,
               iterasi=200, n_maks=n, menunggu=0)
    nol = np.zeros(n + 1)
    d = vc.DataVRPTW(D=D, q=np.array([0.0] + [sisa[i] for i in tph]), e=nol.copy(),
                     l=np.full(n + 1, besar), E=np.full(n + 1, -1.0), L=np.full(n + 1, besar + 1),
                     s=nol.copy(), lat=nol.copy(), lon=nol.copy(), par=par)
    d.tph = tph                             # label TPH asli untuk node 1..n
    d.nama = nama
    return d


def label_rute(d, rute) -> str:
    """Rute dengan label paper, misalnya F-P5-P4-P1-F."""
    b = d.nama[0]
    return " | ".join("-".join(["F"] + [f"{b}{d.tph[c - 1]}" for c in r] + ["F"]) for r in rute)


def jarak_rute(d, r) -> float:
    jalur = [0] + list(r) + [0]
    return float(sum(d.D[a, b] for a, b in zip(jalur, jalur[1:])))


# ---------------------------------------------------------------------------
# Acuan Z*: optimum eksak (Held-Karp per subset + set partitioning, layak karena n <= 14)
# ---------------------------------------------------------------------------
def _tsp_subset(D, q, Q):
    """biaya[mask], urut[mask]: rute terpendek F -> semua node di mask -> F, untuk mask yang muat."""
    n = len(q) - 1
    full = 1 << n
    beban = [0.0] * full
    for m in range(1, full):
        low = (m & -m).bit_length() - 1
        beban[m] = beban[m & (m - 1)] + q[low + 1]
    layak = [m for m in range(1, full) if beban[m] <= Q + 1e-9]
    layak.sort(key=lambda m: bin(m).count("1"))
    INF = float("inf")
    dp = {}                                  # (mask, j) -> (biaya, prev)
    for m in layak:
        bits = [j for j in range(n) if m >> j & 1]
        if len(bits) == 1:
            j = bits[0]
            dp[(m, j)] = (D[0][j + 1], -1)
            continue
        for j in bits:
            pm = m ^ (1 << j)
            best, arg = INF, -1
            for k in bits:
                if k == j:
                    continue
                v = dp.get((pm, k))
                if v is not None and v[0] + D[k + 1][j + 1] < best:
                    best, arg = v[0] + D[k + 1][j + 1], k
            dp[(m, j)] = (best, arg)
    biaya, akhir = {}, {}
    for m in layak:
        best, arg = INF, -1
        for j in range(n):
            if m >> j & 1:
                v = dp[(m, j)][0] + D[j + 1][0]
                if v < best:
                    best, arg = v, j
        biaya[m], akhir[m] = best, arg

    def urutan(m):
        out, j = [], akhir[m]
        while m:
            out.append(j + 1)
            pj = dp[(m, j)][1]
            m ^= 1 << j
            j = pj
        return out[::-1]
    return biaya, urutan


def optimum(d) -> dict:
    """Solusi optimal eksak CVRP: total jarak minimum dan rutenya."""
    t = time.perf_counter()
    D = d.D.tolist()
    q = d.q.tolist()
    n = d.n_pel
    biaya, urutan = _tsp_subset(D, q, d.par["Q"])
    full = (1 << n) - 1
    best = {0: 0.0}
    pil = {}
    for m in range(1, full + 1):
        low = m & -m
        rest = m ^ low
        b, a = float("inf"), 0
        s = rest
        while True:                          # semua submask yang memuat bit terendah
            sub = s | low
            c = biaya.get(sub)
            if c is not None:
                v = c + best[m ^ sub]
                if v < b - 1e-12:
                    b, a = v, sub
            if s == 0:
                break
            s = (s - 1) & rest
        best[m], pil[m] = b, a
    rute, m = [], full
    while m:
        rute.append(urutan(pil[m]))
        m ^= pil[m]
    return dict(Z=best[full], rute=rute, waktu=time.perf_counter() - t)


# ---------------------------------------------------------------------------
# Baseline paper: Saving Matrix (Clarke & Wright, 1964), versi paralel + pengurutan rute
# ---------------------------------------------------------------------------
def saving_matrix(d) -> list[list[int]]:
    n, D, q, Q = d.n_pel, d.D, d.q, d.par["Q"]
    rute = {i: [i] for i in range(1, n + 1)}
    milik = {i: i for i in range(1, n + 1)}
    beban = {i: q[i] for i in range(1, n + 1)}
    sav = sorted(((D[0, i] + D[0, j] - D[i, j], i, j) for i in range(1, n + 1) for j in range(i + 1, n + 1)),
                 key=lambda x: (-round(x[0], 9), x[1], x[2]))
    for s, i, j in sav:
        ri, rj = milik[i], milik[j]
        if ri == rj or beban[ri] + beban[rj] > Q + 1e-9:
            continue
        a, b = rute[ri], rute[rj]
        if a[-1] == i and b[0] == j:
            baru = a + b
        elif a[0] == i and b[-1] == j:
            baru = b + a
        elif a[-1] == i and b[-1] == j:
            baru = a + b[::-1]
        elif a[0] == i and b[0] == j:
            baru = a[::-1] + b
        else:
            continue                          # i atau j bukan ujung rute
        rute[ri], beban[ri] = baru, beban[ri] + beban[rj]
        for c in b:
            milik[c] = ri
        del rute[rj], beban[rj]
    # langkah 5 metode saving matrix: urutkan ulang kunjungan setiap rute (jarak terpendek)
    hasil = []
    for r in rute.values():
        sub = optimum_rute(d, r)
        hasil.append(sub)
    return hasil


def optimum_rute(d, r):
    """Urutan terbaik satu rute (enumerasi Held-Karp kecil)."""
    if len(r) <= 2:
        return list(r)
    import itertools
    if len(r) <= 8:
        return list(min(itertools.permutations(r), key=lambda p: jarak_rute(d, p)))
    return list(r)


def run_sm(d, sk, seed=None, params=None) -> dict:
    t = time.perf_counter()
    rute = saving_matrix(d)
    n = d.n_pel
    return uc.hasil_standar("SM", d, sk, "-", rute, n * (n - 1) // 2, time.perf_counter() - t, 0, 0,
                            konfigurasi="Saving Matrix (Clarke & Wright) + pengurutan rute")


# ---------------------------------------------------------------------------
# Parameter tiap algoritma untuk kasus TBS
# ---------------------------------------------------------------------------
# Diisi dari hasil tuning_tbs.py (baris "PARAM_TBS[...] = ..." di akhir output). Satu baris per algoritma,
# masing-masing diisi oleh penanggung jawabnya. Bila kunci belum ada, dipakai parameter terpilih studi kasus 1.
PARAM_TBS = {
    "ACO": {"varian": "ACS+LS", "n_semut": 30, "beta": 3, "rho": 0.3, "q0": 0.5},   # Okky (tuning_tbs.py ACO)
    "TS": {"tenure": 15, "variasi": 2},    # Alfan (tuning_tbs.py TS)
    "LB": {
        "population": 40,
        "max_loop": 20,
        "elite": 2,
        "p_neighborhood": 0.9,
        "operators": (
            "swap_two",
            "flip",
            "interchange",
            "slide"
        )
    },   # Hafidz (tuning_tbs.py LB)
}


def param_tbs(alg: str):
    """(params, sumber) untuk algoritma `alg` pada kasus TBS."""
    import importlib
    import daftar_algoritma as da
    if alg in PARAM_TBS:
        return PARAM_TBS[alg], "tuning kasus TBS"
    modul = {"TS": "ts", "LB": "lovebird"}.get(alg)
    if modul:
        m = importlib.import_module(modul)
        if getattr(m, "PARAM_TBS", None):
            return m.PARAM_TBS, "tuning kasus TBS"
    return da.ALGORITMA[alg][1], "parameter studi kasus 1 (belum disetel ulang)"
