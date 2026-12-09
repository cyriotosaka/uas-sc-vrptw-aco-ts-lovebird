"""Pengecekan sebelum deploy. Dijalankan otomatis oleh GitHub Actions, dan sebaiknya juga di laptop
sebelum push:   python cek_deploy.py

Kalau ada yang GAGAL, deploy ke Vercel dibatalkan dan website tetap memakai versi terakhir yang benar.
"""
import ast
import glob
import os
import sys
import traceback
from pathlib import Path

os.chdir(Path(__file__).parent)
sys.path.insert(0, ".")
gagal = []
LOKAL = {Path(f).stem for f in glob.glob("*.py")}
# library yang tersedia di versi web (Python di browser). Lainnya membuat website error.
BOLEH = {"numpy", "pandas", "openpyxl", "plotly"}
DILARANG = {"multiprocessing", "concurrent", "subprocess", "threading", "tkinter", "matplotlib", "scipy", "sklearn",
            "seaborn", "numba", "torch", "tensorflow"}


def cek(judul, fungsi):
    try:
        pesan = fungsi()
        print(f"[ OK ]   {judul}" + (f": {pesan}" if pesan else ""))
    except Exception as e:  # noqa: BLE001
        gagal.append(judul)
        print(f"[GAGAL]  {judul}\n         -> {e}")


def import_modul(path):
    pohon = ast.parse(Path(path).read_text(encoding="utf8"))
    for n in ast.walk(pohon):
        if isinstance(n, ast.Import):
            yield from (a.name.split(".")[0] for a in n.names)
        elif isinstance(n, ast.ImportFrom) and n.module and n.level == 0:
            yield n.module.split(".")[0]


def cek_import():
    pesan = []
    for f in ["ts.py", "lovebird.py"]:
        if not Path(f).exists():
            pesan.append(f"{f} belum ada (dilewati)")
            continue
        for m in set(import_modul(f)):
            if m in DILARANG:
                raise RuntimeError(f"{f} meng-import '{m}'. Library ini tidak bisa jalan di website. "
                                   f"Pindahkan ke script terpisah (misalnya tuning_ts.py), jangan di {f}.")
            if m not in LOKAL and m not in BOLEH and m not in sys.stdlib_module_names:
                raise RuntimeError(f"{f} meng-import '{m}' yang tidak tersedia di website. Yang boleh: "
                                   f"{', '.join(sorted(BOLEH))}, library bawaan Python, dan file .py di folder kode/.")
        pesan.append(f"{f} aman")
    return "; ".join(pesan)


def cek_sintaks():
    for f in glob.glob("*.py"):
        ast.parse(Path(f).read_text(encoding="utf8"), filename=f)
    return f"{len(LOKAL)} file .py"


def cek_daftar():
    import daftar_algoritma as da
    for kode, modul, fungsi in [("TS", "ts.py", "run_ts"), ("LB", "lovebird.py", "run_lb")]:
        if Path(modul).exists() and kode not in da.ALGORITMA:
            raise RuntimeError(f"{modul} ada tetapi tidak terdaftar: {da.BELUM_ADA.get(kode)}. "
                               f"Pastikan ada fungsi {fungsi}(d, sk, seed, params) dan dict PARAM_TERPILIH.")
    return "terdaftar: " + ", ".join(da.ALGORITMA)


def cek_algoritma_jalan():
    import daftar_algoritma as da
    import uas_core as uc
    import vrptw_core as vc
    d = vc.baca_excel("Data_Paper_Sun2022.xlsx")
    sk = uc.SKENARIO["S2a"]
    hasil = []
    for kode in ["TS", "LB"]:
        if kode not in da.ALGORITMA:
            continue
        fungsi, params, _ = da.ALGORITMA[kode]
        r = fungsi(d, sk, 2026, params)
        wajib = {"Z", "rute", "n_evals", "eval_terbaik", "waktu", "pelanggaran_toleransi", "seed", "skenario"}
        kurang = wajib - set(r)
        if kurang:
            raise RuntimeError(f"run_{kode.lower()} harus mengembalikan uc.hasil_standar(...). Kolom kurang: {sorted(kurang)}")
        if r["n_evals"] > sk.anggaran:
            raise RuntimeError(f"{kode} memakai {r['n_evals']} evaluasi, melebihi anggaran S2a ({sk.anggaran}). "
                               f"Semua evaluasi wajib lewat ev.nilai().")
        hasil.append(f"{kode} Z={r['Z']:.2f} ({r['n_evals']} evaluasi)")
    return "; ".join(hasil) or "TS/LB belum ada (dilewati)"


def cek_file_hasil():
    import pandas as pd
    kolom = {"algoritma", "skenario", "seed", "Z", "rute", "eval_terbaik", "pelanggaran_toleransi", "waktu", "n_evals"}
    ada = []
    pemilik = {}                                   # label algoritma -> file yang memuatnya
    for f in sorted(glob.glob("hasil/hasil_*.xlsx")):
        df = pd.read_excel(f)
        alg = Path(f).stem.replace("hasil_", "")
        label = set(df["algoritma"].astype(str)) if "algoritma" in df else set()
        if label != {alg}:
            raise RuntimeError(f"{f} berisi label algoritma {sorted(label)}, padahal nama filenya untuk '{alg}'. "
                               f"Dashboard membaca SEMUA hasil/hasil_*.xlsx, jadi label ganda membuat algoritma dihitung "
                               f"dua kali. Simpan salinan/cadangan di hasil/arsip/, bukan di hasil/.")
        for lb in label:
            if lb in pemilik:
                raise RuntimeError(f"Label '{lb}' ada di dua file: {pemilik[lb]} dan {f}. Simpan salah satunya di hasil/arsip/.")
            pemilik[lb] = f
        kurang = kolom - set(df.columns)
        if kurang:
            raise RuntimeError(f"{f} kekurangan kolom {sorted(kurang)}. Buat ulang dengan jalankan_eksperimen.py.")
        sk = set(df["skenario"])
        if sk != {"S1", "S2a", "S2b", "S3"}:
            raise RuntimeError(f"{f} harus berisi 4 skenario (S1, S2a, S2b, S3), ditemukan {sorted(sk)}.")
        if alg != "G0":
            import uas_core as uc
            seed_wajib = set(uc.SEEDS)
            for s_, g in df.groupby("skenario"):
                seed_ada = set(pd.to_numeric(g["seed"], errors="coerce").dropna().astype(int))
                if len(g) != 30 or seed_ada != seed_wajib:
                    raise RuntimeError(f"{f} skenario {s_}: wajib 30 ulangan dengan seed 2026-2055 (ditemukan {len(g)} "
                                       f"baris). Jangan pakai seed penyetelan (1-10). Jalankan ulang jalankan_eksperimen.py.")
                if (g["n_evals"] > uc.SKENARIO[s_].anggaran).any():
                    raise RuntimeError(f"{f} skenario {s_}: ada ulangan yang melebihi anggaran "
                                       f"{uc.SKENARIO[s_].anggaran} evaluasi. Semua evaluasi wajib lewat ev.nilai().")
        if alg != "G0" and not Path(f"hasil/riwayat_{alg}.pkl").exists():
            raise RuntimeError(f"hasil/riwayat_{alg}.pkl tidak ada. Ikut commit file .pkl yang dibuat jalankan_eksperimen.py.")
        ada.append(f"{alg} ({len(df)} baris)")
    return ", ".join(ada)


def cek_dashboard():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file("app_dashboard.py", default_timeout=300).run()
    if at.exception:
        raise RuntimeError("mode Hasil eksperimen error: " + at.exception[0].message)
    for i in range(len(at.radio[0].options)):
        at.radio[0].set_value(at.radio[0].options[i]).run()
        if at.exception:
            raise RuntimeError(f"skenario {at.radio[0].options[i]} error: " + at.exception[0].message)
    at.sidebar.radio[0].set_value("Simulasi langsung").run()
    at.sidebar.selectbox[0].set_value("S2a").run()
    at.sidebar.number_input[0].set_value(1).run()
    at.sidebar.button[0].click().run()
    if at.exception:
        raise RuntimeError("mode Simulasi langsung error: " + at.exception[0].message)
    return "kedua mode tampil tanpa error"


if __name__ == "__main__":
    print("Pengecekan sebelum deploy\n" + "-" * 60)
    cek("Sintaks semua file .py", cek_sintaks)
    cek("Library di ts.py / lovebird.py", cek_import)
    cek("Pendaftaran algoritma", cek_daftar)
    cek("TS/LB bisa dijalankan (S2a, 1 seed)", cek_algoritma_jalan)
    cek("Format file hasil", cek_file_hasil)
    try:
        import streamlit  # noqa: F401
        cek("Dashboard (kedua mode)", cek_dashboard)
    except ImportError:
        print("[LEWAT]  Dashboard: streamlit belum terpasang (pip install -r requirements.txt)")
    print("-" * 60)
    if gagal:
        print(f"GAGAL: {len(gagal)} pengecekan. Perbaiki dulu sebelum push/merge.")
        sys.exit(1)
    print("SEMUA AMAN. Boleh push.")
