"""CLI eksperimen Tabu Search; path bawaan relatif terhadap skrip, bukan cwd."""
import argparse
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from model_arsip_alfan_tabu_search import baca_excel, evaluasi, validasi_rute
from algoritma_arsip_alfan_tabu_search import jalankan

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "Data_Paper_Sun2022_arsip_alfan_tabu_search.xlsx"


SKENARIO = {"S1": (40200, 0.0), "S2a": (2000, 0.0),
            "S2b": (5000, 0.0), "S3": (40200, 1000.0)}


def eksperimen(data=DATA, output=ROOT / "hasil", ulangan=30, skenario="S1",
                tenure=7, seed=2026):
    anggaran, penalti = SKENARIO[skenario]
    if ulangan < 1:
        raise ValueError("Jumlah ulangan harus positif")
    data, output = Path(data).resolve(), Path(output).resolve()
    d = baca_excel(data)
    output.mkdir(parents=True, exist_ok=True)
    (output / "gambar").mkdir(exist_ok=True)
    awal = evaluasi(d.rute_awal, d, penalti)
    hasil = []
    for i in range(ulangan):
        sol = jalankan(d, anggaran=anggaran, tenure=tenure, seed=seed + i, penalti_toleransi=penalti)
        hasil.append(sol)
        print(f"Seed {sol['seed']}: Z={sol['Z']:.6f}; kendaraan={sol['kendaraan']}; "
              f"waktu={sol['waktu_detik']:.2f} s", flush=True)
    best = min(hasil, key=lambda s: s["Z"])
    cols = ["seed", "Z", "Z_dasar", "penalti_toleransi", "pelanggaran_toleransi",
            "kendaraan", "jarak", "C1", "C2", "C3", "F",
            "iterasi", "evaluasi", "waktu_detik", "alasan_berhenti"]
    runs = pd.DataFrame([{k: s[k] for k in cols} for s in hasil])
    stats = pd.DataFrame([dict(ulangan=ulangan, Z_terbaik=runs.Z.min(),
                               Z_rata_rata=runs.Z.mean(),
                               Z_std_sampel=runs.Z.std(ddof=1) if ulangan > 1 else float("nan"),
                               waktu_rata_rata_detik=runs.waktu_detik.mean())])
    routes, schedule = [], []
    for i, (r, detail) in enumerate(zip(best["rute"], best["detail"]), 1):
        routes.append(dict(kendaraan=i, rute="-".join(map(str, [0] + r + [0])),
                           muatan=detail["muatan"], jarak=detail["jarak"], kembali=detail["kembali"]))
        schedule.extend(dict(kendaraan=i, **visit) for visit in detail["jadwal"])
    validasi_rute(best["rute"], d)
    checks = pd.DataFrame([
        ("Setiap pelanggan tepat sekali", "Terpenuhi"),
        ("Kapasitas dan batas kendaraan", "Terpenuhi"),
        ("Jendela waktu optimal (lunak)", f"{sum(v['penalti'] > 1e-9 for v in schedule)} kunjungan didenda"),
        ("Jendela toleransi (kepuasan)", f"{sum(not v['dalam_toleransi'] for v in schedule)} kunjungan di luar"),
    ], columns=["Pemeriksaan", "Hasil"])
    config = dict(dataset=str(data), sha256=hashlib.sha256(data.read_bytes()).hexdigest(),
                  algoritma="Tabu Search", solusi_awal="Rute awal paper Tabel 10",
                  skenario=skenario, ulangan=ulangan, anggaran=anggaran, tenure=tenure, seed=seed,
                  penalti_per_kunjungan=penalti, batas_toleransi="E <= tiba <= L",
                  hitungan_evaluasi="1 solusi awal + setiap kandidat, termasuk tabu/cache; audit akhir dikecualikan",
                  tenure_acak=f"{max(1, tenure - 2)} sampai {tenure + 2}",
                  fungsi_objektif=f"C1 + C2 + C3 + (1 - F) + {penalti:g} * N_luar",
                  time_windows="penalti besar (bukan kendala keras)" if penalti else "lunak")
    history = pd.DataFrame([dict(seed=s["seed"], **h) for s in hasil for h in s["riwayat"]])
    metrics = ["Z", "Z_dasar", "penalti_toleransi", "pelanggaran_toleransi",
               "kendaraan", "jarak", "C1", "C2", "C3", "F"]
    before_after = pd.DataFrame([{ "Kondisi": name, **{k: s[k] for k in metrics}}
                                for name, s in [("Rute awal (bukan algoritma pembanding)", awal),
                                                ("Tabu Search terbaik", best)]])
    with pd.ExcelWriter(output / f"Hasil_Tabu_Search_arsip_{skenario}_alfan_tabu_search.xlsx", engine="openpyxl") as writer:
        for name, frame in [("Konfigurasi", pd.DataFrame(config.items(), columns=["Parameter", "Nilai"])),
                            ("Ulangan", runs), ("Statistik", stats), ("Sebelum_Sesudah", before_after),
                            ("Rute_Terbaik", pd.DataFrame(routes)), ("Jadwal", pd.DataFrame(schedule)),
                            ("Cek_Kendala", checks), ("Riwayat", history)]:
            frame.to_excel(writer, sheet_name=name, index=False)
    fig, ax = plt.subplots(figsize=(9, 5))
    for s in hasil:
        h = pd.DataFrame(s["riwayat"])
        ax.step(h.evaluasi, h.Z_terbaik, where="post", alpha=0.65, label=f"Seed {s['seed']}")
    ax.set(xlabel="Evaluasi fungsi objektif", ylabel="Z terbaik (lebih kecil lebih baik)",
           title=f"Konvergensi Tabu Search — {skenario}")
    ax.legend(fontsize=7, ncol=2)
    fig.tight_layout()
    fig.savefig(output / "gambar" / f"konvergensi_arsip_{skenario}_alfan_tabu_search.png", dpi=150)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(9, 6))
    c = d.pelanggan
    for i, r in enumerate(best["rute"], 1):
        pts = c.iloc[[0] + r + [0]]
        ax.plot(pts.Bujur, pts.Lintang, "o-", label=f"Kendaraan {i}")
    for _, row in c.iterrows():
        ax.annotate(str(int(row.Node)), (row.Bujur, row.Lintang))
    ax.set(xlabel="Bujur", ylabel="Lintang", title="Rute Tabu Search (koordinat depot perkiraan)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(output / "gambar" / f"peta_rute_arsip_{skenario}_alfan_tabu_search.png", dpi=150)
    plt.close(fig)
    summary = dict(konfigurasi=config, Z_awal=awal["Z"], Z_terbaik=best["Z"],
                   seed_terbaik=best["seed"], rute=best["rute"],
                   pengurangan_Z_persen=100 * (awal["Z"] - best["Z"]) / awal["Z"])
    (output / f"ringkasan_arsip_{skenario}_alfan_tabu_search.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(stats.to_string(index=False))
    print(f"Hasil tersimpan: {output}")
    return hasil


def semua_skenario(data=DATA, output=ROOT / "hasil", ulangan=30, tenure=7, seed=2026):
    output = Path(output).resolve()
    rows, runs = [], []
    for name, (budget, penalty) in SKENARIO.items():
        hasil = eksperimen(data, output, ulangan, name, tenure, seed)
        frame = pd.read_excel(output / f"Hasil_Tabu_Search_arsip_{name}_alfan_tabu_search.xlsx", sheet_name="Ulangan")
        frame.insert(0, "skenario", name)
        runs.append(frame)
        best = min(hasil, key=lambda s: s["Z"])
        rows.append(dict(skenario=name, anggaran=budget, penalti_per_kunjungan=penalty,
                         Z_terbaik=best["Z"], Z_rata_rata=frame.Z.mean(),
                         Z_std=frame.Z.std(ddof=1), Z_dasar_terbaik=best["Z_dasar"],
                         penalti_tambahan=best["penalti_toleransi"],
                         pelanggaran_terbaik=best["pelanggaran_toleransi"],
                         kendaraan=best["kendaraan"], jarak=best["jarak"], F=best["F"],
                         evaluasi_min=frame.evaluasi.min(), evaluasi_maks=frame.evaluasi.max(),
                         waktu_rata_rata=frame.waktu_detik.mean()))
    summary = pd.DataFrame(rows)
    with pd.ExcelWriter(output / "Ringkasan_Skenario_arsip_gabungan_alfan_tabu_search.xlsx", engine="openpyxl") as writer:
        summary.to_excel(writer, sheet_name="Ringkasan", index=False)
        pd.concat(runs, ignore_index=True).to_excel(writer, sheet_name="Semua_Ulangan", index=False)
    summary.to_csv(output / "Ringkasan_Skenario_arsip_gabungan_alfan_tabu_search.csv", index=False)
    print(summary.to_string(index=False))
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DATA)
    parser.add_argument("--output", type=Path, default=ROOT / "hasil")
    parser.add_argument("--skenario", choices=["semua", *SKENARIO], default="semua")
    for name, default in [("ulangan", 30), ("tenure", 7), ("seed", 2026)]:
        parser.add_argument(f"--{name}", type=int, default=default)
    args = parser.parse_args()
    if args.skenario == "semua":
        semua_skenario(data=args.data, output=args.output, ulangan=args.ulangan,
                       tenure=args.tenure, seed=args.seed)
    else:
        eksperimen(**vars(args))
