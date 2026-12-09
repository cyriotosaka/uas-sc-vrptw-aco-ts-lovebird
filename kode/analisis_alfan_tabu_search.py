"""Buat gambar TS aktif tanpa mengubah hasil atau analisis algoritma lain."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import vrptw_core as vc

ROOT = Path(__file__).resolve().parent
HASIL = ROOT / "hasil"
GAMBAR = HASIL / "gambar"


def main():
    df = pd.read_excel(HASIL / "arsip" / "hasil_alfan_tabu_search.xlsx")
    riwayat = pd.read_pickle(HASIL / "arsip" / "riwayat_alfan_tabu_search.pkl")
    if len(df) != 120 or df.duplicated(["skenario", "seed"]).any():
        raise ValueError("Hasil harus memuat 120 run TS unik")
    for sk, budget in {"S1": 40200, "S2a": 2000, "S2b": 5000, "S3": 40200}.items():
        g = df[df.skenario == sk]
        if set(g.seed) != set(range(2026, 2056)) or not (g.n_evals == budget).all():
            raise ValueError(f"Seed atau anggaran tidak sesuai: {sk}")
        for row in g.itertuples():
            h = riwayat[(sk, int(row.seed))]
            if not h or abs(h[-1][1] - row.Z) > 1e-6 or h[-1][0] != row.eval_terbaik:
                raise ValueError(f"Riwayat tidak sesuai: {sk}, {row.seed}")
    GAMBAR.mkdir(exist_ok=True)
    plt.rcParams.update({"font.family": "serif", "font.serif": ["DejaVu Serif"],
                         "font.size": 11, "axes.spines.top": False,
                         "axes.spines.right": False})
    warna = "#6a4ce2"
    s1 = df[df.skenario == "S1"]
    grid = np.unique(np.rint(np.logspace(0, np.log10(40200), 300)).astype(int))
    curves = []
    for seed in sorted(s1.seed):
        h = np.asarray(riwayat[("S1", int(seed))], dtype=float)
        idx = np.searchsorted(h[:, 0], grid, side="right") - 1
        if np.any(idx < 0):
            raise ValueError("Riwayat harus dimulai pada evaluasi 1")
        curves.append(h[idx, 1])
    curves = np.asarray(curves)
    fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=200)
    ax.fill_between(grid, curves.min(axis=0), curves.max(axis=0),
                    color=warna, alpha=0.15, label="Rentang 30 seed")
    ax.plot(grid, curves.mean(axis=0), color=warna, lw=2, label="Rata-rata TS")
    ax.axhline(s1.Z.min(), color="#666666", ls="--", lw=1,
               label=f"Z terbaik ditemukan: {s1.Z.min():.6f}")
    for x in (2000, 5000):
        ax.axvline(x, color="#bbbbbb", lw=0.8, ls=":")
    ax.set(xscale="log", xlim=(1, 40200), xlabel="Jumlah evaluasi fungsi objektif (log)",
           ylabel="Z best-so-far", title="Tabu Search — konvergensi S1 (30 seed)")
    ax.grid(axis="y", alpha=0.25)
    ax.legend(frameon=False, fontsize=8)
    simpan(fig, "konvergensi_S1_alfan_tabu_search.png")

    fig, axes = plt.subplots(1, 2, figsize=(8, 4), dpi=200, sharey=True)
    rng = np.random.default_rng(0)
    for ax, sk, budget in zip(axes, ["S2a", "S2b"], [2000, 5000]):
        z = df[df.skenario == sk].Z.to_numpy()
        ax.scatter(rng.uniform(-0.15, 0.15, len(z)), z, color=warna, alpha=0.65,
                   label="Hasil tiap seed")
        ax.plot([-0.25, 0.25], [z.mean()] * 2, color="#191919", lw=2,
                label=f"Rata-rata: {z.mean():.6f}")
        ax.axhline(df.Z.min(), color="#666666", ls="--", lw=1,
                   label="Z terbaik ditemukan")
        ax.set(xlim=(-0.5, 0.5), xticks=[0], xticklabels=["TS (30 seed)"],
               title=f"{sk}: {budget:,} evaluasi")
        ax.grid(axis="y", alpha=0.25)
        ax.legend(frameon=False, fontsize=7, loc="upper right")
    axes[0].set_ylabel("Nilai Z akhir (lebih kecil lebih baik)")
    simpan(fig, "sebaran_S2_alfan_tabu_search.png")

    d = vc.baca_excel(ROOT / "Data_Paper_Sun2022.xlsx")
    best = s1.sort_values(["Z", "seed"]).iloc[0]
    routes = [[int(x) for x in r.split("-")] for r in best.rute.split(" | ")]
    pelanggan = [x for route in routes for x in route[1:-1]]
    if sorted(pelanggan) != list(range(1, d.n_pel + 1)):
        raise ValueError("Rute tidak mencakup seluruh pelanggan tepat sekali")
    fig, ax = plt.subplots(figsize=(8, 6), dpi=200)
    colors = ["#257de0", "#f47230", "#00b894", "#f2a600", "#6a4ce2"]
    for k, route in enumerate(routes):
        ax.plot(d.lon[route], d.lat[route], color=colors[k % len(colors)], lw=2,
                label=f"K{k + 1}: " + "–".join(map(str, route)))
    ax.scatter(d.lon[1:], d.lat[1:], s=60, color="white", edgecolor="#191919", zorder=3)
    for i in range(1, d.n_pel + 1):
        ax.annotate(str(i), (d.lon[i], d.lat[i]), xytext=(5, 5),
                    textcoords="offset points", fontsize=9)
    ax.scatter(d.lon[0], d.lat[0], marker="s", s=90, color="#191919", zorder=4)
    ax.annotate("Depot", (d.lon[0], d.lat[0]), xytext=(6, -12), textcoords="offset points")
    ax.set(xlabel="Bujur", ylabel="Lintang",
           title=f"Rute terbaik TS S1 — seed {int(best.seed)}\n"
                 f"Z = {best.Z:.6f}; {int(best.kendaraan)} kendaraan; jarak {best.jarak:.1f} km")
    ax.legend(frameon=False, fontsize=8, loc="best")
    ax.grid(alpha=0.2)
    fig.text(0.5, 0.01, "Garis menghubungkan koordinat pelanggan; bukan lintasan jalan sebenarnya.",
             ha="center", fontsize=8)
    simpan(fig, "rute_S1_alfan_tabu_search.png")


def simpan(fig, nama):
    fig.tight_layout(rect=(0, 0.035, 1, 1))
    fig.savefig(GAMBAR / nama)
    plt.close(fig)
    print(GAMBAR / nama)


if __name__ == "__main__":
    main()
