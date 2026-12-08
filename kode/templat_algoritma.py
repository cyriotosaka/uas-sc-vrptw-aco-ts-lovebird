"""TEMPLAT untuk TS (Alfan) dan Lovebird (Hafidz).

Salin file ini menjadi ts.py (fungsi run_ts) atau lovebird.py (fungsi run_lb),
ganti nama fungsi run_xxx dan label "XXX" ("TS" / "LB"), lalu isi bagian TODO.
Begitu file ada, algoritma otomatis muncul di jalankan_eksperimen.py dan dashboard.
Aturan wajib agar hasil sebanding dengan ACO / GA0 / G0:
1. SEMUA penilaian solusi lengkap (termasuk tetangga local search) lewat ev.nilai(perm).
   perm = list urutan 13 pelanggan (permutasi 1..13), rute dipecah otomatis oleh dekode split.
2. Berhenti saat anggaran habis: ev.nilai() melempar uc.AnggaranHabis.
3. Pakai random.Random(seed), jangan random global.
4. Kembalikan uc.hasil_standar(...) agar kolom Excel seragam.
5. Simpan parameter hasil penyetelan di PARAM_TERPILIH (dipakai eksperimen dan dashboard).
"""
import random
import time

import uas_core as uc

PARAM_BAWAAN = dict()    # TODO: parameter bawaan algoritma kamu
PARAM_TERPILIH = dict()  # TODO: isi dengan konfigurasi peringkat 1 dari: python tuning_umum.py TS/LB
GRID_TUNING = []         # TODO: daftar dict parameter yang dicoba saat penyetelan (lihat tuning_umum.py)


def run_xxx(d, sk: uc.Skenario, seed: int, params: dict | None = None) -> dict:
    p = {**PARAM_BAWAAN, **(params or {})}
    rng = random.Random(seed)
    ev = uc.Evaluator(d, sk)
    t0 = time.perf_counter()
    it, iter_terbaik, best = 0, 0, float("inf")
    pelanggan = list(range(1, d.n_pel + 1))
    try:
        perm = rng.sample(pelanggan, len(pelanggan))   # TODO: solusi/populasi awal
        z = ev.nilai(perm)
        while True:
            it += 1
            # TODO: langkah algoritma (TS: pilih tetangga terbaik non-tabu; LB: seleksi + mutasi + LS)
            calon = perm[:]
            i, j = sorted(rng.sample(range(len(calon)), 2))
            calon[i], calon[j] = calon[j], calon[i]
            zc = ev.nilai(calon)
            if zc < z:
                perm, z = calon, zc
            if ev.best_z < best - 1e-9:
                best, iter_terbaik = ev.best_z, it
    except uc.AnggaranHabis:
        pass
    _, rute = ev.dek.dekode(ev.best_perm)
    return uc.hasil_standar("XXX", d, sk, seed, rute, ev.n, time.perf_counter() - t0,
                            iter_terbaik, ev.eval_terbaik, ev.riwayat, konfigurasi=str(p))


if __name__ == "__main__":   # uji cepat: python templat_algoritma.py
    import vrptw_core as vc
    d = vc.baca_excel("Data_Paper_Sun2022.xlsx")
    r = run_xxx(d, uc.SKENARIO["S2a"], 2026)
    print(r["Z"], r["n_evals"], r["rute"])
