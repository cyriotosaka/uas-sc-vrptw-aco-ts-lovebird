"""Statistik akhir studi kasus 1 (VRPTW Sun 2022): G0, GA0, ACO, TS, Lovebird.

Metode sama dengan statistik subbab 4.5 laporan (versi Alfan):
- uji Friedman (blok = 30 seed) dengan G0 (k = 5) dan tanpa G0 (k = 4),
- uji Wilcoxon rank-sum (Mann-Whitney, dua sisi) berpasangan antarmetaheuristik,
  p dikoreksi Holm per skenario,
- peringkat per skenario: A di atas B bila berbeda signifikan dan Z rata-rata lebih
  kecil; bila tidak signifikan, SD lebih kecil di atas; SD sama = seri.
Keluaran: hasil/statistik_kasus1.xlsx, hasil/statistik_kasus1.json,
hasil/gambar/boxplot_perbandingan.png
Jalankan dari folder kode:  python statistik_kasus1.py
"""
import json, itertools
import numpy as np, pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SK = ["S1", "S2a", "S2b", "S3"]
MH = ["GA0", "ACO", "TS", "LB"]
NAMA = {"G0": "G0", "GA0": "GA0", "ACO": "ACO", "TS": "Tabu Search", "LB": "Lovebird"}
WARNA = {"ACO": "#1A8DB3", "TS": "#D9653B", "LB": "#5864B5", "GA0": "#B98A10", "G0": "#7B8794"}
df = {a: pd.read_excel(f"hasil/hasil_{a}.xlsx") for a in ["G0"] + MH}


def Z(a, s):
    d = df[a][df[a].skenario == s]
    if a == "G0":
        return np.repeat(round(d.Z.values[0], 6), 30)
    d = d.sort_values("seed")
    assert len(d) == 30, (a, s)
    return d.Z.round(6).values


ZSTAR = {s: min(Z(a, s).min() for a in MH) for s in SK}


def holm(ps):
    k = [x for x in ps if ps[x] is not None]
    k.sort(key=lambda x: ps[x])
    out, m, mx = {}, len(k), 0.0
    for i, x in enumerate(k):
        mx = max(mx, min(1.0, (m - i) * ps[x]))
        out[x] = mx
    return out


hasil = {"zstar": ZSTAR, "ringkasan": [], "friedman": {}, "pasangan": {}, "g0": {}, "peringkat": {}}
for s in SK:
    for a in ["G0"] + MH:
        z = Z(a, s); d = df[a][df[a].skenario == s]
        hasil["ringkasan"].append(dict(algoritma=a, skenario=s, Z_rata=z.mean(), Z_sd=z.std(ddof=1), Z_terbaik=z.min(),
            Z_terburuk=z.max(), capai=100 * np.mean(z <= ZSTAR[s] + 1e-6),
            eval_terbaik=None if a == "G0" else float(d.eval_terbaik.mean()),
            layak=100 * float((d.pelanggaran_toleransi == 0).mean()) if s == "S3" else None))
    fr = {}
    for nm, algs in [("dengan_G0", ["G0"] + MH), ("tanpa_G0", MH)]:
        X = np.column_stack([Z(a, s) for a in algs])
        if np.all(X == X[:, :1]):
            fr[nm] = dict(chi2=None, p=None, rank={a: (len(algs) + 1) / 2 for a in algs})
        else:
            t = stats.friedmanchisquare(*X.T)
            rk = np.apply_along_axis(stats.rankdata, 1, X).mean(0)
            fr[nm] = dict(chi2=float(t.statistic), p=float(t.pvalue), rank=dict(zip(algs, map(float, rk))))
    hasil["friedman"][s] = fr
    ps = {}
    for x, y in itertools.combinations(MH, 2):
        a, b = Z(x, s), Z(y, s)
        ps[(x, y)] = None if np.array_equal(np.sort(a), np.sort(b)) else float(stats.mannwhitneyu(a, b, alternative="two-sided").pvalue)
    ph = holm(ps)
    hasil["pasangan"][s] = {f"{x}|{y}": dict(p=ps[(x, y)] if ps[(x, y)] is not None else 1.0, p_holm=ph.get((x, y), 1.0),
                            lebih_baik=(x if Z(x, s).mean() < Z(y, s).mean() else y) if ph.get((x, y), 1) < 0.05 else None)
                           for x, y in ps}
    hasil["g0"][s] = {a: float(stats.mannwhitneyu(Z("G0", s), Z(a, s), alternative="two-sided").pvalue) for a in MH}
    # peringkat (Copeland): menang = signifikan & Z lebih kecil, atau tidak signifikan & SD lebih kecil
    sd = {a: round(Z(a, s).std(ddof=1), 6) for a in MH}
    skor = {a: 0.0 for a in MH}
    for x, y in itertools.combinations(MH, 2):
        q = hasil["pasangan"][s][f"{x}|{y}"]
        if q["lebih_baik"]: w = q["lebih_baik"]
        elif sd[x] != sd[y]: w = x if sd[x] < sd[y] else y
        else: w = None
        if w: skor[w] += 1
        else: skor[x] += 0.5; skor[y] += 0.5
    urut = sorted(MH, key=lambda a: -skor[a])
    rk = {}
    for a in MH:
        sama = [b for b in MH if skor[b] == skor[a]]
        pos = [urut.index(b) + 1 for b in sama]
        rk[a] = sum(pos) / len(pos)
    rk["G0"] = 5.0
    hasil["peringkat"][s] = rk
rata = {a: np.mean([hasil["peringkat"][s][a] for s in SK]) for a in ["G0"] + MH}
hasil["peringkat_rata"] = rata

# solusi terbaik LB pada S1 untuk subbab 4.6
d = df["LB"][df["LB"].skenario == "S1"].sort_values(["Z", "seed"]).iloc[0]
hasil["lb_terbaik_S1"] = {k: (v.item() if hasattr(v, "item") else v) for k, v in d.items() if k in
                          ["seed", "Z", "biaya", "kendaraan", "jarak", "muatan", "kepuasan", "rute", "luar_jendela_optimal"]}
tun = pd.read_excel("hasil/tuning_LB.xlsx", sheet_name="Ringkasan")
hasil["tuning_lb"] = tun.to_dict("records")
hasil["konfigurasi_lb"] = str(df["LB"].konfigurasi.iloc[0])

with pd.ExcelWriter("hasil/statistik_kasus1.xlsx") as xw:
    pd.DataFrame(hasil["ringkasan"]).to_excel(xw, sheet_name="Ringkasan", index=False)
    pd.DataFrame([dict(skenario=s, pasangan=k, **v) for s in SK for k, v in hasil["pasangan"][s].items()]).to_excel(xw, sheet_name="Pasangan_Holm", index=False)
    pd.DataFrame([dict(skenario=s, uji=n, chi2=v["chi2"], p=v["p"], **{f"rank_{a}": r for a, r in v["rank"].items()})
                  for s in SK for n, v in hasil["friedman"][s].items()]).to_excel(xw, sheet_name="Friedman", index=False)
    pd.DataFrame(hasil["peringkat"]).T.assign(**{"": None}).to_excel(xw, sheet_name="Peringkat")
json.dump(hasil, open("hasil/statistik_kasus1.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)

# boxplot Z - Z*
plt.rcParams.update({"font.family": "Times New Roman", "font.size": 10})
fig, ax = plt.subplots(1, 4, figsize=(11, 3.6), sharey=False)
rng = np.random.default_rng(0)
for i, s in enumerate(SK):
    data = [Z(a, s) - ZSTAR[s] for a in MH]
    b = ax[i].boxplot(data, widths=0.55, patch_artist=True, medianprops=dict(color="black", lw=1.4), showfliers=False)
    for p, a in zip(b["boxes"], MH):
        p.set_facecolor(WARNA[a] + "40"); p.set_edgecolor(WARNA[a])
    for j, (y, a) in enumerate(zip(data, MH)):
        ax[i].scatter(j + 1 + rng.uniform(-0.15, 0.15, len(y)), y, s=9, color=WARNA[a], alpha=0.75, lw=0)
    ax[i].set_xticks(range(1, 5), [NAMA[a] for a in MH], rotation=25)
    g0 = Z("G0", s)[0] - ZSTAR[s]
    ax[i].set_title(f"{s}  (G0: +{g0:,.2f})".replace(",", "X").replace(".", ",").replace("X", "."), fontsize=10)
    ax[i].grid(axis="y", color="#e5e5e5"); ax[i].set_axisbelow(True)
    for sp in ["top", "right"]: ax[i].spines[sp].set_visible(False)
ax[0].set_ylabel("Z − Z*")
fig.tight_layout()
fig.savefig("hasil/gambar/boxplot_perbandingan.png", dpi=200)
print("selesai")
for s in SK:
    print(s, "F5", hasil["friedman"][s]["dengan_G0"]["chi2"], "F4", hasil["friedman"][s]["tanpa_G0"]["chi2"], hasil["friedman"][s]["tanpa_G0"]["p"])
    for k, v in hasil["pasangan"][s].items(): print("   ", k, round(v["p"], 4), round(v["p_holm"], 4), v["lebih_baik"])
    print("   rank", hasil["peringkat"][s])
print("rata", rata)
for r in hasil["ringkasan"]:
    if r["algoritma"] == "LB": print(r)
print(hasil["lb_terbaik_S1"]); print(hasil["konfigurasi_lb"])
