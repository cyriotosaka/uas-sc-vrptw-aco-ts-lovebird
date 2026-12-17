"""Ringkasan, gambar, dan data laporan studi kasus 2 (TBS kelapa sawit).

Jalankan setelah jalankan_tbs.py:  python analisis_tbs.py
Hasil: hasil_tbs/ringkasan_tbs.xlsx, hasil_tbs/data_laporan_tbs.json, hasil_tbs/gambar/*.png
"""
import glob
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

import kasus_tbs as kt

plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"],
                     "font.size": 11, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#666666", "axes.labelcolor": "#191919",
                     "xtick.color": "#666666", "ytick.color": "#666666"})
WARNA = {"ACO": "#257de0", "TS": "#e4572e", "LB": "#6a4ce2", "GA0": "#f2a600", "ACO-ACS": "#00b894",
         "ACO-AS": "#ee7fac", "G0": "#666666", "SM": "#191919"}
LABEL = {"ACO": "ACO (ACS + 2-opt)", "TS": "Tabu Search", "LB": "Lovebird", "GA0": "GA0 (GA UTS)",
         "ACO-ACS": "ACS tanpa 2-opt", "ACO-AS": "Ant System dasar", "G0": "G0 (nearest neighbour)",
         "SM": "Saving Matrix"}
URUT = ["ACO", "TS", "LB", "GA0", "ACO-ACS", "ACO-AS", "G0", "SM"]
SK = ["S1", "S2a", "S2b"]
os.makedirs("hasil_tbs/gambar", exist_ok=True)

opt = pd.read_excel("hasil_tbs/optimum.xlsx").set_index("instance")
df = pd.concat([pd.read_excel(f) for f in glob.glob("hasil_tbs/hasil_*.xlsx")], ignore_index=True)
algs = [a for a in URUT if a in set(df.algoritma)]
riw = {a: pd.read_pickle(f"hasil_tbs/riwayat_{a}.pkl") for a in algs}


# ---- ringkasan agregat (semua instance) dan per instance -------------------------------
def agregat(g):
    return pd.Series(dict(n=len(g), gap_rata=g.gap_opt.mean(), gap_sd=g.gap_opt.std() if len(g) > 1 else 0.0,
                          gap_maks=g.gap_opt.max(), capai_opt=100 * g.capai_opt.mean(),
                          inst_selalu_opt=int(g.groupby("instance").capai_opt.all().sum()),
                          kendaraan_lebih=(g.kendaraan - g.instance.map(opt.kendaraan_opt)).mean(),
                          eval_terbaik_rata=g.eval_terbaik.mean(), eval_terbaik_median=g.eval_terbaik.median(),
                          waktu_rata=g.waktu.mean(), jarak_total_rata=g.Z.mean() * 12,
                          run_truk_lebih=int((g.kendaraan > g.instance.map(opt.kendaraan_opt)).sum())))


R = df.groupby(["algoritma", "skenario"]).apply(agregat, include_groups=False).reset_index()
RI = df.groupby(["algoritma", "skenario", "instance"]).agg(
    Z_rata=("Z", "mean"), Z_sd=("Z", "std"), Z_terbaik=("Z", "min"), Z_terburuk=("Z", "max"),
    capai_opt=("capai_opt", "mean"), gap_rata=("gap_opt", "mean"), eval_terbaik_rata=("eval_terbaik", "mean"),
    kendaraan_terbaik=("kendaraan", "min")).reset_index()
RI["capai_opt"] *= 100

# total jarak mingguan per blok: solusi terbaik dan rata-rata ulangan (S1)
mingguan = []
for a in algs:
    g = df[(df.algoritma == a) & (df.skenario == "S1")]
    for b in kt.BLOK:
        h = g[g.instance.str.startswith(b)]
        mingguan.append(dict(algoritma=a, blok=b, total_terbaik=h.groupby("instance").Z.min().sum(),
                             total_rata=h.groupby("instance").Z.mean().sum()))
for b in kt.BLOK:
    mingguan.append(dict(algoritma="OPT", blok=b, total_terbaik=opt[opt.index.str.startswith(b)].Z_opt.sum(),
                         total_rata=opt[opt.index.str.startswith(b)].Z_opt.sum()))
    for m in ("SM", "GA"):
        t = sum(x[0] for x in kt.PAPER[(b, m)])
        mingguan.append(dict(algoritma=f"paper_{m}", blok=b, total_terbaik=t, total_rata=t))
M = pd.DataFrame(mingguan)

# ---- uji statistik: Friedman + Wilcoxon (blok = instance x seed, nilai = gap) ------------
uji = {}
pembanding = [a for a in ["ACO", "TS", "LB", "GA0"] if a in algs]
for sk in SK:
    piv = df[(df.skenario == sk) & df.algoritma.isin(pembanding)].pivot_table(
        index=["instance", "seed"], columns="algoritma", values="gap_opt")[pembanding].dropna()
    res = dict(n_blok=len(piv))
    if len(pembanding) >= 3 and (piv.nunique(axis=1) > 1).any():
        f = stats.friedmanchisquare(*[piv[a] for a in pembanding])
        res.update(friedman_chi2=float(f.statistic), friedman_p=float(f.pvalue))
        res["rank_rata"] = piv.rank(axis=1).mean().to_dict()
    else:
        res.update(friedman_chi2=None, friedman_p=None, rank_rata={a: None for a in pembanding})
    res["wilcoxon"] = {}
    for a in pembanding:
        if a == "ACO":
            continue
        dif = piv["ACO"] - piv[a]
        if (dif != 0).sum() == 0:
            res["wilcoxon"][a] = dict(p=None, aco_lebih_baik=0, sama=int(len(dif)), aco_lebih_buruk=0)
            continue
        w = stats.wilcoxon(piv["ACO"], piv[a], zero_method="wilcox")
        res["wilcoxon"][a] = dict(p=float(w.pvalue), aco_lebih_baik=int((dif < -1e-9).sum()),
                                  sama=int((dif.abs() <= 1e-9).sum()), aco_lebih_buruk=int((dif > 1e-9).sum()))
    # koreksi Holm untuk 3 perbandingan berpasangan ACO vs lainnya dalam satu skenario
    ps = sorted([(v["p"], a) for a, v in res["wilcoxon"].items() if v["p"] is not None])
    m, maks = len(ps), 0.0
    for i, (pv, a) in enumerate(ps):
        maks = max(maks, min(1.0, (m - i) * pv))
        res["wilcoxon"][a]["p_holm"] = maks
    uji[sk] = res

with pd.ExcelWriter("hasil_tbs/ringkasan_tbs.xlsx") as xw:
    R.to_excel(xw, sheet_name="Ringkasan_agregat", index=False)
    RI.to_excel(xw, sheet_name="Per_instance", index=False)
    M.to_excel(xw, sheet_name="Total_mingguan", index=False)
    opt.reset_index().to_excel(xw, sheet_name="Optimum", index=False)
    df.to_excel(xw, sheet_name="Semua_ulangan", index=False)

# ---- Gambar 1: konvergensi rata-rata (gap terhadap optimum), S1 --------------------------
grid = np.unique(np.round(np.logspace(0, np.log10(40200), 300)).astype(int))


def kurva(alg, sk="S1"):
    out = []
    for (ins, s, seed), h in riw[alg].items():
        if s != sk or not h:
            continue
        zopt = opt.loc[ins, "Z_opt"]
        ev = np.array([x[0] for x in h]); z = np.array([x[1] for x in h])
        idx = np.searchsorted(ev, grid, side="right") - 1
        y = np.where(idx >= 0, 100 * (z[np.clip(idx, 0, None)] - zopt) / zopt, np.nan)
        out.append(y)
    return np.nanmean(np.array(out), axis=0)


fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=200)
for a in [x for x in ["ACO", "TS", "LB", "GA0", "ACO-ACS", "ACO-AS"] if x in algs and riw[x]]:
    ax.plot(grid, kurva(a), color=WARNA[a], lw=2 if a in ("ACO", "TS", "LB", "GA0") else 1.3,
            ls="-" if a in ("ACO", "TS", "LB", "GA0") else "--", label=LABEL[a])
for a, dy in (("G0", 0.25), ("SM", -0.55)):
    if a in algs:
        v = R[(R.algoritma == a) & (R.skenario == "S1")].gap_rata.iloc[0]
        ax.axhline(v, color=WARNA[a], lw=1.1, ls=":")
        ax.text(1.2, v + dy, f"{LABEL[a]} ({v:.2f}%)".replace(".", ","), fontsize=9, color=WARNA[a])
ax.set_xscale("log"); ax.set_xlim(1, 40200); ax.set_ylim(0, None)
ax.set_xlabel("Jumlah evaluasi fungsi objektif (skala log)")
ax.set_ylabel("Gap rata-rata terhadap optimum (%)")
ax.grid(axis="y", color="#e6e6e6", lw=0.8)
for x in (2000, 5000):
    ax.axvline(x, color="#bbbbbb", lw=0.8, ls=":")
    ax.text(x, ax.get_ylim()[1] * 0.97, f"{x:,}".replace(",", "."), ha="center", fontsize=8.5, color="#666666")
ax.legend(frameon=False, fontsize=9, loc="center right", bbox_to_anchor=(1.0, 0.62))
fig.tight_layout(); fig.savefig("hasil_tbs/gambar/konvergensi_tbs.png"); plt.close(fig)

# ---- Gambar 2: persentase ulangan mencapai optimum per instance (heatmap), S2a ---------------
for sk in ("S2a", "S1"):
    utama = [a for a in ["ACO", "TS", "LB", "GA0", "G0", "SM"] if a in algs]
    mat = RI[RI.skenario == sk].pivot(index="algoritma", columns="instance", values="capai_opt").loc[utama, kt.INSTANCE]
    fig, ax = plt.subplots(figsize=(7.4, 0.42 * len(utama) + 1.3), dpi=200)
    ax.imshow(mat.to_numpy(), cmap="Blues", vmin=-15, vmax=100, aspect="auto")
    for i in range(mat.shape[0]):
        for j in range(mat.shape[1]):
            v = mat.iat[i, j]
            ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=8.5,
                    color="white" if v > 60 else "#191919")
    ax.set_xticks(range(len(kt.INSTANCE)), [x.replace("-", "\n") for x in kt.INSTANCE], fontsize=8.5)
    ax.set_yticks(range(len(utama)), [LABEL[a] for a in utama], fontsize=9)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    fig.tight_layout(); fig.savefig(f"hasil_tbs/gambar/capai_opt_{sk}.png"); plt.close(fig)

# ---- Gambar 3: sebaran gap pada S2a dan S2b ------------------------------------------------
fig, axs = plt.subplots(1, 2, figsize=(7.2, 3.8), dpi=200, sharey=True)
ss = [a for a in ["ACO", "TS", "LB", "GA0", "ACO-ACS", "ACO-AS"] if a in algs]
rng = np.random.default_rng(0)
for ax, sk, judul in zip(axs, ["S2a", "S2b"], ["S2a: 2.000 evaluasi", "S2b: 5.000 evaluasi"]):
    for k, a in enumerate(ss):
        z = df[(df.algoritma == a) & (df.skenario == sk)]["gap_opt"].to_numpy()
        ax.scatter(k + rng.uniform(-0.22, 0.22, len(z)), z, s=7, color=WARNA[a], alpha=0.5, lw=0)
        ax.plot([k - 0.3, k + 0.3], [np.mean(z)] * 2, color="#191919", lw=1.6)
    ax.set_xticks(range(len(ss)), [LABEL[a].replace(" (", "\n(").replace(" tanpa", "\ntanpa").replace(" dasar", "\ndasar")
                                   for a in ss], fontsize=7.5)
    ax.set_title(judul, fontsize=11)
    ax.grid(axis="y", color="#e6e6e6", lw=0.8)
axs[0].set_ylabel("Gap terhadap optimum (%)\n(12 instance x 30 ulangan; garis = rata-rata)")
fig.tight_layout(); fig.savefig("hasil_tbs/gambar/sebaran_S2_tbs.png"); plt.close(fig)


# ---- Gambar 4: diagram rute Saving Matrix vs ACO pada instance dengan selisih terbesar -------
def parse(t):
    return [[int(x) for x in r.split("-")[1:-1]] for r in t.split(" | ")]


sm1 = df[(df.algoritma == "SM") & (df.skenario == "S1")].set_index("instance")
selisih = (sm1.Z - opt.Z_opt).sort_values(ascending=False)
contoh = selisih.index[0]
d = kt.instance(contoh)
aco_best = df[(df.algoritma == "ACO") & (df.skenario == "S1") & (df.instance == contoh)].sort_values("Z").iloc[0] \
    if "ACO" in algs else None
pal = ["#257de0", "#e4572e", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647", "#7f7f7f", "#8c564b"]


def diagram(ax, rute, judul):
    rute = sorted(rute, key=lambda r: min(d.tph[c - 1] for c in r))
    for k, r in enumerate(rute):
        xs = [d.tph[c - 1] for c in r]
        muat = sum(d.q[c] for c in r)
        ax.plot(xs, [k] * len(xs), color=pal[k % len(pal)], lw=2.2, zorder=1)
        ax.scatter(xs, [k] * len(xs), s=[30 + 14 * d.q[c] for c in r], color=pal[k % len(pal)], edgecolor="white",
                   lw=0.8, zorder=2)
        for c, x in zip(r, xs):
            ax.annotate(f"{d.q[c]:.2f}".replace(".", ","), (x, k), xytext=(0, 7), textcoords="offset points",
                        ha="center", fontsize=6.5, color="#444444")
        ax.text(15.0, k, f"{kt.jarak_rute(d, r):.1f} km · {muat:.2f} t".replace(".", ","), va="center", fontsize=7.5)
    ax.set_yticks(range(len(rute)), [f"Truk {k + 1}" for k in range(len(rute))], fontsize=8)
    ax.set_xticks(range(1, 15), [f"{contoh[0]}{i}" for i in range(1, 15)], fontsize=7.5)
    ax.set_xlim(0.5, 17.6); ax.invert_yaxis()
    tot = sum(kt.jarak_rute(d, r) for r in rute)
    ax.set_title(f"{judul}: {len(rute)} truk, {tot:.1f} km".replace(".", ","), fontsize=10.5, loc="left")
    ax.grid(axis="x", color="#eeeeee", lw=0.8)


if aco_best is not None:
    rute_sm, rute_aco = parse(sm1.loc[contoh, "rute"]), parse(aco_best["rute"])
    tinggi = max(len(rute_sm), len(rute_aco))
    fig, axs = plt.subplots(1, 2, figsize=(9.4, 0.36 * tinggi + 1.4), dpi=200, sharex=True)
    diagram(axs[0], rute_sm, "Saving Matrix (metode paper)")
    diagram(axs[1], rute_aco, "ACO (solusi terbaik)")
    fig.tight_layout(); fig.savefig("hasil_tbs/gambar/rute_tbs.png"); plt.close(fig)

# ---- data untuk laporan ----------------------------------------------------------------------
tun = pd.read_excel("hasil_tbs/tuning_ACO.xlsx", sheet_name=None) if os.path.exists("hasil_tbs/tuning_ACO.xlsx") else {}
import platform
data = dict(
    sistem=dict(python=platform.python_version()),
    ringkasan=R.to_dict("records"), per_instance=RI.to_dict("records"), mingguan=M.to_dict("records"),
    optimum=opt.reset_index().to_dict("records"), uji=uji, contoh_rute=contoh,
    contoh=dict(instance=contoh, sm=sm1.loc[contoh, "rute_label"], sm_Z=float(sm1.loc[contoh, "Z"]),
                sm_k=int(sm1.loc[contoh, "kendaraan"]),
                aco=None if aco_best is None else aco_best["rute_label"],
                aco_Z=None if aco_best is None else float(aco_best["Z"]),
                aco_k=None if aco_best is None else int(aco_best["kendaraan"])),
    sisa={n: kt.muatan_sisa(*n.split("-")) for n in kt.INSTANCE},
    paper={f"{b}_{m}": v for (b, m), v in kt.PAPER.items()},
    param={a: str(kt.param_tbs(a)[0]) + " | " + kt.param_tbs(a)[1] for a in ["ACO", "TS", "LB"] if a in algs},
    jarak=kt.JARAK, param_aco=kt.param_tbs("ACO")[0], param_aco_sumber=kt.param_tbs("ACO")[1],
    n_tuning=int(sum(len(v) for k, v in tun.items() if "semua" in k.lower())),
    tuning_ts=pd.read_excel("hasil_tbs/tuning_TS.xlsx", sheet_name=0).to_dict("records") if os.path.exists("hasil_tbs/tuning_TS.xlsx") else [],
    tuning_lb=pd.read_excel("hasil_tbs/tuning_LB.xlsx", sheet_name=0).to_dict("records") if os.path.exists("hasil_tbs/tuning_LB.xlsx") else [],
    tuning={k: v.drop(columns=[c for c in v.columns if c.startswith("_")], errors="ignore").head(60).to_dict("records")
            for k, v in tun.items() if "ringkasan" in k.lower() or "semut" in k.lower()},
)
def _bersih(o):
    if isinstance(o, float) and o != o:
        return None
    if isinstance(o, dict):
        return {k: _bersih(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_bersih(v) for v in o]
    return o


data = _bersih(json.loads(json.dumps(data, default=lambda o: o.item() if hasattr(o, "item") else str(o))))
with open("hasil_tbs/data_laporan_tbs.json", "w", encoding="utf8") as f:
    json.dump(data, f, ensure_ascii=False, indent=1, allow_nan=False, default=lambda o: o.item() if hasattr(o, "item") else str(o))
pd.set_option("display.width", 250)
print(R.round(3).to_string(index=False))
print(M.round(1).to_string(index=False))
print(json.dumps(uji, indent=1, default=str))
