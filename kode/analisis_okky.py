"""Ringkasan hasil, gambar, dan tabel untuk laporan bagian Okky (ACO + baseline)."""
import glob
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import uas_core as uc
import vrptw_core as vc

plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"],
                     "font.size": 11, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#666666", "axes.labelcolor": "#191919",
                     "xtick.color": "#666666", "ytick.color": "#666666"})
WARNA = {"ACO": "#257de0", "GA0": "#f47230", "ACO-ACS": "#00b894", "ACO-AS": "#f2a600", "G0": "#666666"}
LABEL = {"ACO": "ACO terpilih (ACS + 2-opt)", "GA0": "GA0 (GA UTS)", "ACO-ACS": "ACS tanpa 2-opt",
         "ACO-AS": "Ant System dasar", "G0": "G0 (greedy UTS)"}
URUT_SK = ["S1", "S2a", "S2b", "S3"]

df = pd.concat([pd.read_excel(f) for f in glob.glob("hasil/hasil_*.xlsx")], ignore_index=True)
riw = {a: pd.read_pickle(f"hasil/riwayat_{a}.pkl") for a in df["algoritma"].unique()}
bks = df.groupby("skenario")["Z"].min()


def ringkasan(df):
    rows = []
    for (a, sk), g in df.groupby(["algoritma", "skenario"]):
        b = bks[sk]
        best = g.loc[g["Z"].idxmin()]
        rows.append(dict(algoritma=a, skenario=sk, n=len(g), Z_rata=g["Z"].mean(),
                         Z_sd=g["Z"].std() if len(g) > 1 else 0.0, Z_terbaik=g["Z"].min(),
                         Z_terburuk=g["Z"].max(), gap_rata=100 * (g["Z"].mean() - b) / b,
                         capai_bks=100 * (g["Z"] < b + 1e-6).mean(), eval_terbaik_rata=g["eval_terbaik"].mean(),
                         waktu_rata=g["waktu"].mean(), n_evals=g["n_evals"].mean(),
                         pelanggaran_rata=g["pelanggaran_toleransi"].mean(),
                         ulangan_layak=100 * (g["pelanggaran_toleransi"] == 0).mean(),
                         kendaraan=best["kendaraan"], jarak=best["jarak"], muatan=best["muatan"],
                         kepuasan=best["kepuasan"], biaya=best["biaya"], C3=best["C3"], rute=best["rute"]))
    r = pd.DataFrame(rows)
    r["skenario"] = pd.Categorical(r["skenario"], URUT_SK)
    return r.sort_values(["skenario", "Z_rata"])


R = ringkasan(df)
with pd.ExcelWriter("hasil/ringkasan_okky.xlsx") as xw:
    R.to_excel(xw, sheet_name="Ringkasan", index=False)
    df.to_excel(xw, sheet_name="Semua_ulangan", index=False)
    pd.DataFrame({"skenario": bks.index, "Z_terbaik_diketahui": bks.values}).to_excel(xw, sheet_name="BKS", index=False)
R.to_json("hasil/ringkasan_okky.json", orient="records", force_ascii=False, indent=1)

# ---- Gambar 2: kurva konvergensi S1 (rata-rata 30 ulangan) --------------------------------
grid = np.unique(np.round(np.logspace(0, np.log10(40200), 300)).astype(int))


def kurva(alg, sk):
    out = []
    for (s, seed), h in riw[alg].items():
        if s != sk or not h:
            continue
        ev = np.array([x[0] for x in h]); z = np.array([x[1] for x in h])
        idx = np.searchsorted(ev, grid, side="right") - 1
        y = np.where(idx >= 0, z[np.clip(idx, 0, None)], np.nan)
        out.append(y)
    return np.nanmean(np.array(out), axis=0)


fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=200)
b = bks["S1"]
for a in ["ACO", "ACO-ACS", "ACO-AS", "GA0"]:
    y = 100 * (kurva(a, "S1") - b) / b
    ax.plot(grid, y, color=WARNA[a], lw=2, label=LABEL[a])
g0 = 100 * (df[(df.algoritma == "G0") & (df.skenario == "S1")]["Z"].iloc[0] - b) / b
ax.axhline(g0, color="#666666", lw=1.2, ls="--")
ax.text(1.2, g0 + 0.15, "G0 (greedy UTS)", fontsize=9.5, color="#666666")
ax.set_xscale("log"); ax.set_xlim(1, 40200)
ax.set_ylim(0, max(6.0, g0 + 1))
ax.set_xlabel("Jumlah evaluasi fungsi objektif (skala log)")
ax.set_ylabel("Gap rata-rata terhadap Z terbaik (%)")
ax.grid(axis="y", color="#e6e6e6", lw=0.8)
for x in (2000, 5000):
    ax.axvline(x, color="#bbbbbb", lw=0.8, ls=":")
    ax.text(x, ax.get_ylim()[1] * 0.97, f"{x:,}".replace(",", "."), ha="center", fontsize=8.5, color="#666666")
ax.legend(frameon=False, fontsize=9.5, loc="lower left")
fig.tight_layout()
fig.savefig("hasil/gambar/konvergensi_S1.png"); plt.close(fig)

# ---- Gambar 3: sebaran Z pada S2a dan S2b ------------------------------------------
fig, axs = plt.subplots(1, 2, figsize=(7.2, 3.8), dpi=200, sharey=False)
algs = ["ACO", "ACO-ACS", "ACO-AS", "GA0"]
rng = np.random.default_rng(0)
for ax, sk, judul in zip(axs, ["S2a", "S2b"], ["S2a: 2.000 evaluasi", "S2b: 5.000 evaluasi"]):
    for k, a in enumerate(algs):
        z = df[(df.algoritma == a) & (df.skenario == sk)]["Z"].to_numpy()
        ax.scatter(k + rng.uniform(-0.18, 0.18, len(z)), z, s=16, color=WARNA[a], alpha=0.75, lw=0)
        ax.plot([k - 0.28, k + 0.28], [np.mean(z)] * 2, color="#191919", lw=1.6)
    g0z = df[(df.algoritma == "G0") & (df.skenario == sk)]["Z"].iloc[0]
    ax.axhline(g0z, color="#666666", lw=1.1, ls="--")
    ax.text(len(algs) - 0.5, g0z, "G0", fontsize=9, color="#666666", va="bottom", ha="right")
    ax.set_xticks(range(len(algs)), ["ACO\nterpilih", "ACS tanpa\n2-opt", "Ant\nSystem", "GA0"], fontsize=9.5)
    ax.set_title(judul, fontsize=11)
    ax.grid(axis="y", color="#e6e6e6", lw=0.8)
axs[0].set_ylabel("Nilai Z (30 ulangan; garis = rata-rata)")
fig.tight_layout()
fig.savefig("hasil/gambar/sebaran_S2.png"); plt.close(fig)

# ---- Gambar 4: peta rute solusi terbaik ACO (S1) ------------------------------------
d = vc.baca_excel("Data_Paper_Sun2022.xlsx")
best = df[(df.algoritma == "ACO") & (df.skenario == "S1")].sort_values("Z").iloc[0]
rute = [[int(x) for x in r.split("-")] for r in best["rute"].split(" | ")]
pal = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
fig, ax = plt.subplots(figsize=(6.4, 5.0), dpi=200)
for k, r in enumerate(rute):
    ax.plot(d.lon[r], d.lat[r], color=pal[k], lw=2, zorder=1, label=f"K{k + 1}: " + "-".join(map(str, r)))
ax.scatter(d.lon[1:], d.lat[1:], s=60, color="white", edgecolor="#191919", zorder=3)
for i in range(1, d.n_pel + 1):
    ax.annotate(str(i), (d.lon[i], d.lat[i]), xytext=(5, 5), textcoords="offset points", fontsize=9)
ax.scatter([d.lon[0]], [d.lat[0]], marker="s", s=90, color="#191919", zorder=3)
ax.annotate("Depot", (d.lon[0], d.lat[0]), xytext=(6, -12), textcoords="offset points", fontsize=9.5, weight="bold")
ax.set_xlabel("Bujur"); ax.set_ylabel("Lintang")
ax.legend(frameon=False, fontsize=9, loc="lower left", title="Kendaraan dan rute", title_fontsize=9)
ax.grid(color="#eeeeee", lw=0.8)
fig.tight_layout()
fig.savefig("hasil/gambar/rute_ACO_S1.png"); plt.close(fig)

# ---- data tambahan untuk laporan ----------------------------------------------------
sol = vc.evaluasi([r[1:-1] for r in rute], d)
pd.concat([vc.tabel_rute(sol, d)]).to_json("hasil/rute_ACO_S1.json", orient="records", force_ascii=False)
tun = pd.read_excel("hasil/tuning_aco.xlsx", sheet_name=None)
pd.set_option("display.width", 250)
print("BKS", bks.to_dict())
print(R.drop(columns=["rute"]).round(3).to_string(index=False))
print(vc.tabel_rute(sol, d).to_string(index=False))
print(vc.cek_kendala(sol, d).to_string(index=False))
