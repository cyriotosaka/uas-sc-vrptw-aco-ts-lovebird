"""Ant Colony Optimization untuk VRPTW R-FAPDC (bagian Okky Priscila Putri).

Tiga varian (dipilih lewat params["varian"]):
- "AS"     : Ant System dasar (Dorigo); semua semut menyimpan pheromone Q/Z.
- "ACS"    : Ant Colony System (Dorigo & Gambardella, 1997); aturan pseudo-random
             proportional q0, pembaruan lokal, pembaruan global oleh semut terbaik.
- "ACS+LS" : ACS + pencarian lokal 2-opt pada semut terbaik setiap iterasi.

Konstruksi solusi: semut membangun rute titik demi titik. Kandidat hanya pelanggan
yang muat di sisa kapasitas; bila tidak ada, kendaraan kembali ke depot dan kendaraan baru
dibuka. Visibility memuat jarak, denda jendela waktu, dan (pada S3) penalti kendala keras:
    eta_ij = 1 / (f2*d_ij + f3*tunggu_j + f4*telat_j + M*[A_j di luar (E_j, L_j)] + 1)
Urutan kunjungan semut lalu dipecah ulang dengan dekode split yang sama dengan GA,
sehingga semua algoritma dinilai dengan fungsi Z yang sama. Setiap solusi semut dan setiap
tetangga 2-opt dihitung sebagai satu evaluasi fungsi objektif.
"""
from __future__ import annotations

import random
import time

import uas_core as uc

PARAM_BAWAAN = dict(varian="ACS", n_semut=20, alpha=1.0, beta=3.0, rho=0.1, q0=0.9, xi=0.1, Q=1.0,
                    penalti_di_eta=True)  # False: penalti S3 hanya di fungsi objektif, tidak di visibility


class ACO:
    def __init__(self, d, sk: uc.Skenario, params: dict | None = None):
        self.d, self.sk = d, sk
        self.p = {**PARAM_BAWAAN, **(params or {})}
        P = d.par
        self.P = P
        self.n = d.n_pel
        self.D = d.D.tolist()
        self.q, self.e, self.l = d.q.tolist(), d.e.tolist(), d.l.tolist()
        self.E, self.L, self.s = d.E.tolist(), d.L.tolist(), d.s.tolist()

    # -- konstruksi satu semut ------------------------------------------------
    def _biaya_langkah(self, pos, c, waktu):
        P = self.P
        tiba = waktu + self.D[pos][c] / P["v"]
        b = (P["f2"] * self.D[pos][c] + P["f3"] * max(0.0, self.e[c] - tiba)
             + P["f4"] * max(0.0, tiba - self.l[c]))
        if self.p["penalti_di_eta"] and self.sk.penalti_keras and uc.di_luar_toleransi(tiba, self.E[c], self.L[c]):
            b += self.sk.penalti_keras
        return b, tiba

    def _bangun(self, tau, rng):
        P, p = self.P, self.p
        a, bta, acs = p["alpha"], p["beta"], p["varian"] != "AS"
        sisa = set(range(1, self.n + 1))
        urutan = []
        pos, waktu, muat = 0, P["t0"], 0.0
        while sisa:
            calon = [c for c in sisa if muat + self.q[c] <= P["Q"] + 1e-9]
            if not calon:                                  # kendaraan penuh -> kembali ke depot
                pos, waktu, muat = 0, P["t0"], 0.0
                continue
            bobot, tiba_c = [], {}
            for c in calon:
                b, tiba = self._biaya_langkah(pos, c, waktu)
                tiba_c[c] = tiba
                bobot.append((tau[pos][c] ** a) * ((1.0 / (b + 1.0)) ** bta))
            if acs and rng.random() < p["q0"]:             # eksploitasi (ACS)
                j = calon[max(range(len(calon)), key=bobot.__getitem__)]
            else:                                          # roulette wheel
                r, acc, tot = rng.random() * sum(bobot), 0.0, None
                j = calon[-1]
                for c, w in zip(calon, bobot):
                    acc += w
                    if acc >= r:
                        j = c
                        break
            if acs:                                        # pembaruan pheromone lokal ACS
                tau[pos][j] = (1 - p["xi"]) * tau[pos][j] + p["xi"] * self.tau0
            tiba = tiba_c[j]
            mulai = max(tiba, self.e[j]) if P["menunggu"] else tiba
            waktu, pos, muat = mulai + self.s[j], j, muat + self.q[j]
            urutan.append(j)
            sisa.remove(j)
        return urutan

    @staticmethod
    def _sisi(rute):
        for r in rute:
            jalur = [0] + r + [0]
            for u, v in zip(jalur, jalur[1:]):
                yield u, v

    def _two_opt(self, perm, z, ev):
        """2-opt first-improvement pada urutan kunjungan (setiap tetangga = 1 evaluasi)."""
        m = len(perm)
        membaik = True
        while membaik:
            membaik = False
            for i in range(m - 1):
                for j in range(i + 1, m):
                    calon = perm[:i] + perm[i:j + 1][::-1] + perm[j + 1:]
                    zc = ev.nilai(calon)
                    if zc < z - 1e-9:
                        perm, z, membaik = calon, zc, True
                        break
                if membaik:
                    break
        return perm, z

    # -- loop utama -------------------------------------------------------------
    def jalankan(self, seed: int) -> dict:
        p, rng = self.p, random.Random(seed)
        ev = uc.Evaluator(self.d, self.sk)
        t0 = time.perf_counter()
        nn = self.n + 1
        # tau0 dari solusi greedy (Dorigo & Gambardella, 1997); greedy tidak dihitung sebagai evaluasi
        z_g = uc.run_g0(self.d, self.sk)["Z"]
        if p["varian"] == "AS":
            self.tau0 = p["n_semut"] / z_g
        else:
            self.tau0 = 1.0 / (self.n * z_g)
        tau = [[self.tau0] * nn for _ in range(nn)]
        it, iter_terbaik, best = 0, 0, float("inf")
        try:
            while ev.sisa > 0:
                it += 1
                semut = []
                for _ in range(p["n_semut"]):
                    perm = self._bangun(tau, rng)
                    semut.append((ev.nilai(perm), perm))
                z_it, perm_it = min(semut)
                if p["varian"] == "ACS+LS":
                    perm_it, z_it = self._two_opt(perm_it, z_it, ev)
                if ev.best_z < best - 1e-9:
                    best, iter_terbaik = ev.best_z, it
                # pembaruan pheromone global
                if p["varian"] == "AS":
                    for row in tau:
                        for k in range(nn):
                            row[k] *= (1 - p["rho"])
                    for z, perm in semut:
                        _, rute = ev.dek.dekode(perm)
                        for u, v in self._sisi(rute):
                            tau[u][v] += p["Q"] / z
                else:
                    _, rute = ev.dek.dekode(ev.best_perm)
                    for u, v in self._sisi(rute):
                        tau[u][v] = (1 - p["rho"]) * tau[u][v] + p["rho"] / ev.best_z
        except uc.AnggaranHabis:
            if ev.best_z < best - 1e-9:
                iter_terbaik = it
        _, rute = ev.dek.dekode(ev.best_perm)
        konf = (f"{p['varian']}, semut {p['n_semut']}, alpha {p['alpha']:g}, beta {p['beta']:g}, "
                f"rho {p['rho']:g}" + (f", q0 {p['q0']:g}" if p["varian"] != "AS" else ""))
        return uc.hasil_standar("ACO", self.d, self.sk, seed, rute, ev.n, time.perf_counter() - t0,
                                iter_terbaik, ev.eval_terbaik, ev.riwayat, konfigurasi=konf)


def run_aco(d, sk: uc.Skenario, seed: int, params: dict | None = None) -> dict:
    return ACO(d, sk, params).jalankan(seed)
