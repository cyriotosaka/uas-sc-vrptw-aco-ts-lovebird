"""Tabel dan gambar laporan untuk satu algoritma, dengan format yang SAMA dengan bagian ACO (Okky).

Pakai:  python analisis_algoritma.py TS     (atau LB, atau ACO)
Butuh:  hasil/hasil_<ALG>.xlsx + riwayat_<ALG>.pkl (dari jalankan_eksperimen.py),
        hasil/hasil_GA0.xlsx, hasil/hasil_G0.xlsx (sudah ada), dan opsional hasil/tuning_<ALG>.xlsx.
Varian algoritmamu (opsional) ikut otomatis bila namanya diawali "<ALG>-", misalnya hasil_TS-tanpaAspirasi.xlsx.

Keluaran (padanan laporan Okky bagian 4.2):
  hasil/ringkasan_<ALG>.xlsx  sheet Tuning_top10 (Tabel 8), S1/S2a/S2b/S3 (Tabel 11, 14, 15, 16),
                              Rute_S1 (Tabel 12), Kendala_S1 (Tabel 13), Semua_ulangan
  hasil/gambar/konvergensi_S1_<ALG>.png  (Gambar 2)
  hasil/gambar/rute_<ALG>_S1.png         (Gambar 3)
  hasil/gambar/sebaran_S2_<ALG>.png      (Gambar 4)
Z* dihitung dari SEMUA algoritma yang ada di folder hasil/, sama seperti laporan dan dashboard.
"""
import glob
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import vrptw_core as vc

if len(sys.argv) != 2:
    sys.exit("Pakai: python analisis_algoritma.py TS   (atau LB / ACO)")
ALG = sys.argv[1]

# gaya gambar sama dengan analisis_okky.py
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"],
                     "font.size": 11, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#666666", "axes.labelcolor": "#191919",
                     "xtick.color": "#666666", "ytick.color": "#666666"})
WARNA = {"ACO": "#257de0", "GA0": "#f47230", "TS": "#6a4ce2", "LB": "#008a17", "G0": "#666666"}
WARNA_VARIAN = ["#00b894", "#f2a600", "#ee7fac", "#ec4647"]
NAMA = {"ACO": "ACO terpilih (ACS + 2-opt)", "TS": "Tabu Search terpilih", "LB": "Lovebird terpilih",
        "GA0": "GA0 (GA UTS)", "G0": "G0 (greedy UTS)"}
URUT_SK = ["S1", "S2a", "S2b", "S3"]
KOLOM_TABEL = {"algoritma": "Algoritma", "Z_rata": "Z rata-rata", "Z_sd": "SD", "Z_terbaik": "Z terbaik",
               "Z_terburuk": "Z terburuk", "gap_rata": "Gap rata-rata (%)", "capai_bks": "Capai Z* (%)",
               "eval_terbaik_rata": "Evaluasi ke solusi terbaik", "ulangan_layak": "Ulangan layak (%)",
               "waktu_rata": "Waktu (detik)", "kendaraan": "Kendaraan", "jarak": "Jarak (km)",
               "kepuasan": "Kepuasan (%)", "biaya": "Biaya (CNY)"}

semua = pd.concat([pd.read_excel(f) for f in glob.glob("hasil/hasil_*.xlsx")], ignore_index=True)
bks = semua.groupby("skenario")["Z"].min()
if ALG not in set(semua.algoritma):
    sys.exit(f"hasil/hasil_{ALG}.xlsx belum ada. Jalankan dulu: python jalankan_eksperimen.py {ALG}")
varian = sorted(a for a in semua.algoritma.unique() if a.startswith(ALG + "-"))
ikut = [ALG] + varian + ["GA0", "G0"]
df = semua[semua.algoritma.isin(ikut)].copy()
warna = dict(WARNA, **{v: WARNA_VARIAN[i % 4] for i, v in enumerate(varian)})
label = dict(NAMA, **{v: v for v in varian})
riw = {a: pd.read_pickle(f"hasil/riwayat_{a}.pkl") for a in ikut if a != "G0"}


def ringkasan(g_sk, sk):
    rows = []
    for a, g in g_sk.groupby("algoritma"):
        b = bks[sk]
        best = g.loc[g["Z"].idxmin()]
        rows.append(dict(algoritma=label.get(a, a), Z_rata=g["Z"].mean(), Z_sd=g["Z"].std() if len(g) > 1 else np.nan,
                         Z_terbaik=g["Z"].min(), Z_terburuk=g["Z"].max(), gap_rata=100 * (g["Z"].mean() - b) / b,
                         capai_bks=100 * (g["Z"] < b + 1e-6).mean(),
                         eval_terbaik_rata=g["eval_terbaik"].mean() if len(g) > 1 else np.nan,
                         ulangan_layak=100 * (g["pelanggaran_toleransi"] == 0).mean(), waktu_rata=g["waktu"].mean(),
                         kendaraan=best["kendaraan"], jarak=best["jarak"], kepuasan=best["kepuasan"], biaya=best["biaya"],
                         _urut=ikut.index(a)))
    r = pd.DataFrame(rows).sort_values("_urut").drop(columns="_urut")
    return r.rename(columns=KOLOM_TABEL).round(3)


d = vc.baca_excel("Data_Paper_Sun2022.xlsx")
best = df[(df.algoritma == ALG) & (df.skenario == "S1")].sort_values("Z").iloc[0]
rute = [[int(x) for x in r.split("-")] for r in best["rute"].split(" | ")]
sol = vc.evaluasi([r[1:-1] for r in rute], d)

with pd.ExcelWriter(f"hasil/ringkasan_{ALG}.xlsx") as xw:
    try:
        lembar = pd.read_excel(f"hasil/tuning_{ALG.lower() if ALG == 'ACO' else ALG}.xlsx", sheet_name=None)
        tun = lembar.get("Ringkasan", lembar.get("Tahap1_ringkasan", next(iter(lembar.values()))))
        tun.head(10).round(3).to_excel(xw, sheet_name="Tuning_top10", index=False)
    except FileNotFoundError:
        print(f"(hasil/tuning_{ALG}.xlsx belum ada: jalankan python tuning_umum.py {ALG} untuk Tabel penyetelan)")
    for sk in URUT_SK:
        ringkasan(df[df.skenario == sk], sk).to_excel(xw, sheet_name=sk, index=False)
    vc.tabel_rute(sol, d).to_excel(xw, sheet_name="Rute_S1", index=False)
    vc.cek_kendala(sol, d).to_excel(xw, sheet_name="Kendala_S1", index=False)
    df.to_excel(xw, sheet_name="Semua_ulangan", index=False)
    pd.DataFrame({"skenario": bks.index, "Z_terbaik_diketahui": bks.values}).to_excel(xw, sheet_name="Z_bintang", index=False)

# ---- Gambar: konvergensi S1 ----
grid = np.unique(np.round(np.logspace(0, np.log10(40200), 300)).astype(int))


def kurva(a, sk):
    out = []
    for (s, _), h in riw[a].items():
        if s != sk or not h:
            continue
        ev = np.array([x[0] for x in h]); z = np.array([x[1] for x in h])
        idx = np.searchsorted(ev, grid, side="right") - 1
        out.append(np.where(idx >= 0, z[np.clip(idx, 0, None)], np.nan))
    return np.nanmean(np.array(out), axis=0)


fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=200)
b = bks["S1"]
for a in [ALG] + varian + ["GA0"]:
    ax.plot(grid, 100 * (kurva(a, "S1") - b) / b, color=warna[a], lw=2, label=label[a])
g0 = 100 * (df[(df.algoritma == "G0") & (df.skenario == "S1")]["Z"].iloc[0] - b) / b
ax.axhline(g0, color="#666666", lw=1.2, ls="--")
ax.text(1.2, g0 + 0.15, "G0 (greedy UTS)", fontsize=9.5, color="#666666")
ax.set_xscale("log"); ax.set_xlim(1, 40200); ax.set_ylim(0, max(6.0, g0 + 1))
ax.set_xlabel("Jumlah evaluasi fungsi objektif (skala log)")
ax.set_ylabel("Gap rata-rata terhadap Z terbaik (%)")
ax.grid(axis="y", color="#e6e6e6", lw=0.8)
for x in (2000, 5000):
    ax.axvline(x, color="#bbbbbb", lw=0.8, ls=":")
    ax.text(x, ax.get_ylim()[1] * 0.97, f"{x:,}".replace(",", "."), ha="center", fontsize=8.5, color="#666666")
ax.legend(frameon=False, fontsize=9.5, loc="lower left")
fig.tight_layout(); fig.savefig(f"hasil/gambar/konvergensi_S1_{ALG}.png"); plt.close(fig)

# ---- Gambar: sebaran S2a dan S2b ----
algs = [ALG] + varian + ["GA0"]
fig, axs = plt.subplots(1, 2, figsize=(7.2, 3.8), dpi=200)
rng = np.random.default_rng(0)
for ax, sk, judul in zip(axs, ["S2a", "S2b"], ["S2a: 2.000 evaluasi", "S2b: 5.000 evaluasi"]):
    for k, a in enumerate(algs):
        z = df[(df.algoritma == a) & (df.skenario == sk)]["Z"].to_numpy()
        ax.scatter(k + rng.uniform(-0.18, 0.18, len(z)), z, s=16, color=warna[a], alpha=0.75, lw=0)
        ax.plot([k - 0.28, k + 0.28], [np.mean(z)] * 2, color="#191919", lw=1.6)
    g0z = df[(df.algoritma == "G0") & (df.skenario == sk)]["Z"].iloc[0]
    ax.axhline(g0z, color="#666666", lw=1.1, ls="--")
    ax.text(len(algs) - 0.5, g0z, "G0", fontsize=9, color="#666666", va="bottom", ha="right")
    ax.set_xticks(range(len(algs)), [label[a].replace(" terpilih", "\nterpilih").replace(" (", "\n(") for a in algs], fontsize=9)
    ax.set_title(judul, fontsize=11); ax.grid(axis="y", color="#e6e6e6", lw=0.8)
axs[0].set_ylabel("Nilai Z (30 ulangan; garis = rata-rata)")
fig.tight_layout(); fig.savefig(f"hasil/gambar/sebaran_S2_{ALG}.png"); plt.close(fig)

# ---- Gambar: rute terbaik S1 ----
pal = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
fig, ax = plt.subplots(figsize=(6.4, 5.0), dpi=200)
for k, r in enumerate(rute):
    ax.plot(d.lon[r], d.lat[r], color=pal[k % 8], lw=2, zorder=1, label=f"K{k + 1}: " + "-".join(map(str, r)))
ax.scatter(d.lon[1:], d.lat[1:], s=60, color="white", edgecolor="#191919", zorder=3)
for i in range(1, d.n_pel + 1):
    ax.annotate(str(i), (d.lon[i], d.lat[i]), xytext=(5, 5), textcoords="offset points", fontsize=9)
ax.scatter([d.lon[0]], [d.lat[0]], marker="s", s=90, color="#191919", zorder=3)
ax.annotate("Depot", (d.lon[0], d.lat[0]), xytext=(6, -12), textcoords="offset points", fontsize=9.5, weight="bold")
ax.set_xlabel("Bujur"); ax.set_ylabel("Lintang")
ax.legend(frameon=False, fontsize=9, loc="lower left", title="Kendaraan dan rute", title_fontsize=9)
ax.grid(color="#eeeeee", lw=0.8)
fig.tight_layout(); fig.savefig(f"hasil/gambar/rute_{ALG}_S1.png"); plt.close(fig)

pd.set_option("display.width", 250)
print("Z* per skenario:", {k: round(v, 3) for k, v in bks.items()})
for sk in URUT_SK:
    print(f"\n== {sk} ==\n" + ringkasan(df[df.skenario == sk], sk).iloc[:, :9].to_string(index=False))
print(f"\nTersimpan: hasil/ringkasan_{ALG}.xlsx dan 3 gambar di hasil/gambar/ (*_{ALG}.png)")
