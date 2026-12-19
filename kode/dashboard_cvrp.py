"""Modul tampilan Studi Kasus 2 (CVRP umum; benchmark bawaan TBS Yuliza dkk., 2025) untuk app_dashboard.py.

Memakai palet warna, tipografi, komponen kartu/tabel, dan tata letak yang sama dengan Kasus 1
(app_dashboard.py) agar pengalaman pengguna seragam di kedua studi kasus.
Hanya memakai library yang kompatibel dengan stlite/Pyodide (numpy, pandas, openpyxl, plotly).
"""
from __future__ import annotations

import glob
import io
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import kasus_tbs as kt
import uas_core as uc
import vrptw_core as vc
from daftar_algoritma import ALGORITMA, NAMA, PJ

SK_TBS_LABEL = {
    "S1": "S1 · Kasus utama (40.200 evaluasi)",
    "S2a": "S2a · Anggaran 2.000 evaluasi",
    "S2b": "S2b · Anggaran 5.000 evaluasi",
}
SK_TBS_PENDEK = {
    "S1": "S1  Kasus utama",
    "S2a": "S2a  2.000 evaluasi",
    "S2b": "S2b  5.000 evaluasi",
}
URUT_TBS_KODE = ["ACO", "TS", "LB", "GA0", "G0", "SM", "ACO-ACS", "ACO-AS"]
NAMA_TBS = {
    **NAMA,
    "SM": "Saving Matrix (Clarke & Wright)",
    "OPT": "Optimum eksak",
}
PENDEK_TBS = {
    "ACO": "ACO",
    "TS": "Tabu Search",
    "LB": "Lovebird",
    "GA0": "GA (UTS)",
    "G0": "Greedy",
    "SM": "Saving Matrix",
    "OPT": "Optimum eksak",
}
WARNA_TBS_TAMBAHAN = {"SM": "#2D7A5E", "OPT": "#131B2B"}


def urut_alg_tbs(daftar):
    pos = {a: i for i, a in enumerate(URUT_TBS_KODE)}
    return sorted(daftar, key=lambda a: pos.get(a, 99))


def warna_tbs(ui, alg):
    return ui.WARNA.get(alg, WARNA_TBS_TAMBAHAN.get(alg, "#7B8794"))


def parse_rute_node(teks):
    """'0-2-0 | 0-6-5-4-1-0' -> [[2], [6, 5, 4, 1]]"""
    rute = []
    for bagian in str(teks).split(" | "):
        bagian = bagian.strip()
        if not bagian:
            continue
        isi = [int(x) for x in bagian.split("-")[1:-1] if x != ""]
        if isi:
            rute.append(isi)
    return rute


def parse_rute_opt_str(teks):
    """'[[6, 5, 4, 1], [2]]' -> [[6, 5, 4, 1], [2]]"""
    import ast
    return [list(map(int, r)) for r in ast.literal_eval(str(teks))]


def posisi_mds(D: np.ndarray) -> np.ndarray:
    """Proyeksi 2D Classical MDS dari matriks jarak simetris (NumPy murni, aman untuk Pyodide)."""
    Ds = 0.5 * (D + D.T)
    m = Ds.shape[0]
    D2 = Ds ** 2
    row_mean = D2.mean(axis=1, keepdims=True)
    col_mean = D2.mean(axis=0, keepdims=True)
    B = -0.5 * (D2 - row_mean - col_mean + D2.mean())
    vals, vecs = np.linalg.eigh(B)
    idx = np.argsort(vals)[::-1][:2]
    lam = np.maximum(vals[idx], 0.0)
    coords = vecs[:, idx] * np.sqrt(lam)
    coords = coords - coords[0]  # jangkar pabrik F di (0, 0)
    if m > 1 and coords[1:, 0].mean() < 0:
        coords[:, 0] = -coords[:, 0]
    if m > 2 and coords[1, 1] > coords[-1, 1]:
        coords[:, 1] = -coords[:, 1]
    return coords


def label_nodes(d) -> list[str]:
    """Daftar label node [depot, titik 1, ..., titik n] untuk TBS maupun CVRP unggahan."""
    if hasattr(d, "node_labels") and d.node_labels:
        return list(d.node_labels)
    if hasattr(d, "tph") and hasattr(d, "nama"):
        b = d.nama[0]
        return ["F"] + [f"{b}{t}" for t in d.tph]
    return ["Depot"] + [f"T{i}" for i in range(1, d.n_pel + 1)]


def label_rute_cvrp(d, rute) -> str:
    """Rute berlabel (mis. F-P6-P5-F untuk TBS atau Depot-T1-T2-Depot untuk CVRP umum)."""
    lbl = label_nodes(d)
    return " | ".join("-".join([lbl[0]] + [lbl[c] for c in r] + [lbl[0]]) for r in rute)


def satuan_cvrp(d) -> tuple[str, str]:
    """(satuan_muatan, satuan_jarak), default ('ton', 'km')."""
    return getattr(d, "satuan_q", "ton"), getattr(d, "satuan_d", "km")


def buat_template_cvrp() -> bytes:
    """Membuat template Excel CVRP umum di memori (contoh awal: instance P-Senin)."""
    d = kt.instance("P-Senin")
    lbl = label_nodes(d)
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        pd.DataFrame([
            ("Parameter", "Isi kapasitas kendaraan Q (wajib > 0) dan satuan opsional."),
            ("Titik", "Node 0 = depot (Permintaan = 0), diikuti node 1..n pelanggan/titik. Permintaan tiap titik <= Q."),
            ("Jarak", "Matriks jarak (n+1) x (n+1) dengan urutan baris/kolom sama dengan Node 0..n, diagonal = 0."),
        ], columns=["Sheet", "Petunjuk"]).to_excel(w, sheet_name="Petunjuk", index=False)
        pd.DataFrame([
            ("Q", 10.0, "Kapasitas maksimum kendaraan (wajib)"),
            ("satuan_muatan", "ton", "Satuan permintaan/muatan (opsional)"),
            ("satuan_jarak", "km", "Satuan jarak pada matriks Jarak (opsional)"),
        ], columns=["Kode", "Nilai", "Keterangan"]).to_excel(w, sheet_name="Parameter", index=False)
        pd.DataFrame({
            "Node": list(range(len(lbl))),
            "Nama": ["Pabrik F" if i == 0 else lbl[i] for i in range(len(lbl))],
            "Permintaan": [round(float(x), 3) for x in d.q],
        }).to_excel(w, sheet_name="Titik", index=False)
        pd.DataFrame(d.D, index=range(len(lbl)), columns=range(len(lbl))).to_excel(w, sheet_name="Jarak")
    return buf.getvalue()


def baca_excel_cvrp(sumber, nama_file: str = "Data CVRP") -> vc.DataVRPTW:
    """Membaca berkas Excel CVRP umum (sheet Parameter, Titik/Pelanggan, Jarak) ke DataVRPTW."""
    xl = pd.ExcelFile(sumber)
    sheets = set(xl.sheet_names)
    if "Parameter" not in sheets or "Jarak" not in sheets:
        raise ValueError("Sheet wajib 'Parameter' dan 'Jarak' tidak ditemukan.")
    sheet_titik = "Titik" if "Titik" in sheets else ("Pelanggan" if "Pelanggan" in sheets else None)
    if sheet_titik is None:
        raise ValueError("Sheet 'Titik' (atau 'Pelanggan') tidak ditemukan.")

    p_df = pd.read_excel(xl, "Parameter")
    if not {"Kode", "Nilai"} <= set(p_df.columns):
        raise ValueError("Sheet Parameter wajib memiliki kolom 'Kode' dan 'Nilai'.")
    par_raw = {str(k).strip(): v for k, v in zip(p_df["Kode"], p_df["Nilai"])}
    if "Q" not in par_raw:
        raise ValueError("Parameter 'Q' (kapasitas kendaraan) tidak ada di sheet Parameter.")
    Q = float(par_raw["Q"])
    if not np.isfinite(Q) or Q <= 0:
        raise ValueError("Kapasitas kendaraan Q harus > 0.")
    sat_q = str(par_raw.get("satuan_muatan", "ton")).strip() or "ton"
    sat_d = str(par_raw.get("satuan_jarak", "km")).strip() or "km"

    c = pd.read_excel(xl, sheet_titik)
    if not {"Node", "Permintaan"} <= set(c.columns):
        raise ValueError(f"Sheet {sheet_titik} wajib memiliki kolom 'Node' dan 'Permintaan'.")
    c = c.sort_values("Node").reset_index(drop=True)
    m = len(c)
    if m < 3:
        raise ValueError("Minimal harus ada 1 depot (Node 0) dan 2 titik pelanggan.")
    if list(c["Node"].astype(int)) != list(range(m)):
        raise ValueError("Kolom Node harus berurutan 0, 1, 2, ... dengan 0 sebagai depot.")

    q = c["Permintaan"].to_numpy(dtype=float, copy=True)
    if np.isnan(q).any() or (q < -1e-9).any():
        raise ValueError("Kolom Permintaan tidak boleh kosong atau bernilai negatif.")
    if (q[1:] > Q + 1e-9).any():
        maks_q = float(q[1:].max())
        raise ValueError(f"Ada permintaan ({maks_q:.2f} {sat_q}) yang melebihi kapasitas kendaraan Q = {Q:.2f} {sat_q}.")
    q[0] = 0.0

    D = pd.read_excel(xl, "Jarak", index_col=0).to_numpy(dtype=float, copy=True)
    if D.shape != (m, m):
        raise ValueError(f"Matriks jarak berukuran {D.shape}, seharusnya {m} x {m}.")
    if np.isnan(D).any() or (D < -1e-9).any():
        raise ValueError("Matriks jarak tidak boleh mengandung nilai kosong atau negatif.")
    if not np.allclose(np.diag(D), 0.0, atol=1e-6):
        raise ValueError("Diagonal matriks jarak harus bernilai 0.")

    if "Nama" in c.columns:
        lbl = [str(x).strip() or (f"T{i}" if i else "Depot") for i, x in enumerate(c["Nama"])]
    else:
        lbl = ["Depot"] + [f"T{i}" for i in range(1, m)]

    n = m - 1
    besar = 1e6
    n_maks = int(float(par_raw.get("n_maks", n)))
    par = dict(f1=0.0, f2=1.0, f3=0.0, f4=0.0, Q=Q, v=40.0, t0=0.0, pop=200, pc=0.9, pm=0.1,
               iterasi=200, n_maks=max(n_maks, int(np.ceil(q.sum() / Q))), menunggu=0)
    nol = np.zeros(m)
    d = vc.DataVRPTW(
        D=D, q=q, e=nol.copy(), l=np.full(m, besar),
        E=np.full(m, -1.0), L=np.full(m, besar + 1), s=nol.copy(),
        lat=c["Lintang"].to_numpy(float) if "Lintang" in c.columns else nol.copy(),
        lon=c["Bujur"].to_numpy(float) if "Bujur" in c.columns else nol.copy(),
        par=par,
    )
    d.node_labels = lbl
    d.nama = nama_file
    d.satuan_q = sat_q
    d.satuan_d = sat_d
    return d


def rincian_rute_tbs(d, rute):
    """Tabel rincian per kendaraan untuk CVRP (TBS maupun data unggahan)."""
    lbl = label_nodes(d)
    sat_q, sat_d = satuan_cvrp(d)
    baris = []
    for k, r in enumerate(rute, 1):
        muat = float(sum(d.q[c] for c in r))
        jarak = kt.jarak_rute(d, r)
        label = "-".join([lbl[0]] + [lbl[c] for c in r] + [lbl[0]])
        baris.append({
            "Kendaraan": k,
            "Rute": label,
            "Jumlah titik": len(r),
            f"Muatan ({sat_q})": round(muat, 2),
            "Utilisasi (%)": round(100.0 * muat / d.par["Q"], 1),
            f"Jarak ({sat_d})": round(jarak, 2),
        })
    return pd.DataFrame(baris)


def cek_kendala_tbs(d, rute, z_lapor=None):
    """Audit kelayakan solusi CVRP (cakupan titik, kapasitas Q, depot, konsistensi jarak)."""
    lbl = label_nodes(d)
    sat_q, sat_d = satuan_cvrp(d)
    semua = sorted(c for r in rute for c in r)
    muatan = [float(sum(d.q[c] for c in r)) for r in rute]
    mk = max(muatan) if muatan else 0.0
    total_jarak = float(sum(kt.jarak_rute(d, r) for r in rute))
    ok = lambda b: "Terpenuhi" if b else "Dilanggar"
    baris = [
        ("Cakupan titik aktif", f"{len(semua)} dari {d.n_pel} titik dilayani tepat 1×",
         ok(semua == list(range(1, d.n_pel + 1)))),
        (f"Kapasitas kendaraan (Q = {d.par['Q']:.2g} {sat_q})", f"Muatan terbesar {mk:.2f} {sat_q} <= {d.par['Q']:.2f} {sat_q}",
         ok(mk <= d.par["Q"] + 1e-9)),
        (f"Depot ({lbl[0]})", f"{len(rute)} trip berawal dan berakhir di {lbl[0]}", "Terpenuhi"),
        ("Jendela waktu", "Tidak ada kendala jendela waktu pada model CVRP (S3 tidak berlaku)", "Tidak berlaku"),
    ]
    if z_lapor is not None:
        selisih = abs(total_jarak - float(z_lapor))
        baris.append(("Konsistensi jarak/Z", f"Evaluasi ulang {total_jarak:.2f} {sat_d} vs Z {float(z_lapor):.2f} {sat_d}",
                      ok(selisih < 1e-4)))
    return pd.DataFrame(baris, columns=["Kendala", "Keterangan", "Status"])


def plot_skema_rute_tbs(d, rute, judul, ui, tinggi=460):
    """Graf skematis 2D (Classical MDS) rute depot -> titik -> depot."""
    coords = posisi_mds(d.D)
    lbl = label_nodes(d)
    sat_q, sat_d = satuan_cvrp(d)
    fig = go.Figure()
    for i, r in enumerate(rute):
        jalur = [0] + list(r) + [0]
        muat = sum(d.q[c] for c in r)
        jarak = kt.jarak_rute(d, r)
        r_lbl = "-".join([lbl[0]] + [lbl[c] for c in r] + [lbl[0]])
        warna = ui.WARNA_RUTE[i % len(ui.WARNA_RUTE)]
        fig.add_trace(go.Scatter(
            x=coords[jalur, 0], y=coords[jalur, 1], mode="lines",
            name=f"K{i + 1}: {r_lbl} ({ui.angka(muat, 1)} {sat_q})",
            line=dict(width=3, color=warna),
            hovertemplate=f"Kendaraan {i + 1}: {r_lbl}<br>Muatan {muat:.2f} {sat_q} · Jarak {jarak:.1f} {sat_d}<extra></extra>",
        ))
    fig.add_trace(go.Scatter(
        x=coords[1:, 0], y=coords[1:, 1], mode="markers+text", showlegend=False,
        text=lbl[1:], textposition="top center", textfont=dict(size=11, color=ui.NAVY),
        marker=dict(size=11, color=ui.NAVY, line=dict(width=1.5, color="white")),
        customdata=np.stack([d.q[1:], d.D[0, 1:]], axis=1),
        hovertemplate="%{text}<br>Permintaan %{customdata[0]:.2f} " + sat_q + f"<br>Jarak ke {lbl[0]} " + "%{customdata[1]:.1f} " + sat_d + "<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=[coords[0, 0]], y=[coords[0, 1]], mode="markers+text", showlegend=False,
        text=[lbl[0]], textposition="bottom center", textfont=dict(size=12, color="#C2414B"),
        marker=dict(symbol="square", size=16, color="#C2414B", line=dict(width=2, color="white")),
        hovertemplate=f"{lbl[0]} (Depot)<extra></extra>",
    ))
    ui.gaya(
        fig, height=tinggi, title=judul,
        xaxis=dict(title=f"Dimensi skematis 1 ({sat_d}, MDS)", showgrid=True, zeroline=False),
        yaxis=dict(title=f"Dimensi skematis 2 ({sat_d}, MDS)", showgrid=True, zeroline=False),
        legend=dict(orientation="h", y=-0.24, x=0, font=dict(size=11)),
        margin=dict(l=10, r=10, t=54, b=10),
    )
    return fig


def plot_muatan_truk(d, rute, judul, ui, tinggi=460):
    """Grafik batang utilisasi muatan per kendaraan terhadap kapasitas Q."""
    tb = rincian_rute_tbs(d, rute)
    sat_q, sat_d = satuan_cvrp(d)
    kol_m, kol_j = f"Muatan ({sat_q})", f"Jarak ({sat_d})"
    warna = [ui.WARNA_RUTE[i % len(ui.WARNA_RUTE)] for i in range(len(tb))]
    fig = go.Figure(go.Bar(
        x=[f"K{k}" for k in tb["Kendaraan"]],
        y=tb[kol_m],
        marker_color=warna,
        text=[f"{ui.angka(m, 2)} {sat_q}<br>({ui.angka(u, 0)}%)" for m, u in zip(tb[kol_m], tb["Utilisasi (%)"])],
        textposition="outside",
        customdata=np.stack([tb["Rute"], tb[kol_j], tb["Utilisasi (%)"]], axis=1),
        hovertemplate="%{x}<br>%{customdata[0]}<br>Muatan %{y:.2f} " + sat_q + " (%{customdata[2]:.1f}%)<br>Jarak %{customdata[1]:.1f} " + sat_d + "<extra></extra>",
    ))
    fig.add_hline(y=d.par["Q"], line_dash="dash", line_color="#C2414B", line_width=2,
                  annotation_text=f"Kapasitas Q = {d.par['Q']:.2g} {sat_q}", annotation_position="top right")
    ui.gaya(
        fig, height=tinggi, title=judul,
        yaxis=dict(title=f"Muatan ({sat_q})", range=[0, d.par["Q"] * 1.18]),
        xaxis=dict(title=""), showlegend=False,
    )
    return fig


def ringkas_tbs(df: pd.DataFrame, opt_df: pd.DataFrame, satu_instance: bool = False) -> pd.DataFrame:
    """Tabel ringkasan TBS yang konsisten dengan analisis_tbs.py."""
    opt_map_k = opt_df["kendaraan_opt"].to_dict()
    rows = []
    for a, g in df.groupby("algoritma"):
        det = a in ("G0", "SM") or (len(g) <= 12 and (g["seed"].astype(str) == "-").all())
        n_inst = g["instance"].nunique()
        sumber = "-"
        if "param_sumber" in g.columns:
            vals = [str(x) for x in g["param_sumber"].dropna().unique() if str(x) not in ("-", "nan", "")]
            sumber = vals[0] if vals else "-"
        row = {
            "Kode": a,
            "Algoritma": NAMA_TBS.get(a, a),
            "Run": len(g),
            "Gap rata-rata (%)": float(g["gap_opt"].mean()),
            "SD gap (%)": np.nan if det else float(g["gap_opt"].std()),
            "Gap maks (%)": float(g["gap_opt"].max()),
            "Capai optimum (%)": float(100.0 * g["capai_opt"].mean()),
            "Evaluasi ke terbaik": np.nan if det else float(g["eval_terbaik"].mean()),
            "Rata-rata truk": float(g["kendaraan"].mean()),
            "Selisih truk vs opt": float((g["kendaraan"] - g["instance"].map(opt_map_k)).mean()),
            "Waktu (detik)": float(g["waktu"].mean()),
            "Sumber parameter": sumber,
        }
        if satu_instance:
            row["Jarak rata-rata (km)"] = float(g["Z"].mean())
            row["Jarak terbaik (km)"] = float(g["Z"].min())
        else:
            row["Instance selalu opt"] = f"{int(g.groupby('instance')['capai_opt'].all().sum())}/{n_inst}"
            row["Total jarak 12 inst. (km)"] = float(g.groupby("instance")["Z"].mean().sum())
        rows.append(row)
    r = pd.DataFrame(rows)
    return r.set_index("Kode").loc[urut_alg_tbs(r["Kode"])].reset_index()


FMT_TBS = {
    "Gap rata-rata (%)": "{:.4f}",
    "SD gap (%)": "{:.4f}",
    "Gap maks (%)": "{:.3f}",
    "Capai optimum (%)": "{:.2f}",
    "Evaluasi ke terbaik": "{:.0f}",
    "Rata-rata truk": "{:.2f}",
    "Selisih truk vs opt": "{:+.2f}",
    "Jarak rata-rata (km)": "{:.2f}",
    "Jarak terbaik (km)": "{:.2f}",
    "Total jarak 12 inst. (km)": "{:.2f}",
    "Waktu (detik)": "{:.3f}",
}


def tampil_tabel_tbs(df: pd.DataFrame, ui):
    t = df.copy()
    for kol, f in FMT_TBS.items():
        if kol in t:
            t[kol] = t[kol].map(lambda v: "–" if pd.isna(v) else f.format(v).replace(".", ","))
    if "Run" in t:
        t["Run"] = t["Run"].astype(str)
    kanan = [c for c in t.columns if c not in ("Kode", "Algoritma", "Sumber parameter")]
    st.dataframe(t.style.set_properties(subset=kanan, **{"text-align": "right"}), hide_index=True, **ui.W)


def kurva_konvergensi_tbs(riw_alg: dict, opt_map: dict, sk: str, grid: np.ndarray, inst_filter: str | None = None):
    """Rata-rata gap (%) terhadap Z_opt sepanjang grid evaluasi (skala log)."""
    out = []
    for (ins, s_, _seed), h in riw_alg.items():
        if s_ != sk or not h:
            continue
        if inst_filter and ins != inst_filter:
            continue
        zopt = opt_map[ins]
        ev = np.array([x[0] for x in h])
        z = np.array([x[1] for x in h])
        idx = np.searchsorted(ev, grid, side="right") - 1
        out.append(np.where(idx >= 0, 100.0 * (z[np.clip(idx, 0, None)] - zopt) / zopt, np.nan))
    if not out:
        return None
    return np.nanmean(np.array(out), axis=0)


def plot_konvergensi_tbs(riw: dict, df_sk: pd.DataFrame, opt_df: pd.DataFrame, algs: list, sk: str,
                         ui, inst_filter: str | None = None):
    opt_map = opt_df["Z_opt"].to_dict()
    maks = kt.SKENARIO[sk].anggaran
    grid = np.unique(np.round(np.logspace(0, np.log10(max(maks, 10)), 250)).astype(int))
    fig = go.Figure()
    for a in urut_alg_tbs(algs):
        if a in ("G0", "SM") or a not in riw or not riw[a]:
            continue
        y = kurva_konvergensi_tbs(riw[a], opt_map, sk, grid, inst_filter)
        if y is None:
            continue
        dash = "dash" if a.startswith("ACO-") else "solid"
        fig.add_trace(go.Scatter(
            x=grid, y=y, mode="lines", name=NAMA_TBS.get(a, a),
            line=dict(width=2.5 if not a.startswith("ACO-") else 1.6, color=warna_tbs(ui, a), dash=dash),
            hovertemplate="%{x:,} evaluasi<br>gap %{y:.4f}%<extra>" + NAMA_TBS.get(a, a) + "</extra>",
        ))
    # Garis horizontal baseline deterministik (SM dan G0)
    for base in ("SM", "G0"):
        g_base = df_sk[df_sk["algoritma"] == base]
        if len(g_base):
            v = float(g_base["gap_opt"].mean())
            fig.add_hline(y=v, line_dash="dot", line_color=warna_tbs(ui, base), line_width=1.4,
                          annotation_text=f"{PENDEK_TBS[base]} ({ui.angka(v, 2)}%)",
                          annotation_position="top right" if base == "G0" else "bottom right")
    if sk == "S1":
        for x_ref, lbl in ((2000, "S2a (2.000)"), (5000, "S2b (5.000)")):
            fig.add_vline(x=x_ref, line_dash="dot", line_color="#9FB8C4", line_width=1.1,
                          annotation_text=lbl, annotation_position="top")
    cakupan = inst_filter if inst_filter else "rata-rata 12 instance"
    ui.gaya(
        fig, height=450, title=f"Konvergensi gap terhadap optimum eksak ({sk}, {cakupan})",
        xaxis=dict(type="log", title="Jumlah evaluasi fungsi objektif (skala log)"),
        yaxis=dict(title="Gap rata-rata terhadap Z_opt (%)", rangemode="tozero"),
        hovermode="x unified", legend=dict(orientation="h", y=-0.22, x=0),
    )
    return fig


def plot_sebaran_gap_tbs(df_sk: pd.DataFrame, ui, judul: str):
    fig = go.Figure()
    for a in urut_alg_tbs(df_sk["algoritma"].unique()):
        if a in ("G0", "SM"):
            continue
        vals = df_sk[df_sk["algoritma"] == a]["gap_opt"]
        fig.add_trace(go.Box(
            y=vals, name=NAMA_TBS.get(a, a), marker_color=warna_tbs(ui, a),
            boxpoints="outliers", marker=dict(size=6, opacity=0.7),
            line=dict(width=1.7), fillcolor="rgba(0,0,0,0)",
            hovertemplate="Gap %{y:.3f}%<extra>" + NAMA_TBS.get(a, a) + "</extra>",
        ))
    ui.gaya(fig, height=420, title=judul, yaxis=dict(title="Gap terhadap Z_opt (%)", rangemode="tozero"),
            showlegend=False)
    return fig


def tabel_mingguan_tbs(df_s1: pd.DataFrame, opt_df: pd.DataFrame, algs: list):
    """Perbandingan total jarak mingguan (Senin–Sabtu) Blok P & Blok Q vs optimum & paper Yuliza (2025)."""
    opt_p = float(opt_df[opt_df.index.str.startswith("P")]["Z_opt"].sum())
    opt_q = float(opt_df[opt_df.index.str.startswith("Q")]["Z_opt"].sum())
    opt_tot = opt_p + opt_q
    baris = [{
        "Metode": "Optimum eksak (acuan Z*)", "Blok P terbaik (km)": opt_p, "Blok Q terbaik (km)": opt_q,
        "Total terbaik (km)": opt_tot, "Total rata-rata (km)": opt_tot, "Gap total rata-rata (%)": 0.0,
    }]
    for a in urut_alg_tbs(algs):
        g = df_s1[df_s1["algoritma"] == a]
        if not len(g):
            continue
        gp, gq = g[g["instance"].str.startswith("P")], g[g["instance"].str.startswith("Q")]
        bp = float(gp.groupby("instance")["Z"].min().sum())
        bq = float(gq.groupby("instance")["Z"].min().sum())
        rp = float(gp.groupby("instance")["Z"].mean().sum())
        rq = float(gq.groupby("instance")["Z"].mean().sum())
        tot_r = rp + rq
        gap_tot = 100.0 * (tot_r - opt_tot) / opt_tot
        baris.append({
            "Metode": NAMA_TBS.get(a, a), "Blok P terbaik (km)": bp, "Blok Q terbaik (km)": bq,
            "Total terbaik (km)": bp + bq, "Total rata-rata (km)": tot_r,
            "Gap total rata-rata (%)": 0.0 if abs(gap_tot) < 1e-10 else gap_tot,
        })
    for m_kode, label in (("SM", "Paper Yuliza (2025): Saving Matrix"), ("GA", "Paper Yuliza (2025): GA")):
        tp = float(sum(x[0] for x in kt.PAPER[("P", m_kode)]))
        tq = float(sum(x[0] for x in kt.PAPER[("Q", m_kode)]))
        tot = tp + tq
        baris.append({
            "Metode": label, "Blok P terbaik (km)": tp, "Blok Q terbaik (km)": tq,
            "Total terbaik (km)": tot, "Total rata-rata (km)": tot,
            "Gap total rata-rata (%)": 100.0 * (tot - opt_tot) / opt_tot,
        })
    return pd.DataFrame(baris)


def kesimpulan_tbs(d_all: pd.DataFrame, ui):
    """Peringkat otomatis lintas skenario S1/S2a/S2b (gaya identik dengan Kasus 1)."""
    algs = [a for a in urut_alg_tbs(d_all["algoritma"].unique()) if a not in ("G0", "SM") and not a.startswith("ACO-")]
    if len(algs) < 2:
        return
    d = d_all[d_all["algoritma"].isin(algs)]
    sks = [k for k in kt.SKENARIO if k in set(d["skenario"])]
    per = {}
    for k in sks:
        dk = d[d["skenario"] == k]
        t = dk.groupby("algoritma").agg(
            gap=("gap_opt", "mean"),
            capai=("capai_opt", lambda x: 100.0 * x.mean()),
            ev=("eval_terbaik", "mean"),
        ).sort_values(["gap", "capai", "ev"], ascending=[True, False, True])
        t["peringkat"] = range(1, len(t) + 1)
        per[k] = t
    rank = pd.DataFrame({k: per[k]["peringkat"] for k in sks}).loc[algs]
    menang = {a: sum(per[k].index[0] == a for k in sks) for a in algs}
    gap_rata = {a: float(np.mean([per[k].loc[a, "gap"] for k in sks])) for a in algs}
    urut = sorted(algs, key=lambda a: (rank.loc[a].mean(), -menang[a], gap_rata[a]))
    juara = urut[0]
    s1 = per.get("S1")
    tercepat = s1["ev"].idxmin() if s1 is not None else juara
    stabil = max(algs, key=lambda a: (np.mean([per[k].loc[a, "capai"] for k in sks]), -rank.loc[a].mean()))

    ui.bagian(
        "Kesimpulan lintas skenario (Kasus 2 TBS)",
        "Peringkat tiap skenario disusun dari gap rata-rata terhadap optimum eksak (360 run = 12 instance × 30 seed), "
        "lalu % capaian optimum, lalu evaluasi ke solusi terbaik. Baseline deterministik dan varian ACO tidak ikut diperingkat.",
    )
    ui.kartu([
        ("Terbaik keseluruhan", PENDEK_TBS.get(juara, juara),
         f"peringkat rata-rata {ui.angka(rank.loc[juara].mean())}, juara di {menang[juara]} dari {len(sks)} skenario",
         warna_tbs(ui, juara)),
        ("Paling cepat (S1)", PENDEK_TBS.get(tercepat, tercepat),
         f"rata-rata {ui.angka(s1.loc[tercepat, 'ev'], 0)} evaluasi ke solusi terbaik" if s1 is not None else "",
         warna_tbs(ui, tercepat)),
        ("Paling sering optimum", PENDEK_TBS.get(stabil, stabil),
         f"rata-rata {ui.angka(np.mean([per[k].loc[stabil, 'capai'] for k in sks]), 1)}% run capai optimum di semua skenario",
         warna_tbs(ui, stabil)),
    ])
    z = rank.loc[urut, sks].values
    teks = [[
        f"#{int(rank.loc[a, k])}<br>gap {ui.angka(per[k].loc[a, 'gap'], 3)}%<br>opt {ui.angka(per[k].loc[a, 'capai'], 1)}%"
        for k in sks
    ] for a in urut]
    fig = go.Figure(go.Heatmap(
        z=z, x=[SK_TBS_PENDEK[k] for k in sks],
        y=[f"{NAMA_TBS.get(a, a)}  (rata-rata #{ui.angka(rank.loc[a].mean())})" for a in urut],
        text=teks, texttemplate="%{text}", textfont=dict(size=13), xgap=3, ygap=3,
        colorscale=[[0, ui.SLATE], [0.5, ui.TEAL], [1, ui.MINT]], zmin=1, zmax=len(algs), showscale=False,
        hovertemplate="%{y}<br>%{x}<br>%{text}<extra></extra>",
    ))
    ui.gaya(fig, height=110 + 70 * len(urut), title="Peringkat per skenario Kasus 2 (1 = terbaik, makin gelap makin baik)")
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_xaxes(side="top", showgrid=False)
    fig.update_layout(margin=dict(l=10, r=10, t=90, b=10))
    st.plotly_chart(fig, key="tbs_kesimpulan_heatmap", **ui.W)


# =============================================================================
# Entrypoint Kasus 2 (CVRP umum + benchmark TBS) yang dipanggil dari app_dashboard.py
# =============================================================================
def tampil_cvrp(mode: str, ui):
    hasil_dir = ui.DIR / "hasil_tbs"

    # -------------------------------------------------------------------------
    # MODE 1: Hasil eksperimen Kasus 2
    # -------------------------------------------------------------------------
    if mode == "Hasil eksperimen":
        @st.cache_data
        def muat_hasil_tbs(tanda):
            opt_df = pd.read_excel(hasil_dir / "optimum.xlsx").set_index("instance")
            df = pd.concat([pd.read_excel(f) for f in sorted(glob.glob(str(hasil_dir / "hasil_*.xlsx")))],
                           ignore_index=True)
            riw = {}
            for f in glob.glob(str(hasil_dir / "riwayat_*.pkl")):
                riw[Path(f).stem.replace("riwayat_", "")] = pd.read_pickle(f)
            df["seed"] = df["seed"].astype(str)
            df["capai_opt"] = df["capai_opt"].astype(bool)
            return df, riw, opt_df

        berkas = sorted(glob.glob(str(hasil_dir / "hasil_*.xlsx")))
        if not berkas or not (hasil_dir / "optimum.xlsx").exists():
            st.warning("Belum ada berkas hasil Kasus 2. Jalankan `python jalankan_tbs.py` dulu di folder `kode/`.")
            st.stop()
        tanda = tuple((f, Path(f).stat().st_mtime) for f in berkas + [str(hasil_dir / "optimum.xlsx")])
        df, riw, opt_df = muat_hasil_tbs(tanda)

        with st.sidebar:
            ui.html('<div class="sb-judul">Opsi Kasus 2</div>')
            varian = st.toggle("Tampilkan varian ACO (AS, ACS tanpa 2-opt)", value=False, key="tbs_varian")
            cakupan = st.selectbox("Cakupan instance", ["Semua 12 instance"] + kt.INSTANCE, key="tbs_cakupan")

        sk = st.radio("Skenario TBS", list(kt.SKENARIO), format_func=lambda k: SK_TBS_PENDEK[k],
                      horizontal=True, label_visibility="collapsed", key="tbs_skenario")
        alg_tampil = [a for a in df["algoritma"].unique() if varian or not a.startswith("ACO-")]
        d_all = df[df["algoritma"].isin(alg_tampil)]
        inst_filter = None if cakupan == "Semua 12 instance" else cakupan
        d_view = d_all if inst_filter is None else d_all[d_all["instance"] == inst_filter]
        d_sk = d_view[d_view["skenario"] == sk]
        R = ringkas_tbs(d_sk, opt_df, satu_instance=inst_filter is not None)

        utama = R[~R["Kode"].isin(["G0", "SM"])]
        terbaik = utama.sort_values(["Gap rata-rata (%)", "Capai optimum (%)", "Evaluasi ke terbaik"],
                                    ascending=[True, False, True]).iloc[0]
        sm_row = R[R["Kode"] == "SM"]
        z_opt_kpi = float(opt_df.loc[inst_filter, "Z_opt"]) if inst_filter else float(opt_df["Z_opt"].sum())
        opt_ket = f"instance {inst_filter} (eksak)" if inst_filter else "jumlah optimum 12 instance (Blok P + Q)"

        isi = [
            ("Optimum eksak (Z*)", f"{ui.angka(z_opt_kpi, 1)} km", opt_ket, ui.SLATE),
            ("Gap rata-rata terbaik", f"{ui.angka(terbaik['Gap rata-rata (%)'], 4)}%",
             f"{terbaik['Algoritma']} ({sk})", warna_tbs(ui, terbaik["Kode"])),
            ("Capai optimum tertinggi", f"{ui.angka(terbaik['Capai optimum (%)'], 1)}%",
             f"{terbaik['Algoritma']}, {int(terbaik['Run'])} run", warna_tbs(ui, terbaik["Kode"])),
        ]
        if len(sm_row):
            sm_gap = float(sm_row["Gap rata-rata (%)"].iloc[0])
            isi.append(("Pembanding Saving Matrix", f"{ui.angka(sm_gap, 3)}%",
                        f"gap rata-rata SM ({ui.angka(sm_row['Capai optimum (%)'].iloc[0], 1)}% opt)",
                        warna_tbs(ui, "SM")))
        ui.kartu(isi)
        ui.catatan("Skenario <b>S3 (jendela waktu tegas) tidak diterapkan</b> pada Kasus 2 karena model CVRP TBS hanya "
                   "memiliki batasan kapasitas truk 10 ton tanpa jendela waktu.")

        tab = st.tabs([
            "Ringkasan", "Matriks 12 instance", "Sebaran & konvergensi",
            "Rute & muatan truk", "Antar-skenario & paper", "Unduh data",
        ])

        with tab[0]:
            sub = (f"Agregat 12 instance × 30 seed = 360 run per algoritma metaheuristik."
                   if inst_filter is None else f"Hasil khusus instance {inst_filter} (30 seed).")
            ui.bagian(SK_TBS_LABEL[sk], sub)
            tampil_tabel_tbs(R, ui)
            st.caption("Catatan waktu: hasil TS baru dijalankan pada Python 3.14.4 (11 proses), sedangkan algoritma lain "
                       "dari sesi sebelumnya (Python 3.11.9, 15 proses). Kolom waktu tidak dipakai untuk klaim kecepatan langsung.")

        with tab[1]:
            ui.bagian("Performa pada setiap instance (Blok P & Blok Q)",
                      "Bandingkan konsistensi algoritma pada 12 instance harian Senin–Sabtu.")
            metrik = st.radio("Metrik heatmap", ["Capai optimum (%)", "Gap rata-rata (%)", "Jarak rata-rata (km)"],
                              horizontal=True, key="tbs_hm_metrik")
            d_sk_all = d_all[d_all["skenario"] == sk]
            algs_hm = urut_alg_tbs(d_sk_all["algoritma"].unique())
            if metrik == "Capai optimum (%)":
                piv = 100.0 * d_sk_all.pivot_table(index="algoritma", columns="instance", values="capai_opt", aggfunc="mean")
                piv = piv.reindex(index=algs_hm, columns=kt.INSTANCE)
                cscale = [[0, ui.MINT], [0.5, ui.TEAL], [1, ui.SLATE]]
                zmin, zmax = 0, 100
                fmt_sel = lambda v: f"{v:.0f}%"
            elif metrik == "Gap rata-rata (%)":
                piv = d_sk_all.pivot_table(index="algoritma", columns="instance", values="gap_opt", aggfunc="mean")
                piv = piv.reindex(index=algs_hm, columns=kt.INSTANCE)
                cscale = [[0, ui.SLATE], [0.4, ui.TEAL], [1, ui.MINT]]
                zmin, zmax = 0, max(float(piv.max().max()), 0.5)
                fmt_sel = lambda v: f"{v:.2f}%"
            else:
                piv = d_sk_all.pivot_table(index="algoritma", columns="instance", values="Z", aggfunc="mean")
                piv = piv.reindex(index=algs_hm, columns=kt.INSTANCE)
                cscale = [[0, ui.SLATE], [0.5, ui.TEAL], [1, ui.MINT]]
                zmin, zmax = float(piv.min().min()), float(piv.max().max())
                fmt_sel = lambda v: f"{v:.1f}"

            teks_hm = [[fmt_sel(piv.iloc[i, j]) if pd.notna(piv.iloc[i, j]) else "–"
                        for j in range(piv.shape[1])] for i in range(piv.shape[0])]
            fig_hm = go.Figure(go.Heatmap(
                z=piv.values, x=[x.replace("-", "<br>") for x in kt.INSTANCE],
                y=[NAMA_TBS.get(a, a) for a in algs_hm],
                text=teks_hm, texttemplate="%{text}", textfont=dict(size=11), xgap=2, ygap=2,
                colorscale=cscale, zmin=zmin, zmax=zmax, showscale=False,
                hovertemplate="%{y}<br>%{x}<br>" + metrik + ": %{text}<extra></extra>",
            ))
            ui.gaya(fig_hm, height=130 + 46 * len(algs_hm), title=f"{metrik} per instance · {sk}")
            fig_hm.update_yaxes(autorange="reversed", showgrid=False)
            fig_hm.update_xaxes(side="top", showgrid=False)
            fig_hm.update_layout(margin=dict(l=10, r=10, t=90, b=10))
            st.plotly_chart(fig_hm, key="tbs_hm_fig", **ui.W)

            with st.expander("Tabel acuan optimum eksak 12 instance"):
                tb_opt = opt_df.reset_index()[["instance", "n_tph", "muatan_total", "Z_opt", "kendaraan_opt", "rute_opt"]]
                tb_opt.columns = ["Instance", "TPH aktif", "Total muatan sisa (ton)", "Jarak optimum (km)", "Truk optimum", "Rute optimum"]
                st.dataframe(tb_opt.style.format({"Total muatan sisa (ton)": "{:.2f}", "Jarak optimum (km)": "{:.1f}"}),
                             hide_index=True, **ui.W)

        with tab[2]:
            ui.bagian("Konvergensi rata-rata terhadap optimum eksak",
                      "Makin cepat turun mendekati 0%, makin efisien algoritma pada anggaran evaluasi kecil.")
            st.plotly_chart(plot_konvergensi_tbs(riw, d_sk, opt_df, alg_tampil, sk, ui, inst_filter),
                            key="tbs_konv", **ui.W)
            ui.bagian("Sebaran gap per ulangan",
                      "Menunjukkan konsistensi algoritma pada seluruh ulangan (nilai 0 berarti tepat optimum eksak).")
            st.plotly_chart(plot_sebaran_gap_tbs(d_sk, ui, f"Sebaran gap terhadap Z_opt · {sk} ({cakupan})"),
                            key="tbs_sebaran", **ui.W)
            det_info = []
            for base in ("SM", "G0"):
                gb = d_sk[d_sk["algoritma"] == base]
                if len(gb):
                    det_info.append(f"{PENDEK_TBS[base]}: gap {ui.angka(gb['gap_opt'].mean(), 3)}%")
            if det_info:
                st.caption("Algoritma deterministik tidak digambar di boxplot — " + " | ".join(det_info) + ".")

        with tab[3]:
            ui.bagian("Rute & utilisasi muatan truk",
                      "Pilih instance dan metode untuk melihat skema jalur 2D (MDS), pemadatan truk 10 ton, dan rincian rute.")
            c1, c2 = st.columns([1, 2])
            ins_pilih = c1.selectbox("Instance", kt.INSTANCE,
                                     index=kt.INSTANCE.index(inst_filter) if inst_filter else 0, key="tbs_rute_inst")
            d_ins = d_all[(d_all["skenario"] == sk) & (d_all["instance"] == ins_pilih)]
            opsi_metode = ["OPT"] + urut_alg_tbs(d_ins["algoritma"].unique())
            met_pilih = c2.radio("Metode", opsi_metode, format_func=lambda a: PENDEK_TBS.get(a, a),
                                 horizontal=True, key="tbs_rute_met")
            data_ins = kt.instance(ins_pilih)
            z_opt_ins = float(opt_df.loc[ins_pilih, "Z_opt"])
            if met_pilih == "OPT":
                rute = parse_rute_opt_str(opt_df.loc[ins_pilih, "rute_node"])
                z_val = z_opt_ins
                ket_sumber = "solusi eksak Held-Karp + set partitioning"
            else:
                baris = d_ins[d_ins["algoritma"] == met_pilih].sort_values("Z").iloc[0]
                rute = parse_rute_node(baris["rute"])
                z_val = float(baris["Z"])
                ket_sumber = f"ulangan terbaik {sk} (seed {baris['seed']})"

            tb_rute = rincian_rute_tbs(data_ins, rute)
            gap_val = 100.0 * (z_val - z_opt_ins) / z_opt_ins
            if abs(gap_val) < 1e-10:
                gap_val = 0.0
            w_aksen = warna_tbs(ui, met_pilih)
            ui.kartu([
                ("Jumlah truk", f"{len(rute)}", f"optimum {int(opt_df.loc[ins_pilih, 'kendaraan_opt'])} truk", w_aksen),
                ("Total jarak", f"{ui.angka(z_val, 1)} km",
                 f"gap {ui.angka(gap_val, 3)}% vs Z_opt ({ui.angka(z_opt_ins, 1)} km)", w_aksen),
                ("Total muatan sisa", f"{ui.angka(data_ins.q.sum(), 2)} ton", f"{data_ins.n_pel} TPH aktif", w_aksen),
                ("Utilisasi rata-rata", f"{ui.angka(tb_rute['Utilisasi (%)'].mean(), 1)}%", ket_sumber, w_aksen),
            ])
            g1, g2 = st.columns([1.15, 1])
            with g1:
                st.plotly_chart(plot_skema_rute_tbs(data_ins, rute, f"Skema rute {PENDEK_TBS.get(met_pilih, met_pilih)} · {ins_pilih}", ui),
                                key="tbs_skema_fig", **ui.W)
            with g2:
                st.plotly_chart(plot_muatan_truk(data_ins, rute, f"Pemadatan muatan truk · {ins_pilih}", ui),
                                key="tbs_muatan_fig", **ui.W)
            st.caption("Skema 2D diproyeksikan dari matriks jarak Tabel 5–6 paper (Classical MDS) karena paper tidak "
                       "menyertakan koordinat GPS; semua jarak dan kapasitas dihitung persis dari matriks paper.")
            t1, t2 = st.columns([1.3, 1])
            with t1:
                ui.bagian("Rincian rute per truk")
                st.dataframe(tb_rute.style.format({"Muatan (ton)": "{:.2f}", "Utilisasi (%)": "{:.1f}", "Jarak (km)": "{:.1f}"}),
                             hide_index=True, **ui.W)
            with t2:
                ui.bagian("Audit kelayakan")
                st.dataframe(cek_kendala_tbs(data_ins, rute, z_val), hide_index=True, **ui.W)

        with tab[4]:
            kesimpulan_tbs(d_all, ui)
            ui.bagian("Ringkasan antar-skenario (S1 · S2a · S2b)",
                      "Kiri: gap rata-rata terhadap Z_opt (%). Kanan: persentase ulangan mencapai optimum eksak (%).")
            algs_piv = urut_alg_tbs(d_all["algoritma"].unique())
            sks_ada = [k for k in kt.SKENARIO if k in set(d_all["skenario"])]
            a1, a2 = st.columns(2)
            with a1:
                p_gap = d_all.pivot_table(index="algoritma", columns="skenario", values="gap_opt", aggfunc="mean")
                p_gap = p_gap.reindex(index=algs_piv, columns=sks_ada)
                st.dataframe(p_gap.rename(index=NAMA_TBS).style.format("{:.4f}"), **ui.W)
            with a2:
                p_opt = 100.0 * d_all.pivot_table(index="algoritma", columns="skenario", values="capai_opt", aggfunc="mean")
                p_opt = p_opt.reindex(index=algs_piv, columns=sks_ada)
                st.dataframe(p_opt.rename(index=NAMA_TBS).style.format("{:.2f}"), **ui.W)

            ui.bagian("Total jarak mingguan (S1) vs paper Yuliza dkk. (2025)",
                      "Jumlah jarak 6 hari (Senin–Sabtu) untuk Blok P, Blok Q, dan gabungan 12 instance.")
            tb_ming = tabel_mingguan_tbs(d_all[d_all["skenario"] == "S1"], opt_df, alg_tampil)
            st.dataframe(tb_ming.style.format({
                "Blok P terbaik (km)": "{:.1f}", "Blok Q terbaik (km)": "{:.1f}",
                "Total terbaik (km)": "{:.1f}", "Total rata-rata (km)": "{:.2f}",
                "Gap total rata-rata (%)": "{:.3f}",
            }), hide_index=True, **ui.W)

        with tab[5]:
            ui.bagian("Unduh data Kasus 2 (TBS)",
                      "Ringkasan 3 skenario, rekap 12 instance, total mingguan vs paper, dan optimum eksak dalam satu Excel.")
            buf = io.BytesIO()
            with pd.ExcelWriter(buf, engine="openpyxl") as w:
                for s_ in kt.SKENARIO:
                    ds_ = d_all[d_all["skenario"] == s_]
                    if len(ds_):
                        ringkas_tbs(ds_, opt_df, satu_instance=False).to_excel(w, sheet_name=f"Ringkasan_{s_}", index=False)
                opt_df.reset_index().to_excel(w, sheet_name="Optimum_eksak", index=False)
                tabel_mingguan_tbs(d_all[d_all["skenario"] == "S1"], opt_df, alg_tampil).to_excel(
                    w, sheet_name="Total_mingguan_S1", index=False)
            st.download_button("Unduh ringkasan Kasus 2 (Excel)", buf.getvalue(),
                               file_name="Ringkasan_UAS_Kasus2_TBS.xlsx", type="primary", key="tbs_unduh")
        st.stop()

    # -------------------------------------------------------------------------
    # MODE 2: Simulasi langsung Kasus 2 (CVRP umum: data TBS atau unggah Excel)
    # -------------------------------------------------------------------------
    with st.sidebar:
        ui.html('<div class="sb-judul">Data CVRP</div>')
        berkas_cvrp = st.file_uploader("Unggah Excel CVRP (.xlsx)", type=["xlsx"], key="tbs_upload")
        st.download_button("Unduh template Excel CVRP", buat_template_cvrp(),
                           file_name="Template_CVRP_Kasus2.xlsx", key="tbs_dl_tpl")
        if berkas_cvrp is None:
            ins_sim = st.selectbox("Atau pilih benchmark TBS", kt.INSTANCE, key="tbs_sim_inst")
        else:
            ins_sim = berkas_cvrp.name
        ui.html('<div class="sb-judul">Pengaturan Kasus 2</div>')
        sk_sim = st.selectbox("Skenario", list(kt.SKENARIO), format_func=lambda k: SK_TBS_LABEL[k], key="tbs_sim_sk")
        tersedia = ["SM"] + [a for a in ["G0", "GA0", "ACO", "TS", "LB"] if a in ALGORITMA]
        algs_sim = st.multiselect("Algoritma", tersedia, default=[a for a in ["SM", "ACO", "TS", "LB"] if a in tersedia],
                                  format_func=lambda a: NAMA_TBS.get(a, a), key="tbs_sim_algs")
        ulangan = st.number_input("Jumlah ulangan (seed berbeda)", 1, 15, 1 if ui.DI_BROWSER else 3, key="tbs_sim_ul")
        seed0 = st.number_input("Seed awal", 0, 10**6, 2026, key="tbs_sim_seed")

        p_aco_def = dict(kt.param_tbs("ACO")[0])
        with st.expander("Parameter ACO (Kasus 2)"):
            p_aco = dict(p_aco_def)
            varian_list = ["ACS+LS", "ACS", "AS"]
            v_idx = varian_list.index(p_aco.get("varian", "ACS+LS")) if p_aco.get("varian") in varian_list else 0
            p_aco["varian"] = st.selectbox("Varian", varian_list, index=v_idx, key="tbs_p_aco_v",
                                           format_func=lambda v: {"ACS+LS": "ACS + 2-opt", "ACS": "ACS", "AS": "Ant System"}[v])
            p_aco["n_semut"] = st.slider("Jumlah semut", 5, 50, int(p_aco.get("n_semut", 30)), 5, key="tbs_p_aco_n")
            p_aco["beta"] = st.slider("β (bobot visibility)", 1.0, 5.0, float(p_aco.get("beta", 3.0)), 0.5, key="tbs_p_aco_b")
            p_aco["rho"] = st.slider("ρ (laju penguapan)", 0.05, 0.9, float(p_aco.get("rho", 0.3)), 0.05, key="tbs_p_aco_r")
            p_aco["q0"] = st.slider("q0 (peluang eksploitasi)", 0.0, 1.0, float(p_aco.get("q0", 0.5)), 0.05, key="tbs_p_aco_q")
            if p_aco["varian"] == "AS":
                p_aco.pop("q0", None)

        p_ts_def = dict(kt.param_tbs("TS")[0]) if "TS" in ALGORITMA else {"tenure": 15, "variasi": 2}
        with st.expander("Parameter Tabu Search (Alfan)"):
            p_ts = dict(
                tenure=int(st.slider("Tabu tenure", 3, 25, int(p_ts_def.get("tenure", 15)), 1, key="tbs_p_ts_t")),
                variasi=int(st.slider("Variasi tenure (±)", 0, 5, int(p_ts_def.get("variasi", 2)), 1, key="tbs_p_ts_v")),
            )

        p_lb_def = dict(kt.param_tbs("LB")[0]) if "LB" in ALGORITMA else None
        p_lb = dict(p_lb_def) if p_lb_def else None
        if p_lb is not None:
            with st.expander("Parameter Lovebird (Hafidz)"):
                p_lb["population"] = int(st.slider("Ukuran populasi", 10, 80, int(p_lb.get("population", 50)), 5, key="tbs_p_lb_pop"))
                p_lb["max_loop"] = int(st.slider("Max loop lokal", 0, 40, int(p_lb.get("max_loop", 10)), 2, key="tbs_p_lb_loop"))
                p_lb["elite"] = int(st.slider("Jumlah elit", 1, 5, int(p_lb.get("elite", 2)), 1, key="tbs_p_lb_el"))

        if ui.DI_BROWSER:
            st.caption("Versi web berjalan di browser; mulai dari 1 ulangan atau skenario S2a/S2b agar cepat.")
        jalan = st.button("Jalankan optimasi CVRP", type="primary", disabled=not algs_sim, key="tbs_sim_go", **ui.W)

    pakai_unggah = berkas_cvrp is not None
    if pakai_unggah:
        try:
            data_sim = baca_excel_cvrp(berkas_cvrp, berkas_cvrp.name)
            uc.Dekoder(data_sim)
        except Exception as err:
            st.error(f"Berkas CVRP tidak dapat dipakai: {err}")
            st.stop()
        # Hitung optimum eksak otomatis hanya bila ukuran kecil (n <= 12) agar browser tetap responsif
        if data_sim.n_pel <= 12:
            opt_calc = kt.optimum(data_sim)
            z_opt_sim, k_opt_sim, rute_opt_sim = float(opt_calc["Z"]), len(opt_calc["rute"]), opt_calc["rute"]
            punya_eksak = True
        else:
            z_opt_sim, k_opt_sim, rute_opt_sim = None, None, None
            punya_eksak = False
    else:
        data_sim = kt.instance(ins_sim)
        opt_path = hasil_dir / "optimum.xlsx"
        if opt_path.exists():
            opt_row = pd.read_excel(opt_path).set_index("instance").loc[ins_sim]
            z_opt_sim = float(opt_row["Z_opt"])
            k_opt_sim = int(opt_row["kendaraan_opt"])
            rute_opt_sim = parse_rute_opt_str(opt_row["rute_node"])
        else:
            opt_calc = kt.optimum(data_sim)
            z_opt_sim, k_opt_sim, rute_opt_sim = float(opt_calc["Z"]), len(opt_calc["rute"]), opt_calc["rute"]
        punya_eksak = True

    sat_q, sat_d = satuan_cvrp(data_sim)
    kunci_data = f"{ins_sim}:{data_sim.n_pel}:{float(data_sim.q.sum()):.4f}:{float(data_sim.D.sum()):.4f}"

    if jalan:
        skn = kt.SKENARIO[sk_sim]
        tugas = []
        for a in algs_sim:
            stokastik = False if a == "SM" else ALGORITMA[a][2]
            seeds = range(int(seed0), int(seed0) + int(ulangan)) if stokastik else [None]
            for s in seeds:
                tugas.append((a, s))
        bar = st.progress(0.0)
        hasil = []
        for i, (a, s) in enumerate(tugas):
            bar.progress(i / len(tugas), text=f"{NAMA_TBS.get(a, a)}, seed {s if s is not None else '-'} ({i + 1}/{len(tugas)})")
            if a == "SM":
                r = kt.run_sm(data_sim, skn)
            else:
                fungsi, default_p, _ = ALGORITMA[a]
                par_pakai = {"ACO": p_aco, "TS": p_ts, "LB": p_lb}.get(a, default_p)
                r = fungsi(data_sim, skn, s, par_pakai)
            r["algoritma"] = a
            r["instance"] = ins_sim
            r["rute_label"] = label_rute_cvrp(data_sim, parse_rute_node(r["rute"]))
            hasil.append(r)
        bar.empty()
        z_acuan = z_opt_sim if punya_eksak else min(r["Z"] for r in hasil)
        k_acuan = k_opt_sim if punya_eksak else min(r["kendaraan"] for r in hasil if abs(r["Z"] - z_acuan) <= 1e-6)
        for r in hasil:
            r["Z_opt"] = z_acuan
            gap_r = 100.0 * (r["Z"] - z_acuan) / z_acuan
            r["gap_opt"] = 0.0 if abs(gap_r) < 1e-10 else gap_r
            r["capai_opt"] = abs(r["Z"] - z_acuan) <= 1e-6
        st.session_state.update(
            run_tbs=hasil, run_tbs_sk=sk_sim, run_tbs_inst=ins_sim, run_tbs_key=kunci_data,
            run_tbs_zref=z_acuan, run_tbs_kref=k_acuan, run_tbs_eksak=punya_eksak, run_tbs_ropt=rute_opt_sim,
        )

    if "run_tbs" not in st.session_state or st.session_state.get("run_tbs_key") != kunci_data:
        ui.bagian(f"Pratinjau data CVRP: {ins_sim}",
                  "Atur skenario, algoritma, dan parameter di panel kiri, lalu tekan Jalankan optimasi CVRP.")
        k_min = int(np.ceil(data_sim.q.sum() / data_sim.par["Q"]))
        if not pakai_unggah:
            blok, hari = ins_sim.split("-")
            j_hari = kt.HARI.index(hari)
            prod_hari = [baris[j_hari] for baris in kt.PRODUKSI[blok]]
            ui.kartu([
                ("TPH bermuatan sisa", f"{data_sim.n_pel}", f"dari 14 TPH di Blok {blok}", ui.TEAL),
                ("Total muatan sisa", f"{ui.angka(data_sim.q.sum(), 2)} {sat_q}", "setelah dikurangi trip penuh 10 ton", ui.TEAL),
                ("Optimum eksak (Z*)", f"{ui.angka(z_opt_sim, 1)} {sat_d}", f"{k_opt_sim} kendaraan (Held-Karp)", ui.SLATE),
                ("Kapasitas kendaraan", f"{ui.angka(data_sim.par['Q'], 0)} {sat_q}", f"batas bawah: {k_min} kendaraan", ui.TEAL),
            ])
            tb_prev = pd.DataFrame({
                "TPH": [f"{blok}{i}" for i in range(1, 15)],
                "Produksi harian (ton)": prod_hari,
                "Trip penuh 10 t": [int(p // kt.Q_TRUK) for p in prod_hari],
                "Muatan sisa (ton)": [round(p - kt.Q_TRUK * int(p // kt.Q_TRUK), 2) for p in prod_hari],
                "Jarak ke pabrik F (km)": [kt.JARAK[blok][0][i] for i in range(1, 15)],
            })
            st.dataframe(tb_prev.style.format({"Produksi harian (ton)": "{:.2f}", "Muatan sisa (ton)": "{:.2f}",
                                               "Jarak ke pabrik F (km)": "{:.1f}"}), hide_index=True, **ui.W)
        else:
            lbl = label_nodes(data_sim)
            acuan_kartu = (f"{ui.angka(z_opt_sim, 1)} {sat_d}", f"{k_opt_sim} kendaraan (optimum eksak)") if punya_eksak else ("Otomatis (BKS)", f"n = {data_sim.n_pel} > 12, acuan Z terbaik simulasi")
            ui.kartu([
                ("Jumlah titik", f"{data_sim.n_pel}", f"selain depot ({lbl[0]})", ui.TEAL),
                ("Total permintaan", f"{ui.angka(data_sim.q.sum(), 2)} {sat_q}", "seluruh titik aktif", ui.TEAL),
                ("Acuan Z*", acuan_kartu[0], acuan_kartu[1], ui.SLATE),
                ("Kapasitas kendaraan", f"{ui.angka(data_sim.par['Q'], 2)} {sat_q}", f"batas bawah: {k_min} kendaraan", ui.TEAL),
            ])
            tb_prev = pd.DataFrame({
                "Node": list(range(len(lbl))),
                "Nama": lbl,
                f"Permintaan ({sat_q})": [round(float(x), 3) for x in data_sim.q],
                f"Jarak ke {lbl[0]} ({sat_d})": [round(float(x), 2) for x in data_sim.D[0]],
            })
            st.dataframe(tb_prev, hide_index=True, **ui.W)
        st.stop()

    hasil = st.session_state["run_tbs"]
    sk_run = st.session_state["run_tbs_sk"]
    z_ref = st.session_state["run_tbs_zref"]
    k_ref = st.session_state["run_tbs_kref"]
    eksak_run = st.session_state["run_tbs_eksak"]
    ropt_run = st.session_state["run_tbs_ropt"]
    riw_sim = {}
    for r in hasil:
        riw_sim.setdefault(r["algoritma"], []).append(r.pop("_riwayat", []) or r.get("_rw", []))
        r["_rw"] = riw_sim[r["algoritma"]][-1]
    df_sim = pd.DataFrame([{k: v for k, v in r.items() if k != "_rw"} for r in hasil])
    df_sim["seed"] = df_sim["seed"].astype(str)
    opt_mini = pd.DataFrame([{"instance": ins_sim, "Z_opt": z_ref, "kendaraan_opt": k_ref}]).set_index("instance")
    R_sim = ringkas_tbs(df_sim, opt_mini, satu_instance=True)

    terbaik = df_sim.sort_values(["Z", "eval_terbaik"]).iloc[0]
    wt = warna_tbs(ui, terbaik["algoritma"])
    ket_acuan = "optimum eksak CVRP" if eksak_run else "Z terbaik pada simulasi ini (BKS)"
    ui.bagian(f"Hasil simulasi CVRP: {ins_sim} · {SK_TBS_LABEL[sk_run]}", f"Dibandingkan terhadap {ket_acuan}.")
    ui.kartu([
        ("Jarak terbaik simulasi", f"{ui.angka(terbaik['Z'], 1)} {sat_d}", NAMA_TBS.get(terbaik["algoritma"]), wt),
        ("Gap terhadap Z*", f"{ui.angka(terbaik['gap_opt'], 4)}%", f"Z* = {ui.angka(z_ref, 1)} {sat_d}", wt),
        ("Jumlah kendaraan", f"{int(terbaik['kendaraan'])}", f"acuan {k_ref} kendaraan", wt),
        ("Evaluasi ke terbaik", f"{ui.angka(terbaik['eval_terbaik'], 0)}", f"dari anggaran {kt.SKENARIO[sk_run].anggaran:,}".replace(",", "."), wt),
    ])

    tab = st.tabs(["Rute & muatan", "Perbandingan", "Konvergensi", "Semua ulangan", "Unduh data"])
    with tab[0]:
        opsi_s = (["OPT"] if eksak_run and ropt_run else []) + urut_alg_tbs(df_sim["algoritma"].unique())
        pil = st.radio("Metode", opsi_s, format_func=lambda a: PENDEK_TBS.get(a, a), horizontal=True, key="tbs_sim_pil")
        if pil == "OPT":
            rute_p, z_p = ropt_run, z_ref
        else:
            b_p = df_sim[df_sim["algoritma"] == pil].sort_values("Z").iloc[0]
            rute_p, z_p = parse_rute_node(b_p["rute"]), float(b_p["Z"])
        g1, g2 = st.columns([1.15, 1])
        with g1:
            st.plotly_chart(plot_skema_rute_tbs(data_sim, rute_p, f"Skema rute {PENDEK_TBS.get(pil, pil)} · {ins_sim}", ui),
                            key="tbs_sim_skema", **ui.W)
        with g2:
            st.plotly_chart(plot_muatan_truk(data_sim, rute_p, f"Muatan kendaraan · {ins_sim}", ui),
                            key="tbs_sim_muatan", **ui.W)
        st.dataframe(rincian_rute_tbs(data_sim, rute_p), hide_index=True, **ui.W)
        st.dataframe(cek_kendala_tbs(data_sim, rute_p, z_p), hide_index=True, **ui.W)
    with tab[1]:
        tampil_tabel_tbs(R_sim, ui)
        if (df_sim.groupby("algoritma").size() > 1).any():
            st.plotly_chart(plot_sebaran_gap_tbs(df_sim, ui, f"Sebaran gap simulasi · {ins_sim}"),
                            key="tbs_sim_seb", **ui.W)
    with tab[2]:
        maks = kt.SKENARIO[sk_run].anggaran
        grid = np.unique(np.round(np.logspace(0, np.log10(max(maks, 10)), 250)).astype(int))
        fig = go.Figure()
        for a in urut_alg_tbs(df_sim["algoritma"].unique()):
            if a in ("G0", "SM"):
                continue
            hs = [h for h in riw_sim.get(a, []) if h]
            if not hs:
                continue
            out = []
            for h in hs:
                ev = np.array([x[0] for x in h])
                z = np.array([x[1] for x in h])
                idx = np.searchsorted(ev, grid, side="right") - 1
                out.append(np.where(idx >= 0, 100.0 * (z[np.clip(idx, 0, None)] - z_ref) / z_ref, np.nan))
            y = np.nanmean(np.array(out), axis=0)
            fig.add_trace(go.Scatter(x=grid, y=y, mode="lines", name=NAMA_TBS.get(a, a),
                                     line=dict(width=2.5, color=warna_tbs(ui, a))))
        ui.gaya(fig, height=430, title=f"Konvergensi simulasi ({ins_sim}, {sk_run})",
                xaxis=dict(type="log", title="Jumlah evaluasi fungsi objektif (skala log)"),
                yaxis=dict(title="Gap rata-rata terhadap Z* (%)", rangemode="tozero"),
                hovermode="x unified", legend=dict(orientation="h", y=-0.22, x=0))
        st.plotly_chart(fig, key="tbs_sim_konv", **ui.W)
    with tab[3]:
        ul = df_sim[["algoritma", "seed", "Z", "gap_opt", "kendaraan", "n_evals", "eval_terbaik", "waktu", "rute_label"]].copy()
        ul["algoritma"] = ul["algoritma"].map(lambda a: NAMA_TBS.get(a, a))
        ul.columns = ["Algoritma", "Seed", f"Jarak ({sat_d})", "Gap (%)", "Kendaraan", "Evaluasi", "Eval ke terbaik", "Waktu (detik)", "Rute"]
        st.dataframe(ul.style.format({f"Jarak ({sat_d})": "{:.2f}", "Gap (%)": "{:.4f}", "Waktu (detik)": "{:.2f}"}),
                     hide_index=True, **ui.W)
    with tab[4]:
        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine="openpyxl") as w:
            R_sim.to_excel(w, sheet_name="Ringkasan", index=False)
            df_sim.to_excel(w, sheet_name="Semua_ulangan", index=False)
        st.download_button("Unduh hasil simulasi CVRP (Excel)", buf.getvalue(),
                           file_name=f"Hasil_Simulasi_CVRP_{Path(ins_sim).stem}_{sk_run}.xlsx", type="primary", key="tbs_sim_unduh")
