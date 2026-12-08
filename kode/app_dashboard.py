"""Dashboard UAS VRPTW: ACO vs Tabu Search vs Lovebird (+ baseline Greedy dan GA dari UTS).

Jalankan:  streamlit run app_dashboard.py

Dua mode:
1. Hasil eksperimen  : membaca hasil/hasil_<ALG>.xlsx dan riwayat_<ALG>.pkl (angka sama dengan laporan).
2. Jalankan optimasi : menjalankan algoritma langsung dengan kerangka UAS (skenario, anggaran evaluasi).
TS dan Lovebird muncul otomatis begitu ts.py / lovebird.py dibuat (lihat daftar_algoritma.py).
"""
import glob
import io
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import uas_core as uc
import vrptw_core as vc
from daftar_algoritma import ALGORITMA, BELUM_ADA, NAMA, PARAM_ACO, PJ, UTAMA

DIR = Path(__file__).parent
CONTOH = DIR / "Data_Paper_Sun2022.xlsx"
HASIL = DIR / "hasil"
DI_BROWSER = sys.platform == "emscripten"
# warna tetap per algoritma (identitas, bukan peringkat)
WARNA = {"ACO": "#257de0", "GA0": "#f47230", "TS": "#00b894", "LB": "#f2a600", "ACO-AS": "#ee7fac",
         "ACO-ACS": "#6a4ce2", "G0": "#666666"}
WARNA_RUTE = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
SK_LABEL = {"S1": "S1 · Kasus utama (40.200 evaluasi)", "S2a": "S2a · Anggaran 2.000 evaluasi",
            "S2b": "S2b · Anggaran 5.000 evaluasi", "S3": "S3 · Jendela waktu tegas (penalti 1.000)"}
TATA = dict(template="simple_white", font=dict(family="Source Sans Pro, sans-serif", size=13),
            margin=dict(l=10, r=10, t=50, b=10), hoverlabel=dict(bgcolor="white"))

st.set_page_config(page_title="Dashboard UAS VRPTW", page_icon="🐜", layout="wide")
_v = tuple(int(x) for x in st.__version__.split(".")[:2])
W = dict(width="stretch") if _v >= (1, 46) else dict(**W)   # kompatibel stlite versi lama


def angka(x, d=2):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "-"
    return f"{x:,.{d}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def urut_alg(daftar):
    pos = {a: i for i, a in enumerate(["ACO", "TS", "LB", "GA0", "G0", "ACO-ACS", "ACO-AS"])}
    return sorted(daftar, key=lambda a: pos.get(a, 99))


def parse_rute(teks):
    return [[int(x) for x in r.split("-")[1:-1]] for r in str(teks).split(" | ")]


@st.cache_data
def muat_jalan():
    p = DIR / "jalan_osm.json"
    if not p.exists():
        return None
    import json
    return json.loads(p.read_text(encoding="utf8"))


def _jalan_cocok(jalan, data):
    """Geometri jalan hanya dipakai bila koordinat datanya sama (bukan Excel unggahan lain)."""
    if jalan is None or len(jalan["koordinat"]) != len(data.lat):
        return False
    return all(abs(x - data.lon[i]) < 1e-6 and abs(y - data.lat[i]) < 1e-6 for i, (x, y) in enumerate(jalan["koordinat"]))


def peta_rute(rute, data, judul, kunci="peta"):
    jalan = muat_jalan()
    ada_jalan = _jalan_cocok(jalan, data)
    pilihan = ["Jalan asli (OpenStreetMap)", "Garis lurus"] if ada_jalan else ["Garis lurus"]
    c1, c2 = st.columns([2, 1])
    gaya = c1.radio("Tampilan rute", pilihan, horizontal=True, key=f"{kunci}_gaya")
    latar = c2.selectbox("Peta dasar", ["Terang", "Jalan (OSM)", "Gelap"], key=f"{kunci}_latar")
    style = {"Terang": "carto-positron", "Jalan (OSM)": "open-street-map", "Gelap": "carto-darkmatter"}[latar]
    pakai_jalan = gaya.startswith("Jalan")
    baru = hasattr(go, "Scattermap")                      # plotly >= 5.24 (MapLibre, tanpa token)
    Peta = go.Scattermap if baru else go.Scattermapbox
    fig = go.Figure()
    km_jalan = 0.0
    for i, r in enumerate(rute):
        t = [0] + r + [0]
        if pakai_jalan:
            lon, lat = [], []
            for a, b in zip(t[:-1], t[1:]):
                seg = jalan["jalan"][f"{a}-{b}"]
                km_jalan += seg["km"]
                lon += [p[0] for p in seg["garis"]]
                lat += [p[1] for p in seg["garis"]]
        else:
            lon, lat = list(data.lon[t]), list(data.lat[t])
        fig.add_trace(Peta(lon=lon, lat=lat, mode="lines", name=f"K{i + 1}: " + "-".join(map(str, t)),
                           line=dict(width=4, color=WARNA_RUTE[i % 8]), hoverinfo="name"))
    n = data.n_pel
    fig.add_trace(Peta(lon=list(data.lon[1:]), lat=list(data.lat[1:]), mode="markers+text", showlegend=False,
                       text=[str(i) for i in range(1, n + 1)], textposition="top right",
                       textfont=dict(size=14, color="#191919"), name="Pelanggan",
                       marker=dict(size=13, color="#191919"),
                       customdata=np.stack([data.q[1:], data.e[1:], data.l[1:]], axis=1),
                       hovertemplate="Pelanggan %{text}<br>Permintaan %{customdata[0]:.2f} t"
                                     "<br>Jendela %{customdata[1]:.1f}–%{customdata[2]:.1f} jam<extra></extra>"))
    fig.add_trace(Peta(lon=[data.lon[0]], lat=[data.lat[0]], mode="markers+text", text=["Depot"], showlegend=False,
                       textposition="bottom right", textfont=dict(size=14, color="#c0392b"), name="Depot",
                       marker=dict(size=20, color="#c0392b"), hovertemplate="Depot (perkiraan dari Gambar 11 paper)<extra></extra>"))
    pusat = dict(lat=float(np.mean(data.lat)), lon=float(np.mean(data.lon)))
    rentang = max(np.ptp(data.lat), np.ptp(data.lon) * np.cos(np.radians(pusat["lat"])))
    zoom = float(np.clip(np.log2(360 / max(rentang, 1e-3)) - 1.3, 3, 16))
    peta_cfg = dict(style=style, center=pusat, zoom=zoom)
    fig.update_layout(**TATA, height=620, title=judul, legend=dict(title="Kendaraan dan rute", bgcolor="rgba(255,255,255,0.85)",
                                                                    x=0.01, y=0.99, xanchor="left", yanchor="top"))
    fig.update_layout(map=peta_cfg) if baru else fig.update_layout(mapbox=peta_cfg)
    st.plotly_chart(fig, key=f"{kunci}_fig", **W)
    if pakai_jalan:
        st.caption(f"Rute digambar mengikuti jalan OpenStreetMap (OSRM): ±{angka(km_jalan, 1)} km lewat jalan. Ini hanya "
                   "visualisasi; biaya dan Z tetap memakai matriks jarak Tabel 5 paper. Koordinat depot adalah perkiraan "
                   "dari Gambar 11 paper, jadi ruas dari/ke depot bisa lebih panjang dari kenyataan.")
    else:
        st.caption("Garis lurus antartitik, bukan jalur jalan sebenarnya.")


def kurva_konvergensi(riwayat_list, grid):
    """riwayat_list: list of [(evaluasi, Z terbaik), ...] -> matriks Z terbaik di setiap titik grid."""
    Y = []
    for h in riwayat_list:
        if not h:
            continue
        ev = np.array([x[0] for x in h]); z = np.array([x[1] for x in h])
        idx = np.searchsorted(ev, grid, side="right") - 1
        Y.append(np.where(idx >= 0, z[np.clip(idx, 0, None)], np.nan))
    return np.array(Y)


def ringkas(df, bks):
    rows = []
    for a, g in df.groupby("algoritma"):
        det = len(g) == 1 and str(g["seed"].iloc[0]) == "-"
        rows.append({"Kode": a, "Algoritma": NAMA.get(a, a), "Ulangan": len(g), "Z rata-rata": g["Z"].mean(),
                     "SD": np.nan if det else g["Z"].std(), "Z terbaik": g["Z"].min(), "Z terburuk": g["Z"].max(),
                     "Gap rata-rata (%)": 100 * (g["Z"].mean() - bks) / bks,
                     "Capai Z* (%)": 100 * (g["Z"] < bks + 1e-6).mean(),
                     "Evaluasi ke solusi terbaik": np.nan if det else g["eval_terbaik"].mean(),
                     "Ulangan layak (%)": 100 * (g["pelanggaran_toleransi"] == 0).mean(),
                     "Waktu (detik)": g["waktu"].mean()})
    r = pd.DataFrame(rows)
    return r.set_index("Kode").loc[urut_alg(r["Kode"])].reset_index()


FMT = {"Z rata-rata": "{:.2f}", "SD": "{:.2f}", "Z terbaik": "{:.2f}", "Z terburuk": "{:.2f}", "Gap rata-rata (%)": "{:.3f}",
       "Capai Z* (%)": "{:.1f}", "Evaluasi ke solusi terbaik": "{:.0f}", "Ulangan layak (%)": "{:.1f}", "Waktu (detik)": "{:.3f}"}


def tampil_tabel(df):
    st.dataframe(df.style.format(FMT, na_rep="-"), hide_index=True, **W)


def plot_sebaran(df, judul):
    fig = go.Figure()
    for a in urut_alg(df["algoritma"].unique()):
        z = df[df.algoritma == a]["Z"]
        fig.add_trace(go.Box(y=z, name=NAMA.get(a, a), marker_color=WARNA.get(a, "#666666"), boxpoints="all",
                             jitter=0.4, pointpos=0, line=dict(width=1.5), fillcolor="rgba(0,0,0,0)",
                             hovertemplate="%{y:.2f}<extra>" + NAMA.get(a, a) + "</extra>"))
    fig.update_layout(**TATA, height=420, title=judul, yaxis_title="Nilai Z per ulangan", showlegend=False)
    return fig


def plot_konvergensi(series, bks, judul, sumbu="Jumlah evaluasi fungsi objektif (skala log)"):
    """series: {alg: list riwayat}; tampilkan gap rata-rata (%) terhadap Z*."""
    maks = max((h[-1][0] for hs in series.values() for h in hs if h), default=10)
    grid = np.unique(np.round(np.logspace(0, np.log10(max(maks, 10)), 250)).astype(int))
    fig = go.Figure()
    for a in urut_alg(series):
        Y = kurva_konvergensi(series[a], grid)
        if not len(Y):
            continue
        y = 100 * (np.nanmean(Y, axis=0) - bks) / bks
        fig.add_trace(go.Scatter(x=grid, y=y, mode="lines", name=NAMA.get(a, a), line=dict(width=2.5, color=WARNA.get(a)),
                                 hovertemplate="%{x:,} evaluasi<br>gap %{y:.3f}%<extra>" + NAMA.get(a, a) + "</extra>"))
    fig.update_layout(**TATA, height=440, title=judul, xaxis=dict(type="log", title=sumbu),
                      yaxis_title="Gap rata-rata terhadap Z* (%)", hovermode="x unified",
                      legend=dict(orientation="h", y=-0.2))
    return fig


# =============================================================================
st.title("Dashboard Optimasi Rute Distribusi (VRPTW) — UAS Soft Computing")
st.caption("ACO (Okky) · Tabu Search (Alfan) · Lovebird (Hafidz), dengan baseline Greedy dan GA dari UTS. "
           "Model dan data Sun dkk. (2022), R-FAPDC: 1 depot, 13 titik distribusi.")

with st.sidebar:
    mode = st.radio("Mode", ["📊 Hasil eksperimen", "▶️ Jalankan optimasi"])
    st.divider()
    st.markdown("**Status algoritma**")
    for a in ["ACO", "TS", "LB"]:
        if a in ALGORITMA:
            ada_hasil = (HASIL / f"hasil_{a}.xlsx").exists()
            st.markdown(f"✅ {NAMA[a]} ({PJ[a]})" + ("" if ada_hasil else " · *hasil eksperimen belum ada*"))
        else:
            st.markdown(f"⏳ {NAMA[a]}: {BELUM_ADA.get(a, '')}")

# =============================================================================
# MODE 1: hasil eksperimen
# =============================================================================
if mode.startswith("📊"):
    @st.cache_data
    def muat_hasil(tanda):
        df = pd.concat([pd.read_excel(f) for f in sorted(glob.glob(str(HASIL / "hasil_*.xlsx")))], ignore_index=True)
        riw = {}
        for f in glob.glob(str(HASIL / "riwayat_*.pkl")):
            riw[Path(f).stem.replace("riwayat_", "")] = pd.read_pickle(f)
        df["seed"] = df["seed"].astype(str)
        return df, riw

    berkas = sorted(glob.glob(str(HASIL / "hasil_*.xlsx")))
    if not berkas:
        st.warning("Belum ada berkas hasil. Jalankan `python jalankan_eksperimen.py G0 GA0 ACO` dulu.")
        st.stop()
    df, riw = muat_hasil(tuple((f, Path(f).stat().st_mtime) for f in berkas))
    data = vc.baca_excel(CONTOH)

    with st.sidebar:
        st.divider()
        sk = st.radio("Skenario", list(uc.SKENARIO), format_func=lambda k: SK_LABEL[k])
        varian = st.toggle("Tampilkan varian ACO (AS, ACS tanpa 2-opt)", value=False)
    alg_tampil = [a for a in df["algoritma"].unique() if varian or not a.startswith("ACO-")]
    d_all = df[df.algoritma.isin(alg_tampil)]
    bks_all = df.groupby("skenario")["Z"].min()          # Z* dihitung dari SEMUA algoritma
    d_sk = d_all[d_all.skenario == sk]
    bks = bks_all[sk]
    R = ringkas(d_sk, bks)

    belum = [a for a in ["TS", "LB"] if a not in df["algoritma"].unique()]
    if belum:
        st.info("Hasil " + " dan ".join(NAMA[a] for a in belum) + " belum tersedia. Setelah file "
                "`hasil_TS.xlsx` / `hasil_LB.xlsx` ada di folder `hasil/`, algoritma itu otomatis tampil di sini.")

    utama = R[R.Kode != "G0"]
    terbaik = utama.sort_values(["Z rata-rata", "Capai Z* (%)", "Evaluasi ke solusi terbaik"],
                                ascending=[True, False, True]).iloc[0]
    k = st.columns(4)
    k[0].metric("Z* (terbaik diketahui)", angka(bks))
    k[1].metric("Z rata-rata terkecil", angka(terbaik["Z rata-rata"]), terbaik["Algoritma"], delta_color="off")
    k[2].metric("Capai Z* — " + terbaik["Kode"], f"{angka(terbaik['Capai Z* (%)'], 1)}%")
    g0 = R[R.Kode == "G0"]
    if len(g0):
        k[3].metric("Selisih vs Greedy", angka(g0["Z rata-rata"].iloc[0] - terbaik["Z rata-rata"]), "poin Z lebih rendah",
                    delta_color="off")

    tab = st.tabs(["Ringkasan", "Sebaran Z", "Konvergensi", "Antar-skenario", "Peta rute terbaik", "Unduh"])
    with tab[0]:
        st.subheader(SK_LABEL[sk])
        tampil_tabel(R)
        st.caption("Capai Z* = persentase ulangan yang mencapai Z terbaik yang diketahui. Evaluasi ke solusi terbaik = "
                   "rata-rata evaluasi ketika solusi terbaik pertama kali ditemukan. Waktu diukur dengan 15 proses paralel "
                   "pada satu laptop (perbandingan relatif).")
    with tab[1]:
        st.plotly_chart(plot_sebaran(d_sk[d_sk.algoritma != "G0"], f"Sebaran Z per ulangan — {sk}"), **W)
        if len(g0):
            st.caption(f"Greedy (G0) deterministik: Z = {angka(g0['Z rata-rata'].iloc[0])} pada skenario ini.")
    with tab[2]:
        series = {a: [h for (s, _), h in riw[a].items() if s == sk] for a in alg_tampil if a in riw and a != "G0"}
        st.plotly_chart(plot_konvergensi(series, bks, f"Konvergensi rata-rata — {sk}"), **W)
        st.caption("Kurva adalah rata-rata solusi terbaik sejauh ini dari semua ulangan. Semakin cepat turun ke 0, "
                   "semakin sedikit evaluasi yang dibutuhkan.")
    with tab[3]:
        m = d_all.groupby(["algoritma", "skenario"])["Z"].agg(["mean"]).reset_index()
        m["capai"] = d_all.groupby(["algoritma", "skenario"]).apply(
            lambda g: 100 * (g["Z"] < bks_all[g.name[1]] + 1e-6).mean(), include_groups=False).values
        a1, a2 = st.columns(2)
        with a1:
            st.markdown("**Z rata-rata**")
            t = m.pivot(index="algoritma", columns="skenario", values="mean").loc[urut_alg(m.algoritma.unique())]
            st.dataframe(t.rename(index=NAMA).style.format("{:.2f}"), **W)
        with a2:
            st.markdown("**Capai Z* (%)**")
            t = m.pivot(index="algoritma", columns="skenario", values="capai").loc[urut_alg(m.algoritma.unique())]
            st.dataframe(t.rename(index=NAMA).style.format("{:.1f}"), **W)
    with tab[4]:
        pilih = st.radio("Algoritma", urut_alg(d_sk.algoritma.unique()), format_func=lambda a: NAMA.get(a, a), horizontal=True)
        baris = d_sk[d_sk.algoritma == pilih].sort_values("Z").iloc[0]
        rute = parse_rute(baris["rute"])
        sol = vc.evaluasi(rute, data)
        peta_rute(rute, data, f"{NAMA.get(pilih, pilih)} — {sk}: {sol['n']} kendaraan, "
                              f"{angka(sol['jarak'], 1)} km (matriks paper), Z = {angka(baris['Z'])}", kunci="peta1")
        c1, c2 = st.columns(2)
        c1.dataframe(vc.tabel_rute(sol, data), hide_index=True, **W)
        c2.dataframe(vc.cek_kendala(sol, data), hide_index=True, **W)
    with tab[5]:
        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine="openpyxl") as w:
            for s in uc.SKENARIO:
                ringkas(d_all[d_all.skenario == s], bks_all[s]).to_excel(w, sheet_name=f"Ringkasan_{s}", index=False)
            d_all.to_excel(w, sheet_name="Semua_ulangan", index=False)
        st.download_button("Unduh ringkasan semua skenario (Excel)", buf.getvalue(), file_name="Ringkasan_UAS_VRPTW.xlsx",
                           type="primary")
    st.stop()

# =============================================================================
# MODE 2: jalankan optimasi
# =============================================================================
with st.sidebar:
    st.divider()
    st.header("1. Data")
    berkas = st.file_uploader("Unggah Excel (format Data_Paper_Sun2022.xlsx)", type=["xlsx"])
    st.download_button("Unduh template Excel", CONTOH.read_bytes(), file_name=CONTOH.name)
    st.header("2. Pengaturan")
    sk = st.selectbox("Skenario", list(uc.SKENARIO), format_func=lambda k: SK_LABEL[k])
    tersedia = [a for a in UTAMA if a in ALGORITMA]
    algs = st.multiselect("Algoritma", tersedia, default=tersedia, format_func=lambda a: NAMA.get(a, a))
    ulangan = st.number_input("Jumlah ulangan (seed berbeda)", 1, 30, 2 if DI_BROWSER else 5)
    seed0 = st.number_input("Seed awal", 0, 10**6, 2026)
    with st.expander("Parameter ACO"):
        p_aco = dict(PARAM_ACO)
        p_aco["varian"] = st.selectbox("Varian", ["ACS+LS", "ACS", "AS"], format_func=lambda v: {"ACS+LS": "ACS + 2-opt", "ACS": "ACS", "AS": "Ant System"}[v])
        p_aco["n_semut"] = st.slider("Jumlah semut", 5, 50, 20, 5)
        p_aco["beta"] = st.slider("β (bobot visibility)", 1.0, 5.0, 3.0, 0.5)
        p_aco["rho"] = st.slider("ρ (laju penguapan)", 0.05, 0.9, 0.3, 0.05)
        p_aco["q0"] = st.slider("q0 (peluang eksploitasi, ACS)", 0.0, 1.0, 0.9, 0.05)
        if p_aco["varian"] == "AS":
            p_aco.pop("q0")
    if DI_BROWSER:
        st.caption("Versi web berjalan di browser, jauh lebih lambat dari Python lokal. Mulai dengan 1–2 ulangan atau skenario S2.")
    jalan = st.button("Jalankan optimasi", type="primary", disabled=not algs, **W)

try:
    data = vc.baca_excel(berkas if berkas is not None else CONTOH)
    uc.Dekoder(data)
except Exception as err:
    st.error(f"Berkas tidak dapat dipakai: {err}")
    st.stop()
nama_data = berkas.name if berkas is not None else CONTOH.name

if jalan:
    skn = uc.SKENARIO[sk]
    tugas = [(a, s) for a in algs for s in ([None] if not ALGORITMA[a][2] else range(int(seed0), int(seed0) + int(ulangan)))]
    bar = st.progress(0.0)
    hasil = []
    for i, (a, s) in enumerate(tugas):
        bar.progress(i / len(tugas), text=f"{NAMA[a]} — seed {s if s is not None else '-'} ({i + 1}/{len(tugas)})")
        fungsi, params, _ = ALGORITMA[a]
        r = fungsi(data, skn, s, p_aco if a == "ACO" else params)
        r["algoritma"] = a
        hasil.append(r)
    bar.empty()
    st.session_state.update(run=hasil, run_sk=sk, run_nama=nama_data)

if "run" not in st.session_state or st.session_state.get("run_nama") != nama_data:
    st.subheader(f"Data: {nama_data}")
    c = st.columns(4)
    c[0].metric("Pelanggan", data.n_pel)
    c[1].metric("Total permintaan", f"{angka(data.q.sum(), 2)} t")
    c[2].metric("Kapasitas kendaraan", f"{angka(data.par['Q'], 1)} t")
    c[3].metric("Kendaraan minimum", int(np.ceil(data.q.sum() / data.par["Q"])))
    st.dataframe(pd.DataFrame({"Node": range(len(data.q)), "Permintaan (t)": data.q, "e": data.e, "l": data.l,
                               "E": data.E, "L": data.L}), hide_index=True, **W)
    st.info("Pilih skenario dan algoritma di panel kiri, lalu tekan **Jalankan optimasi**.")
    st.stop()

hasil, sk = st.session_state["run"], st.session_state["run_sk"]
riw = {}
for r in hasil:
    riw.setdefault(r["algoritma"], []).append(r.pop("_riwayat", []) or r.get("_rw", []))
    r["_rw"] = riw[r["algoritma"]][-1]
df = pd.DataFrame([{k: v for k, v in r.items() if k != "_rw"} for r in hasil])
df["seed"] = df["seed"].astype(str)
bks = df["Z"].min()
R = ringkas(df, bks)
st.subheader(f"Hasil: {SK_LABEL[sk]} · {nama_data}")
st.caption("Z* pada mode ini = Z terbaik dari run yang baru saja dijalankan (bukan dari eksperimen 30 ulangan).")
terbaik = df.sort_values("Z").iloc[0]
k = st.columns(4)
k[0].metric("Z terbaik", angka(terbaik["Z"]), NAMA.get(terbaik["algoritma"]), delta_color="off")
k[1].metric("Total biaya", f"{angka(terbaik['biaya'])} CNY")
k[2].metric("Kendaraan", int(terbaik["kendaraan"]))
k[3].metric("Kepuasan", f"{angka(terbaik['kepuasan'], 1)}%")

tab = st.tabs(["Perbandingan", "Peta rute", "Konvergensi", "Rute & jadwal", "Kendala", "Unduh"])
with tab[0]:
    tampil_tabel(R)
    a, b = st.columns(2)
    best_per = df.loc[df.groupby("algoritma")["Z"].idxmin()].set_index("algoritma").loc[urut_alg(df.algoritma.unique())]
    fig = go.Figure()
    for nama_k, kol, w in [("C1 biaya tetap", "C1", "#1F4E79"), ("C2 transportasi", "C2", "#4F81BD"), ("C3 denda", "C3", "#C0504D")]:
        fig.add_trace(go.Bar(x=[NAMA.get(x, x) for x in best_per.index], y=best_per[kol], name=nama_k, marker_color=w,
                             marker_line=dict(color="white", width=2), hovertemplate="%{y:.2f} CNY<extra>" + nama_k + "</extra>"))
    fig.update_layout(**TATA, barmode="stack", height=400, title="Komposisi biaya solusi terbaik", yaxis_title="CNY")
    a.plotly_chart(fig, **W)
    if df["algoritma"].nunique() and (df.groupby("algoritma").size() > 1).any():
        b.plotly_chart(plot_sebaran(df[df.algoritma != "G0"], "Sebaran Z per ulangan"), **W)
with tab[1]:
    pilih = st.radio("Algoritma", urut_alg(df.algoritma.unique()), format_func=lambda a: NAMA.get(a, a), horizontal=True)
    baris = df[df.algoritma == pilih].sort_values("Z").iloc[0]
    rute = parse_rute(baris["rute"])
    sol = vc.evaluasi(rute, data)
    peta_rute(rute, data, f"{NAMA.get(pilih, pilih)}: {sol['n']} kendaraan, {angka(sol['jarak'], 1)} km (matriks paper), "
                          f"{angka(sol['biaya'])} CNY", kunci="peta2")
with tab[2]:
    series = {a: [r["_rw"] for r in hasil if r["algoritma"] == a] for a in df.algoritma.unique() if a != "G0"}
    if series:
        st.plotly_chart(plot_konvergensi(series, bks, "Konvergensi rata-rata (gap terhadap Z terbaik run ini)"),
                        **W)
    ul = df[["algoritma", "seed", "Z", "biaya", "kendaraan", "n_evals", "eval_terbaik", "waktu", "rute"]].copy()
    ul["algoritma"] = ul["algoritma"].map(lambda a: NAMA.get(a, a))
    st.dataframe(ul.style.format({"Z": "{:.3f}", "biaya": "{:.2f}", "waktu": "{:.2f}"}), hide_index=True, **W)
with tab[3]:
    pilih2 = st.radio("Algoritma ", urut_alg(df.algoritma.unique()), format_func=lambda a: NAMA.get(a, a), horizontal=True)
    sol2 = vc.evaluasi(parse_rute(df[df.algoritma == pilih2].sort_values("Z").iloc[0]["rute"]), data)
    st.dataframe(vc.tabel_rute(sol2, data), hide_index=True, **W)
    st.dataframe(vc.tabel_jadwal(sol2, data), hide_index=True, **W)
with tab[4]:
    pilih3 = st.radio("Algoritma  ", urut_alg(df.algoritma.unique()), format_func=lambda a: NAMA.get(a, a), horizontal=True)
    sol3 = vc.evaluasi(parse_rute(df[df.algoritma == pilih3].sort_values("Z").iloc[0]["rute"]), data)
    st.dataframe(vc.cek_kendala(sol3, data), hide_index=True, **W)
    st.caption("Pers. 17 (jendela optimal) adalah kendala lunak: kunjungan di luar [e_i, l_i] boleh tetapi didenda. "
               "Pada S3, kunjungan di luar jendela toleransi (E_i, L_i) dikenai penalti 1.000 per kunjungan.")
with tab[5]:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        R.to_excel(w, sheet_name="Ringkasan", index=False)
        df.to_excel(w, sheet_name="Semua_ulangan", index=False)
        for a in urut_alg(df.algoritma.unique()):
            s_ = vc.evaluasi(parse_rute(df[df.algoritma == a].sort_values("Z").iloc[0]["rute"]), data)
            vc.tabel_rute(s_, data).to_excel(w, sheet_name=f"Rute_{a}"[:31], index=False)
            vc.tabel_jadwal(s_, data).to_excel(w, sheet_name=f"Jadwal_{a}"[:31], index=False)
    st.download_button("Unduh hasil (Excel)", buf.getvalue(), file_name=f"Hasil_Dashboard_UAS_{sk}.xlsx", type="primary")
