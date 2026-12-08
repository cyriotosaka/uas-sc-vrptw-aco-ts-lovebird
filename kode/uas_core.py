"""Kerangka eksperimen UAS: skenario, evaluator berbatas anggaran, dan baseline G0 / GA0.

Semua algoritma (G0, GA0, ACO, TS, Lovebird) memakai modul ini agar perbandingan adil:
- fungsi objektif Z dan data yang sama (vrptw_core.py hasil UTS),
- prosedur dekode split yang sama,
- penghitung evaluasi fungsi objektif yang sama (anggaran S1, S2, S3).

Antarmuka seragam setiap algoritma:
    run_xxx(d, skenario, seed, params) -> dict (lihat `hasil_standar`)
"""
from __future__ import annotations

import random
import time
from dataclasses import dataclass

import vrptw_core as vc

INF = float("inf")


# ---------------------------------------------------------------------------
# 1. Skenario
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Skenario:
    kode: str
    nama: str
    anggaran: int          # batas jumlah evaluasi fungsi objektif
    penalti_keras: float   # penalti per kunjungan di luar [E_i, L_i] (0 = kendala lunak)


SKENARIO = {
    "S1": Skenario("S1", "Kasus utama", 40_200, 0.0),
    "S2a": Skenario("S2a", "Anggaran terbatas 2.000 evaluasi", 2_000, 0.0),
    "S2b": Skenario("S2b", "Anggaran terbatas 5.000 evaluasi", 5_000, 0.0),
    "S3": Skenario("S3", "Jendela waktu tegas", 40_200, 1_000.0),
}
SEEDS = list(range(2026, 2056))  # 30 seed eksperimen utama


def di_luar_toleransi(tiba: float, E: float, L: float) -> bool:
    """Sama dengan cek_kendala: kunjungan layak bila E_i < A_i < L_i."""
    return not (E < tiba < L)


# ---------------------------------------------------------------------------
# 2. Dekode split cepat (tanpa batas armada, karena n_maks = 13 = jumlah pelanggan)
# ---------------------------------------------------------------------------
class Dekoder:
    def __init__(self, d: vc.DataVRPTW, penalti_keras: float = 0.0):
        self.d, self.P, self.M = d, d.par, penalti_keras
        self.D = d.D.tolist()
        self.q, self.e, self.l = d.q.tolist(), d.e.tolist(), d.l.tolist()
        self.E, self.L, self.s = d.E.tolist(), d.L.tolist(), d.s.tolist()
        self.m_pel = d.n_pel
        if int(self.P["n_maks"]) < self.m_pel:
            raise ValueError("Dekoder cepat mengasumsikan n_maks >= jumlah pelanggan")

    def dekode(self, perm):
        """Z (termasuk penalti keras) dan rute optimal untuk permutasi `perm`."""
        P, D, M = self.P, self.D, self.M
        f1, f2, f3, f4, Q, v, t0 = P["f1"], P["f2"], P["f3"], P["f4"], P["Q"], P["v"], P["t0"]
        tunggu_ok = P["menunggu"]
        m = len(perm)
        V = [INF] * (m + 1)
        Pr = [-1] * (m + 1)
        V[0] = 0.0
        for i in range(m):
            if V[i] == INF:
                continue
            waktu, pos, jarak, denda, puas, muat = t0, 0, 0.0, 0.0, 0.0, 0.0
            for j in range(i, m):
                c = perm[j]
                muat += self.q[c]
                if muat > Q + vc.EPS:
                    break
                jarak += D[pos][c]
                tiba = waktu + D[pos][c] / v
                denda += f3 * max(0.0, self.e[c] - tiba) + f4 * max(0.0, tiba - self.l[c])
                if M and di_luar_toleransi(tiba, self.E[c], self.L[c]):
                    denda += M
                puas += vc.kepuasan(tiba, self.E[c], self.e[c], self.l[c], self.L[c])
                mulai = max(tiba, self.e[c]) if tunggu_ok else tiba
                waktu, pos = mulai + self.s[c], c
                b = V[i] + f1 + f2 * (jarak + D[pos][0]) + denda - puas / self.m_pel
                if b < V[j + 1]:
                    V[j + 1], Pr[j + 1] = b, i
        if V[m] == INF:
            return INF, None
        rute, j = [], m
        while j > 0:
            i = Pr[j]
            rute.append(list(perm[i:j]))
            j = i
        return 1.0 + V[m], rute[::-1]


# ---------------------------------------------------------------------------
# 3. Evaluator berbatas anggaran
# ---------------------------------------------------------------------------
class AnggaranHabis(Exception):
    pass


class Evaluator:
    """Menghitung setiap evaluasi solusi (cache hanya menghemat waktu, tetap dihitung)."""

    def __init__(self, d: vc.DataVRPTW, sk: Skenario):
        self.dek = Dekoder(d, sk.penalti_keras)
        self.anggaran = sk.anggaran
        self.n = 0
        self.cache = {}
        self.best_z, self.best_perm = INF, None
        self.eval_terbaik = 0
        self.riwayat = []          # (evaluasi ke-, Z terbaik) setiap kali membaik

    @property
    def sisa(self) -> int:
        return self.anggaran - self.n

    def nilai(self, perm) -> float:
        if self.n >= self.anggaran:
            raise AnggaranHabis
        self.n += 1
        k = tuple(perm)
        z = self.cache.get(k)
        if z is None:
            z, r = self.dek.dekode(perm)
            z = z if r is not None else 1e12
            self.cache[k] = z
        if z < self.best_z - 1e-9:
            self.best_z, self.best_perm, self.eval_terbaik = z, list(perm), self.n
            self.riwayat.append((self.n, z))
        return z


# ---------------------------------------------------------------------------
# 4. Format hasil standar (satu baris Excel per ulangan)
# ---------------------------------------------------------------------------
def hasil_standar(algoritma: str, d: vc.DataVRPTW, sk: Skenario, seed, rute, n_evals: int,
                  waktu: float, iter_terbaik: int, eval_terbaik: int, riwayat=None, konfigurasi="") -> dict:
    sol = vc.evaluasi(rute, d)
    kunj = [k for x in sol["detail"] for k in x["kunjungan"]]
    langgar = sum(di_luar_toleransi(k["tiba"], d.E[k["pelanggan"]], d.L[k["pelanggan"]]) for k in kunj)
    luar_opt = sum(1 for k in kunj if k["tunggu"] > vc.EPS or k["telat"] > vc.EPS)
    return {
        "algoritma": algoritma, "konfigurasi": konfigurasi, "skenario": sk.kode, "seed": seed,
        "Z": sol["Z"] + sk.penalti_keras * langgar,   # nilai objektif skenario
        "Z_model": sol["Z"],                         # Z model UTS (tanpa penalti keras)
        "biaya": sol["biaya"], "C1": sol["C1"], "C2": sol["C2"], "C3": sol["C3"],
        "kendaraan": sol["n"], "jarak": sol["jarak"], "muatan": 100 * sol["tingkat_muatan"],
        "kepuasan": 100 * sol["F"], "luar_jendela_optimal": luar_opt, "pelanggaran_toleransi": langgar,
        "n_evals": n_evals, "waktu": waktu, "iter_terbaik": iter_terbaik, "eval_terbaik": eval_terbaik,
        "rute": " | ".join("-".join(map(str, [0] + r + [0])) for r in rute),
        "_riwayat": riwayat or [],
    }


# ---------------------------------------------------------------------------
# 5. Baseline G0 (greedy UTS) dan GA0 (GA UTS dengan anggaran evaluasi)
# ---------------------------------------------------------------------------
def run_g0(d, sk: Skenario, seed=None, params=None) -> dict:
    sol = vc.greedy(d)
    n_eval = int(sol["langkah"]["kandidat"].sum())   # jumlah kandidat yang dinilai (84)
    return hasil_standar("G0", d, sk, "-", sol["rute"], n_eval, sol["waktu_komputasi"], 0, 0,
                         konfigurasi="Greedy biaya-tambahan terkecil (UTS)")


def run_ga0(d, sk: Skenario, seed: int, params=None) -> dict:
    """Replikasi persis vc.GA.jalankan (urutan bilangan acak sama), ditambah batas anggaran."""
    P = d.par
    rng = random.Random(seed)
    N, iters_maks = int(P["pop"]), int(P["iterasi"])
    k_turnamen, elit = 3, 2
    ev = Evaluator(d, sk)
    t0 = time.perf_counter()
    pel = list(range(1, d.n_pel + 1))
    pop = [rng.sample(pel, len(pel)) for _ in range(N)]
    fit = [ev.nilai(p) for p in pop]
    iter_terbaik, best = 0, min(fit)
    it = 0
    while it < iters_maks and ev.sisa >= N:
        it += 1
        urut = sorted(range(N), key=fit.__getitem__)
        baru = [pop[i][:] for i in urut[:elit]]
        while len(baru) < N:
            a = pop[min(rng.sample(range(N), k_turnamen), key=fit.__getitem__)]
            b = pop[min(rng.sample(range(N), k_turnamen), key=fit.__getitem__)]
            anak = vc.GA._ox(a, b, rng) if rng.random() < P["pc"] else a[:]
            if rng.random() < P["pm"]:
                anak = vc.GA._mutasi(anak, rng)
            baru.append(anak)
        pop = baru
        fit = [ev.nilai(p) for p in pop]
        if min(fit) < best - 1e-9:
            best, iter_terbaik = min(fit), it
    _, rute = ev.dek.dekode(ev.best_perm)
    return hasil_standar("GA0", d, sk, seed, rute, ev.n, time.perf_counter() - t0, iter_terbaik,
                         ev.eval_terbaik, ev.riwayat, konfigurasi="GA UTS: pop 200, Pc 0,9, Pm 0,1")
