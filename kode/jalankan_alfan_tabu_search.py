"""Jalankan TS saja lewat runner bersama dan sinkronkan hasil bernama Alfan."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def sinkronkan_hasil():
    """Nama standar dipertahankan untuk dashboard; salinan Alfan identik byte di hasil/arsip/.

    Salinan disimpan di subfolder arsip supaya dashboard dan cek_deploy.py tidak menghitung TS dua kali
    (keduanya membaca semua hasil/hasil_*.xlsx).
    """
    for src, dst in (("hasil_TS.xlsx", "hasil_alfan_tabu_search.xlsx"),
                     ("riwayat_TS.pkl", "riwayat_alfan_tabu_search.pkl")):
        sumber, tujuan = ROOT / "hasil" / src, ROOT / "hasil" / "arsip" / dst
        tujuan.parent.mkdir(parents=True, exist_ok=True)
        if not sumber.is_file():
            raise FileNotFoundError(sumber)
        sementara = tujuan.with_suffix(tujuan.suffix + ".tmp")
        shutil.copy2(sumber, sementara)
        os.replace(sementara, tujuan)


if __name__ == "__main__":
    subprocess.run([sys.executable, str(ROOT / "jalankan_eksperimen.py"), "TS"],
                   cwd=ROOT, check=True)
    sinkronkan_hasil()
    print("Hasil standar dan salinan _alfan_tabu_search sudah tersinkron.")
