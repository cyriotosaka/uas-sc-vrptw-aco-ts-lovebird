"""Daftar algoritma bersama untuk jalankan_eksperimen.py dan app_dashboard.py.

TS dan Lovebird terdaftar OTOMATIS bila filenya sudah ada:
- ts.py       wajib punya fungsi run_ts(d, sk, seed, params) dan dict PARAM_TERPILIH
- lovebird.py wajib punya fungsi run_lb(d, sk, seed, params) dan dict PARAM_TERPILIH
"""
import importlib

import aco
import uas_core as uc

PARAM_ACO = dict(varian="ACS+LS", n_semut=20, alpha=1.0, beta=3.0, rho=0.3, q0=0.9, xi=0.1)

# nama: (fungsi, params, stokastik?)
ALGORITMA = {
    "G0": (uc.run_g0, None, False),
    "GA0": (uc.run_ga0, None, True),
    "ACO": (aco.run_aco, PARAM_ACO, True),
    # varian pembanding untuk pembahasan ACO (bukan peserta utama)
    "ACO-AS": (aco.run_aco, dict(varian="AS", n_semut=20, beta=2.0, rho=0.1), True),
    "ACO-ACS": (aco.run_aco, dict(varian="ACS", n_semut=20, beta=2.0, rho=0.3, q0=0.5), True),
}
UTAMA = ["G0", "GA0", "ACO", "TS", "LB"]          # peserta perbandingan utama
NAMA = {"G0": "Greedy (G0, UTS)", "GA0": "GA (GA0, UTS)", "ACO": "Ant Colony Optimization",
        "TS": "Tabu Search", "LB": "Lovebird Algorithm", "ACO-AS": "ACO: Ant System dasar",
        "ACO-ACS": "ACO: ACS tanpa 2-opt"}
PJ = {"ACO": "Okky", "TS": "Alfan", "LB": "Hafidz"}
BELUM_ADA = {}                                    # kode -> alasan (untuk ditampilkan di dashboard)

for kode, modul, fungsi in [("TS", "ts", "run_ts"), ("LB", "lovebird", "run_lb")]:
    try:
        m = importlib.import_module(modul)
        ALGORITMA[kode] = (getattr(m, fungsi), getattr(m, "PARAM_TERPILIH", None), True)
    except ModuleNotFoundError as e:
        if e.name != modul:
            raise
        BELUM_ADA[kode] = f"{modul}.py belum dibuat ({PJ[kode]})"
    except AttributeError as e:
        BELUM_ADA[kode] = f"{modul}.py belum punya fungsi {fungsi}: {e}"
