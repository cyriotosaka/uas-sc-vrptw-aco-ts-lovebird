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
from types import SimpleNamespace

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import dashboard_cvrp as dcvrp
import kasus_tbs as kt
import uas_core as uc
import vrptw_core as vc
from daftar_algoritma import ALGORITMA, BELUM_ADA, NAMA, PARAM_ACO, PJ, UTAMA

DIR = Path(__file__).parent
CONTOH = DIR / "Data_Paper_Sun2022.xlsx"
HASIL = DIR / "hasil"
HASIL_TBS = DIR / "hasil_tbs"
DI_BROWSER = sys.platform == "emscripten"

# Palet antarmuka (colorhunt 131b2b-2f4a63-5b91a3-cfeae0)
NAVY, SLATE, TEAL, MINT = "#131B2B", "#2F4A63", "#5B91A3", "#CFEAE0"
GARIS, LATAR = "#DCE8E3", "#F5FAF8"
# Warna data: turunan palet yang sudah lolos uji beda warna (termasuk buta warna). Warna mengikuti algoritma, bukan peringkat.
WARNA = {"ACO": "#1A8DB3", "TS": "#D9653B", "LB": "#5864B5", "GA0": "#B98A10", "G0": "#7B8794",
         "SM": "#2D7A5E", "ACO-ACS": "#3F9D6A", "ACO-AS": "#A35C9C"}
WARNA_RUTE = ["#5864B5", "#D9653B", "#1A8DB3", "#B98A10", "#3F9D6A", "#A35C9C", "#7A8A2E", "#2F4A63", "#C2414B", "#5B91A3"]
SK_LABEL = {"S1": "S1 · Kasus utama (40.200 evaluasi)", "S2a": "S2a · Anggaran 2.000 evaluasi",
            "S2b": "S2b · Anggaran 5.000 evaluasi", "S3": "S3 · Jendela waktu tegas (penalti 1.000)"}
SK_PENDEK = {"S1": "S1  Kasus utama", "S2a": "S2a  2.000 evaluasi", "S2b": "S2b  5.000 evaluasi", "S3": "S3  Jendela tegas"}
PENDEK = {"ACO": "Ant Colony", "TS": "Tabu Search", "LB": "Lovebird"}
FONT = "Plus Jakarta Sans, Source Sans Pro, sans-serif"
TATA = dict(template="simple_white", font=dict(family=FONT, size=13, color=NAVY),
            title=dict(font=dict(size=15, color=NAVY), x=0, xanchor="left"),
            margin=dict(l=10, r=10, t=56, b=10), hoverlabel=dict(bgcolor="white", bordercolor=GARIS, font=dict(family=FONT)),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            xaxis=dict(linecolor=GARIS, tickcolor=GARIS, gridcolor="#EEF4F1"),
            yaxis=dict(linecolor=GARIS, tickcolor=GARIS, gridcolor="#EEF4F1", showgrid=True))

st.set_page_config(page_title="Dashboard Rute Distribusi · UAS Soft Computing", layout="wide")
_v = tuple(int(x) for x in st.__version__.split(".")[:2])
W = dict(width="stretch") if _v >= (1, 46) else dict(use_container_width=True)   # kompatibel stlite versi lama

st.markdown(f"""<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
html, body, [class*="st-"], .stMarkdown, button, input, textarea {{ font-family: {FONT}; }}
[data-testid="stIconMaterial"], [data-testid="stExpanderIcon"], .material-symbols-rounded, span[class*="material"] {{
  font-family: "Material Symbols Rounded" !important; }}
.stApp {{ background: {LATAR}; }}
header[data-testid="stHeader"] {{ background: transparent; }}
.block-container {{ padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1320px; }}
section[data-testid="stSidebar"] {{ background: {NAVY}; }}
section[data-testid="stSidebar"] * {{ color: #E6F2ED; }}
section[data-testid="stSidebar"] [data-baseweb="select"] *, section[data-testid="stSidebar"] input,
section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] *, section[data-testid="stSidebar"] [data-baseweb="tag"] * {{ color: {NAVY}; }}
section[data-testid="stSidebar"] [data-baseweb="tag"] {{ background: {MINT}; }}
section[data-testid="stSidebar"] .stButton button[kind="primary"] {{ background: {TEAL}; border: 0; }}
section[data-testid="stSidebar"] .stButton button[kind="primary"] * {{ color: white; }}
section[data-testid="stSidebar"] .stDownloadButton button {{ background: transparent; border: 1px solid {SLATE}; }}
section[data-testid="stSidebar"] hr {{ border-color: {SLATE}; }}
.sb-judul {{ font-size: .72rem; letter-spacing: .12em; text-transform: uppercase; color: {TEAL} !important; font-weight: 700; margin: 1.1rem 0 .4rem; }}
.sb-alg {{ display: flex; align-items: center; gap: .55rem; padding: .42rem 0; border-bottom: 1px solid {SLATE}; font-size: .9rem; }}
.sb-alg .dot {{ width: .7rem; height: .7rem; border-radius: 50%; flex: none; }}
.sb-alg .ket {{ margin-left: auto; font-size: .74rem; color: #9FB8C4 !important; }}
.hero {{ background: {NAVY}; border-radius: 14px; padding: 1.6rem 1.9rem 1.4rem; color: #E6F2ED; margin-bottom: 1.3rem;
         display: flex; justify-content: space-between; gap: 2rem; flex-wrap: wrap; align-items: flex-end; }}
.hero .eyebrow {{ font-size: .72rem; letter-spacing: .14em; text-transform: uppercase; color: {TEAL}; font-weight: 700; }}
.hero h1 {{ font-size: 1.85rem; line-height: 1.2; margin: .35rem 0 .45rem; color: white; font-weight: 800; padding: 0; }}
.hero p {{ margin: 0; color: #B7CBD3; font-size: .95rem; max-width: 640px; }}
.hero .tim {{ display: flex; gap: .5rem; flex-wrap: wrap; }}
.chip {{ background: {SLATE}; border-radius: 999px; padding: .32rem .8rem; font-size: .8rem; color: #E6F2ED;
         display: inline-flex; align-items: center; gap: .45rem; white-space: nowrap; }}
.chip .dot {{ width: .6rem; height: .6rem; border-radius: 50%; }}
.kartu-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: .9rem; margin: .4rem 0 1.2rem; }}
.kartu {{ background: white; border: 1px solid {GARIS}; border-radius: 12px; padding: .95rem 1.1rem; border-top: 4px solid {TEAL}; }}
.kartu .lbl {{ font-size: .76rem; color: {SLATE}; font-weight: 600; text-transform: uppercase; letter-spacing: .06em; }}
.kartu .val {{ font-size: 1.65rem; font-weight: 800; color: {NAVY}; margin: .2rem 0 .1rem; }}
.kartu .ket {{ font-size: .82rem; color: #5D7180; }}
.bagian {{ margin: .6rem 0 .5rem; }}
.bagian h3 {{ font-size: 1.15rem; margin: 0; color: {NAVY}; font-weight: 700; padding: 0; }}
.bagian p {{ margin: .15rem 0 0; color: #5D7180; font-size: .88rem; }}
.catatan {{ background: #E7F4EE; border-left: 4px solid {TEAL}; border-radius: 8px; padding: .7rem 1rem; color: {SLATE};
            font-size: .88rem; margin: .4rem 0 1rem; }}
div[data-baseweb="tab-list"] {{ gap: .3rem; border-bottom: 1px solid {GARIS}; }}
button[data-baseweb="tab"] {{ padding: .5rem .95rem; border-radius: 8px 8px 0 0; }}
button[data-baseweb="tab"] p {{ font-weight: 600; color: {SLATE}; }}
button[data-baseweb="tab"][aria-selected="true"] {{ background: white; }}
button[data-baseweb="tab"][aria-selected="true"] p {{ color: {NAVY}; }}
div[data-baseweb="tab-highlight"] {{ background: {TEAL}; }}
[data-testid="stPlotlyChart"], [data-testid="stDataFrame"] {{ background: white; border: 1px solid {GARIS}; border-radius: 12px; padding: .4rem; }}
</style>""", unsafe_allow_html=True)


def gaya(fig, **kw):
    """Tema grafik bersama, lalu pengaturan khusus grafik digabung di atasnya (bukan menimpa)."""
    fig.update_layout(**TATA)
    fig.update_layout(**kw)
    return fig


def html(teks):
    st.markdown(teks, unsafe_allow_html=True)


def kartu(isi):
    """isi: list of (label, nilai, keterangan, warna aksen)."""
    html('<div class="kartu-grid">' + "".join(
        f'<div class="kartu" style="border-top-color:{w or TEAL}"><div class="lbl">{l}</div><div class="val">{v}</div>'
        f'<div class="ket">{k}</div></div>' for l, v, k, w in isi) + "</div>")


def bagian(judul, sub=""):
    html(f'<div class="bagian"><h3>{judul}</h3>' + (f"<p>{sub}</p>" if sub else "") + "</div>")


def catatan(teks):
    html(f'<div class="catatan">{teks}</div>')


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


GAYA_PETA = {"Terang": "carto-positron", "Jalan (OSM)": "open-street-map", "Gelap": "carto-darkmatter"}


def buat_peta(rute, data, pakai_jalan, style, judul, tinggi=620, legenda=True, kecil=False):
    """Gambar rute di atas peta. Mengembalikan (figure, total km lewat jalan)."""
    jalan = muat_jalan()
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
                           line=dict(width=3 if kecil else 4, color=WARNA_RUTE[i % len(WARNA_RUTE)]), hoverinfo="name"))
    n = data.n_pel
    uk = 11 if kecil else 14
    fig.add_trace(Peta(lon=list(data.lon[1:]), lat=list(data.lat[1:]), mode="markers+text", showlegend=False,
                       text=[str(i) for i in range(1, n + 1)], textposition="top right",
                       textfont=dict(size=uk, color=NAVY), name="Pelanggan",
                       marker=dict(size=9 if kecil else 13, color=NAVY),
                       customdata=np.stack([data.q[1:], data.e[1:], data.l[1:]], axis=1),
                       hovertemplate="Pelanggan %{text}<br>Permintaan %{customdata[0]:.2f} t"
                                     "<br>Jendela %{customdata[1]:.1f}–%{customdata[2]:.1f} jam<extra></extra>"))
    fig.add_trace(Peta(lon=[data.lon[0]], lat=[data.lat[0]], mode="markers" + ("" if kecil else "+text"), text=["Depot"],
                       showlegend=False, textposition="bottom right", textfont=dict(size=uk, color="#C2414B"), name="Depot",
                       marker=dict(size=14 if kecil else 20, color="#C2414B"),
                       hovertemplate="Depot (perkiraan dari Gambar 11 paper)<extra></extra>"))
    pusat = dict(lat=float(np.mean(data.lat)), lon=float(np.mean(data.lon)))
    rentang = max(np.ptp(data.lat), np.ptp(data.lon) * np.cos(np.radians(pusat["lat"])))
    zoom = float(np.clip(np.log2(360 / max(rentang, 1e-3)) - (2.25 if kecil else 1.3), 3, 16))
    peta_cfg = dict(style=style, center=pusat, zoom=zoom)
    gaya(fig, height=tinggi, title=judul, showlegend=legenda,
         legend=dict(title="Kendaraan dan urutan kunjungan", bgcolor="rgba(255,255,255,0.9)",
                     x=0.01, y=0.99, xanchor="left", yanchor="top"))
    if kecil:
        fig.update_layout(margin=dict(l=4, r=4, t=44, b=4), title=dict(font=dict(size=13)))
    if baru:
        fig.update_layout(map=peta_cfg)
    else:
        fig.update_layout(mapbox=peta_cfg)
    return fig, km_jalan


def pilih_tampilan_peta(data, kunci):
    """Radio tampilan rute + pilihan peta dasar. Mengembalikan (pakai_jalan, style)."""
    pilihan = ["Jalan asli (OpenStreetMap)", "Garis lurus"] if _jalan_cocok(muat_jalan(), data) else ["Garis lurus"]
    c1, c2 = st.columns([2, 1])
    tampilan = c1.radio("Tampilan rute", pilihan, horizontal=True, key=f"{kunci}_gaya")
    latar = c2.selectbox("Peta dasar", list(GAYA_PETA), key=f"{kunci}_latar")
    return tampilan.startswith("Jalan"), GAYA_PETA[latar]


def peta_rute(rute, data, judul, kunci="peta"):
    pakai_jalan, style = pilih_tampilan_peta(data, kunci)
    fig, km_jalan = buat_peta(rute, data, pakai_jalan, style, judul)
    st.plotly_chart(fig, key=f"{kunci}_fig", **W)
    if pakai_jalan:
        catatan(f"Rute mengikuti jalan OpenStreetMap, total ±{angka(km_jalan, 1)} km lewat jalan. Ini hanya gambaran: biaya dan Z "
                "tetap dihitung dari matriks jarak Tabel 5 paper. Posisi depot diperkirakan dari Gambar 11 paper, jadi ruas "
                "dari dan ke depot bisa terlihat memutar.")
    else:
        st.caption("Garis lurus antartitik, bukan jalur jalan sebenarnya.")


def rute_baku(teks):
    """Urutan kendaraan disamakan (diurutkan), supaya solusi yang sama tertulis dan berwarna sama."""
    return sorted(parse_rute(teks))


def peringkat_skenario(d, bks):
    """Peringkat algoritma pada satu skenario: Z rata-rata, lalu % capai Z*, lalu evaluasi ke solusi terbaik."""
    t = d.groupby("algoritma").agg(Z=("Z", "mean"), capai=("Z", lambda z: 100 * (z < bks + 1e-6).mean()),
                                   ev=("eval_terbaik", "mean"), waktu=("waktu", "mean"))
    t = t.sort_values(["Z", "capai", "ev"], ascending=[True, False, True])
    t["peringkat"] = range(1, len(t) + 1)
    return t


def kesimpulan_algoritma(d_all, bks_all):
    algs = [a for a in urut_alg(d_all.algoritma.unique()) if a != "G0" and not a.startswith("ACO-")]
    d = d_all[d_all.algoritma.isin(algs)]
    sks = [k for k in uc.SKENARIO if k in set(d.skenario)]
    per = {k: peringkat_skenario(d[d.skenario == k], bks_all[k]) for k in sks}
    rank = pd.DataFrame({k: per[k]["peringkat"] for k in sks}).loc[algs]
    menang = {a: sum(per[k].index[0] == a for k in sks) for a in algs}
    gap = {a: np.mean([100 * (per[k].loc[a, "Z"] - bks_all[k]) / bks_all[k] for k in sks]) for a in algs}
    urut = sorted(algs, key=lambda a: (rank.loc[a].mean(), -menang[a], gap[a]))
    juara = urut[0]
    seri = [a for a in urut[1:] if np.isclose(rank.loc[a].mean(), rank.loc[juara].mean())]

    bagian("Kesimpulan: algoritma terbaik",
           "Peringkat tiap skenario disusun dari Z rata-rata 30 ulangan, lalu persentase ulangan yang mencapai Z*, lalu "
           "jumlah evaluasi sampai solusi terbaik. Greedy dan varian ACO tidak ikut diperingkat.")
    s1 = per.get("S1")
    tercepat = s1["ev"].idxmin() if s1 is not None else juara
    stabil = max(algs, key=lambda a: (np.mean([per[k].loc[a, "capai"] for k in sks]), -rank.loc[a].mean()))
    pendek = {"ACO": "ACO", "TS": "Tabu Search", "LB": "Lovebird", "GA0": "GA (UTS)"}
    kartu([("Terbaik keseluruhan", pendek.get(juara, juara),
            f"peringkat rata-rata {angka(rank.loc[juara].mean())}, juara di {menang[juara]} dari {len(sks)} skenario",
            WARNA.get(juara)),
           ("Paling cepat (S1)", pendek.get(tercepat, tercepat),
            f"rata-rata {angka(s1.loc[tercepat, 'ev'], 0)} evaluasi sampai solusi terbaik" if s1 is not None else "",
            WARNA.get(tercepat)),
           ("Paling andal", pendek.get(stabil, stabil),
            f"rata-rata {angka(np.mean([per[k].loc[stabil, 'capai'] for k in sks]), 1)}% ulangan capai Z* di semua skenario",
            WARNA.get(stabil))])

    # heatmap peringkat: baris algoritma (urut terbaik), kolom skenario
    z = rank.loc[urut, sks].values
    teks = [[f"#{int(rank.loc[a, k])}<br>Z = {angka(per[k].loc[a, 'Z'])}<br>capai Z* {angka(per[k].loc[a, 'capai'], 0)}%"
             for k in sks] for a in urut]
    fig = go.Figure(go.Heatmap(
        z=z, x=[SK_PENDEK[k] for k in sks], y=[f"{NAMA.get(a, a)}  (rata-rata #{angka(rank.loc[a].mean())})" for a in urut],
        text=teks, texttemplate="%{text}", textfont=dict(size=13), xgap=3, ygap=3,
        colorscale=[[0, SLATE], [0.5, TEAL], [1, MINT]], zmin=1, zmax=len(algs), showscale=False,
        hovertemplate="%{y}<br>%{x}<br>%{text}<extra></extra>"))
    gaya(fig, height=110 + 70 * len(urut), title="Peringkat per skenario (1 = terbaik, makin gelap makin baik)")
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_xaxes(side="top", showgrid=False)
    fig.update_layout(margin=dict(l=10, r=10, t=90, b=10))
    st.plotly_chart(fig, key="kesimpulan_heatmap", **W)

    juara_sk = "; ".join(f"{k}: <b>{NAMA.get(per[k].index[0], per[k].index[0])}</b>" for k in sks)
    kalimat = (f"<b>{NAMA.get(juara, juara)}</b> adalah algoritma terbaik secara keseluruhan dengan peringkat rata-rata "
               f"{angka(rank.loc[juara].mean())} dan juara di {menang[juara]} dari {len(sks)} skenario.")
    if seri:
        kalimat += (" Peringkat rata-ratanya sama dengan " + ", ".join(f"<b>{NAMA.get(a, a)}</b> (juara di {menang[a]} skenario)"
                    for a in seri) + ", jadi penentunya adalah jumlah skenario yang dimenangkan.")
    kalimat += f"<br>Juara tiap skenario: {juara_sk}."
    if "S1" in sks:
        ok = [a for a in algs if per["S1"].loc[a, "capai"] > 0]
        kalimat += (f"<br>Pada S1, {', '.join(NAMA.get(a, a) for a in ok)} sama-sama menemukan rute optimal yang sama "
                    f"(Z {angka(bks_all['S1'])}); bedanya ada di kecepatan dan seberapa sering rute itu ditemukan, "
                    "bukan di bentuk rutenya.")
    catatan(kalimat)


def perbandingan_rute(d_sk, bks, data, sk):
    algs = urut_alg(d_sk.algoritma.unique())
    # ---- 1. solusi terbaik tiap algoritma
    terbaik = {a: d_sk[d_sk.algoritma == a].sort_values("Z").iloc[0] for a in algs}
    kode_solusi, baris = {}, []
    for a in algs:
        r = terbaik[a]
        kunci = " | ".join("0-" + "-".join(map(str, x)) + "-0" for x in rute_baku(r["rute"]))
        kode_solusi.setdefault(kunci, chr(ord("A") + len(kode_solusi)))
        baris.append({"Algoritma": NAMA.get(a, a), "Solusi": kode_solusi[kunci], "Z": r["Z"],
                      "Kendaraan": int(r["kendaraan"]), "Jarak (km)": r["jarak"], "Biaya (CNY)": r["biaya"],
                      "C1 tetap": r["C1"], "C2 transportasi": r["C2"], "C3 denda": r["C3"],
                      "Kepuasan (%)": r["kepuasan"], "Di luar jendela optimal": int(r["luar_jendela_optimal"]),
                      "Rute (urutan kendaraan disamakan)": kunci})
    tb = pd.DataFrame(baris)
    grup = tb.groupby("Solusi")["Algoritma"].apply(list)
    ringkas_grup = "; ".join(f"<b>Solusi {k}</b>: {', '.join(v)}" for k, v in grup.items())
    bagian("Solusi terbaik tiap algoritma", "Satu baris per algoritma: ulangan dengan Z terkecil pada skenario ini. "
           "Huruf yang sama berarti rutenya identik.")
    catatan(f"Ditemukan {len(grup)} solusi berbeda. {ringkas_grup}.<br>Tabel ini hanya memuat <b>ulangan terbaik</b> tiap "
            "algoritma, jadi algoritma yang pernah sekali saja menemukan rute optimal akan terlihat sama. Untuk melihat "
            "<b>keandalan</b> (seberapa sering rute optimal ditemukan), lihat tabel <b>Rata-rata semua ulangan</b> di bawah.")
    fmt = {"Z": "{:.2f}", "Jarak (km)": "{:.1f}", "Biaya (CNY)": "{:.2f}", "C1 tetap": "{:.0f}", "C2 transportasi": "{:.2f}",
           "C3 denda": "{:.2f}", "Kepuasan (%)": "{:.1f}"}
    st.dataframe(tb.style.format(fmt), hide_index=True, **W)

    # ---- 2. peta berjajar
    bagian("Bentuk rute berdampingan", "Urutan kendaraan disamakan, jadi rute yang identik tampil dengan warna yang sama.")
    pakai_jalan, style = pilih_tampilan_peta(data, f"banding_{sk}")
    kolom = st.columns(3)
    for i, a in enumerate(algs):
        r = terbaik[a]
        fig, _ = buat_peta(rute_baku(r["rute"]), data, pakai_jalan, style, tinggi=360, legenda=False, kecil=True,
                           judul=f"{NAMA.get(a, a)} · Solusi {tb.loc[i, 'Solusi']}<br><sup>{angka(r['jarak'], 1)} km · "
                                 f"{angka(r['biaya'])} CNY · kepuasan {angka(r['kepuasan'], 1)}%</sup>")
        with kolom[i % 3]:
            st.plotly_chart(fig, key=f"banding_{sk}_{a}", **W)

    # ---- 3. rata-rata 30 ulangan
    bagian("Rata-rata semua ulangan", "Menunjukkan seberapa sering tiap algoritma berakhir di rute yang lebih buruk.")
    d2 = d_sk.assign(_solusi=d_sk["rute"].map(lambda t: str(rute_baku(t))))
    rata = []
    for a in algs:
        g = d2[d2.algoritma == a]
        rata.append({"Algoritma": NAMA.get(a, a), "Ulangan": len(g), "Solusi berbeda": g["_solusi"].nunique(),
                     "Capai Z* (%)": 100 * (g["Z"] < bks + 1e-6).mean(), "Jarak (km)": g["jarak"].mean(),
                     "Biaya (CNY)": g["biaya"].mean(), "C3 denda": g["C3"].mean(), "Kepuasan (%)": g["kepuasan"].mean(),
                     "Di luar jendela optimal": g["luar_jendela_optimal"].mean(),
                     "Pelanggaran jendela toleransi": g["pelanggaran_toleransi"].mean()})
    st.dataframe(pd.DataFrame(rata).style.format({"Capai Z* (%)": "{:.1f}", "Jarak (km)": "{:.2f}", "Biaya (CNY)": "{:.2f}",
                                                  "C3 denda": "{:.2f}", "Kepuasan (%)": "{:.2f}",
                                                  "Di luar jendela optimal": "{:.2f}", "Pelanggaran jendela toleransi": "{:.2f}"}),
                 hide_index=True, **W)
    st.caption("Jarak dan biaya dihitung dari matriks jarak Tabel 5 paper. Solusi berbeda dihitung setelah urutan kendaraan "
               "disamakan.")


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
    t = df.copy()
    for kol, f in FMT.items():
        if kol in t:
            t[kol] = t[kol].map(lambda v: "–" if pd.isna(v) else f.format(v).replace(".", ","))
    t["Ulangan"] = t["Ulangan"].astype(str)
    st.dataframe(t.style.set_properties(subset=[c for c in t.columns if c not in ("Kode", "Algoritma")],
                                        **{"text-align": "right"}), hide_index=True, **W)


def plot_sebaran(df, judul):
    fig = go.Figure()
    for a in urut_alg(df["algoritma"].unique()):
        z = df[df.algoritma == a]["Z"]
        fig.add_trace(go.Box(y=z, name=NAMA.get(a, a), marker_color=WARNA.get(a, "#7B8794"), boxpoints="all", marker=dict(size=7, opacity=.75),
                             jitter=0.45, pointpos=0, line=dict(width=1.6), fillcolor="rgba(0,0,0,0)",
                             hovertemplate="%{y:.2f}<extra>" + NAMA.get(a, a) + "</extra>"))
    gaya(fig, height=430, title=judul, yaxis_title="Nilai Z tiap ulangan", showlegend=False)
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
    gaya(fig, height=440, title=judul, xaxis=dict(type="log", title=sumbu),
                      yaxis_title="Gap rata-rata terhadap Z* (%)", hovermode="x unified",
                      legend=dict(orientation="h", y=-0.22, x=0))
    return fig


# =============================================================================
with st.sidebar:
    html('<div class="sb-judul">Studi kasus</div>')
    kasus = st.radio(
        "Studi kasus",
        ["Kasus 1 · VRPTW (R-FAPDC)", "Kasus 2 · CVRP Umum (TBS)"],
        label_visibility="collapsed",
        captions=["Sun dkk. (2022) · 13 pelanggan", "CVRP kapasitas · data TBS & unggah Excel"],
        key="pilihan_kasus",
    )
    html('<div class="sb-judul">Tampilan</div>')
    mode = st.radio(
        "Tampilan",
        ["Hasil eksperimen", "Simulasi langsung"],
        label_visibility="collapsed",
        captions=["30 ulangan, angka sama dengan laporan", "Jalankan algoritma sekarang"],
        key="pilihan_mode",
    )
    html('<div class="sb-judul">Status algoritma</div>')
    baris = []
    cek_folder = HASIL if kasus.startswith("Kasus 1") else HASIL_TBS
    for a in ["ACO", "TS", "LB"]:
        if a in ALGORITMA:
            ada_hasil = (cek_folder / f"hasil_{a}.xlsx").exists()
            if kasus.startswith("Kasus 2") and ada_hasil:
                ket = "siap · tuning TBS" if a in kt.PARAM_TBS else "siap · param K1"
            else:
                ket = "siap" if ada_hasil else "belum diuji"
        else:
            ket = "belum dibuat"
        baris.append(f'<div class="sb-alg"><span class="dot" style="background:{WARNA[a]}"></span>'
                     f'{PENDEK[a]} <span style="opacity:.6">· {PJ[a]}</span><span class="ket">{ket}</span></div>')
    html("".join(baris))

chips = "".join(f'<span class="chip"><span class="dot" style="background:{WARNA[k]}"></span>{NAMA[k].split(" (")[0]} · {PJ[k]}</span>'
                for k in ["ACO", "TS", "LB"])
if kasus.startswith("Kasus 1"):
    html(f"""<div class="hero"><div>
      <div class="eyebrow">UAS Soft Computing · Studi Kasus 1 · VRPTW</div>
      <h1>Rute Distribusi Produk Pertanian Segar</h1>
      <p>Perbandingan Ant Colony Optimization, Tabu Search, dan Lovebird untuk kasus R-FAPDC di Jinzhou, Dalian
         (Sun dkk., 2022): 1 depot dan 13 titik distribusi, dengan Greedy dan GA dari UTS sebagai pembanding.</p>
      </div><div class="tim">{chips}</div></div>""")
else:
    html(f"""<div class="hero"><div>
      <div class="eyebrow">UAS Soft Computing · Studi Kasus 2 · CVRP Umum</div>
      <h1>Optimasi Rute Kendaraan Berkapasitas (CVRP)</h1>
      <p>Perbandingan Ant Colony Optimization, Tabu Search, dan Lovebird untuk CVRP (kendala kapasitas, minimasi total jarak).
         Benchmark bawaan: 12 instance TBS Yuliza dkk. (2025), serta mendukung unggah Excel CVRP kustom di mode Simulasi langsung.</p>
      </div><div class="tim">{chips}</div></div>""")
    ui = SimpleNamespace(
        gaya=gaya, html=html, kartu=kartu, bagian=bagian, catatan=catatan, angka=angka,
        W=W, NAVY=NAVY, SLATE=SLATE, TEAL=TEAL, MINT=MINT, GARIS=GARIS,
        WARNA=WARNA, WARNA_RUTE=WARNA_RUTE, DIR=DIR, DI_BROWSER=DI_BROWSER,
    )
    dcvrp.tampil_cvrp(mode, ui)
    st.stop()

# =============================================================================
# MODE 1: hasil eksperimen
# =============================================================================
if mode == "Hasil eksperimen":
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
        html('<div class="sb-judul">Opsi</div>')
        varian = st.toggle("Tampilkan varian ACO (AS, ACS tanpa 2-opt)", value=False)
    sk = st.radio("Skenario", list(uc.SKENARIO), format_func=lambda k: SK_PENDEK[k], horizontal=True,
                  label_visibility="collapsed")
    alg_tampil = [a for a in df["algoritma"].unique() if varian or not a.startswith("ACO-")]
    d_all = df[df.algoritma.isin(alg_tampil)]
    bks_all = df.groupby("skenario")["Z"].min()          # Z* dihitung dari SEMUA algoritma
    d_sk = d_all[d_all.skenario == sk]
    bks = bks_all[sk]
    R = ringkas(d_sk, bks)

    utama = R[R.Kode != "G0"]
    terbaik = utama.sort_values(["Z rata-rata", "Capai Z* (%)", "Evaluasi ke solusi terbaik"],
                                ascending=[True, False, True]).iloc[0]
    g0 = R[R.Kode == "G0"]
    isi = [("Z terbaik diketahui", angka(bks), f"skenario {sk}, dari semua algoritma", SLATE),
           ("Rata-rata terbaik", angka(terbaik["Z rata-rata"]), terbaik["Algoritma"], WARNA.get(terbaik["Kode"])),
           ("Ulangan capai Z*", f"{angka(terbaik['Capai Z* (%)'], 0)}%", f"{terbaik['Algoritma']}, {int(terbaik['Ulangan'])} ulangan",
            WARNA.get(terbaik["Kode"]))]
    if len(g0):
        isi.append(("Lebih hemat dari Greedy", angka(g0["Z rata-rata"].iloc[0] - terbaik["Z rata-rata"]),
                    f"poin Z (Greedy: {angka(g0['Z rata-rata'].iloc[0])})", WARNA["G0"]))
    kartu(isi)

    belum = [a for a in ["TS", "LB"] if a not in df["algoritma"].unique()]
    if belum:
        catatan("Hasil " + " dan ".join(NAMA[a] for a in belum) + " belum masuk. Begitu <code>hasil_TS.xlsx</code> atau "
                "<code>hasil_LB.xlsx</code> ada di folder <code>kode/hasil/</code>, algoritmanya tampil di semua tab.")

    tab = st.tabs(["Ringkasan", "Sebaran hasil", "Konvergensi", "Antar-skenario", "Peta rute", "Perbandingan rute",
                   "Unduh data"])
    with tab[0]:
        bagian(SK_LABEL[sk], "Capai Z* = persentase ulangan yang mencapai Z terbaik yang diketahui. Evaluasi ke solusi terbaik = "
                             "rata-rata evaluasi saat solusi terbaik pertama kali ditemukan.")
        tampil_tabel(R)
        st.caption("Waktu diukur dengan 15 proses paralel di satu laptop, jadi hanya untuk perbandingan relatif.")
    with tab[1]:
        bagian("Seberapa konsisten tiap algoritma?", "Setiap titik adalah satu ulangan (seed berbeda). Kotak yang pipih berarti hasilnya stabil.")
        st.plotly_chart(plot_sebaran(d_sk[d_sk.algoritma != "G0"], f"Nilai Z per ulangan, {sk}"), key="sebaran1", **W)
        if len(g0):
            st.caption(f"Greedy (G0) deterministik, jadi tidak digambar: Z = {angka(g0['Z rata-rata'].iloc[0])} pada skenario ini.")
    with tab[2]:
        bagian("Seberapa cepat mendekati solusi terbaik?", "Rata-rata jarak (gap) ke Z* terhadap jumlah evaluasi. Makin cepat turun ke 0, makin hemat.")
        series = {a: [h for (s_, _), h in riw[a].items() if s_ == sk] for a in alg_tampil if a in riw and a != "G0"}
        st.plotly_chart(plot_konvergensi(series, bks, f"Konvergensi rata-rata, {sk}"), key="konv1", **W)
    with tab[3]:
        bagian("Perbandingan di semua skenario", "Kiri: Z rata-rata (makin kecil makin baik). Kanan: persentase ulangan yang mencapai Z*.")
        m = d_all.groupby(["algoritma", "skenario"])["Z"].agg(["mean"]).reset_index()
        m["capai"] = d_all.groupby(["algoritma", "skenario"]).apply(
            lambda g: 100 * (g["Z"] < bks_all[g.name[1]] + 1e-6).mean(), include_groups=False).values
        a1, a2 = st.columns(2)
        with a1:
            t = m.pivot(index="algoritma", columns="skenario", values="mean").loc[urut_alg(m.algoritma.unique())]
            st.dataframe(t.rename(index=NAMA).style.format("{:.2f}"), **W)
        with a2:
            t = m.pivot(index="algoritma", columns="skenario", values="capai").loc[urut_alg(m.algoritma.unique())]
            st.dataframe(t.rename(index=NAMA).style.format("{:.1f}"), **W)
    with tab[4]:
        bagian("Rute solusi terbaik", "Pilih algoritma untuk melihat rute terbaiknya pada skenario ini.")
        pilih = st.radio("Algoritma", urut_alg(d_sk.algoritma.unique()), format_func=lambda a: NAMA.get(a, a), horizontal=True,
                         label_visibility="collapsed")
        baris = d_sk[d_sk.algoritma == pilih].sort_values("Z").iloc[0]
        rute = parse_rute(baris["rute"])
        sol = vc.evaluasi(rute, data)
        kartu([("Kendaraan", f"{sol['n']}", "unit dipakai", WARNA.get(pilih)),
               ("Jarak", f"{angka(sol['jarak'], 1)} km", "menurut matriks paper", WARNA.get(pilih)),
               ("Total biaya", f"{angka(sol['biaya'])}", "CNY", WARNA.get(pilih)),
               ("Kepuasan pelanggan", f"{angka(100 * sol['F'], 1)}%", "rata-rata F(A)", WARNA.get(pilih))])
        peta_rute(rute, data, f"{NAMA.get(pilih, pilih)}, {sk}: Z = {angka(baris['Z'])}", kunci="peta1")
        c1, c2 = st.columns(2)
        with c1:
            bagian("Rincian rute")
            st.dataframe(vc.tabel_rute(sol, data), hide_index=True, **W)
        with c2:
            bagian("Pemeriksaan kendala")
            st.dataframe(vc.cek_kendala(sol, data), hide_index=True, **W)
    with tab[5]:
        kesimpulan_algoritma(d_all, bks_all)
        perbandingan_rute(d_sk, bks, data, sk)
    with tab[6]:
        bagian("Unduh data", "Ringkasan keempat skenario dan semua ulangan dalam satu file Excel.")
        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine="openpyxl") as w:
            for s_ in uc.SKENARIO:
                ringkas(d_all[d_all.skenario == s_], bks_all[s_]).to_excel(w, sheet_name=f"Ringkasan_{s_}", index=False)
            d_all.to_excel(w, sheet_name="Semua_ulangan", index=False)
        st.download_button("Unduh ringkasan (Excel)", buf.getvalue(), file_name="Ringkasan_UAS_VRPTW.xlsx", type="primary")
    st.stop()

# =============================================================================
# MODE 2: jalankan optimasi
# =============================================================================
with st.sidebar:
    html('<div class="sb-judul">Data</div>')
    berkas = st.file_uploader("Unggah Excel (format Data_Paper_Sun2022.xlsx)", type=["xlsx"])
    st.download_button("Unduh template Excel", CONTOH.read_bytes(), file_name=CONTOH.name)
    html('<div class="sb-judul">Pengaturan</div>')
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
    p_ts = None
    if "TS" in ALGORITMA:
        p_ts_def = dict(ALGORITMA["TS"][1] or {"tenure": 10, "variasi": 2})
        with st.expander("Parameter Tabu Search (Alfan)"):
            p_ts = dict(
                tenure=int(st.slider("Tabu tenure", 3, 25, int(p_ts_def.get("tenure", 10)), 1)),
                variasi=int(st.slider("Variasi tenure (±)", 0, 5, int(p_ts_def.get("variasi", 2)), 1)),
            )
    p_lb = None
    if "LB" in ALGORITMA:
        p_lb_def = dict(ALGORITMA["LB"][1] or {})
        with st.expander("Parameter Lovebird (Hafidz)"):
            p_lb = dict(p_lb_def)
            p_lb["population"] = int(st.slider("Ukuran populasi", 10, 80, int(p_lb_def.get("population", 50)), 5))
            p_lb["max_loop"] = int(st.slider("Max loop lokal", 0, 40, int(p_lb_def.get("max_loop", 10)), 2))
            p_lb["elite"] = int(st.slider("Jumlah elit", 1, 5, int(p_lb_def.get("elite", 2)), 1))
    if DI_BROWSER:
        st.caption("Versi web menjalankan Python di browser, jadi lebih lambat. Mulai dari 1–2 ulangan atau skenario S2.")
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
        bar.progress(i / len(tugas), text=f"{NAMA[a]}, seed {s if s is not None else '-'} ({i + 1}/{len(tugas)})")
        fungsi, params, _ = ALGORITMA[a]
        par_pakai = {"ACO": p_aco, "TS": p_ts, "LB": p_lb}.get(a) or params
        r = fungsi(data, skn, s, par_pakai)
        r["algoritma"] = a
        hasil.append(r)
    bar.empty()
    st.session_state.update(run=hasil, run_sk=sk, run_nama=nama_data)

if "run" not in st.session_state or st.session_state.get("run_nama") != nama_data:
    bagian(f"Data: {nama_data}", "Atur skenario dan algoritma di panel kiri, lalu tekan Jalankan optimasi.")
    kartu([("Titik distribusi", f"{data.n_pel}", "pelanggan", TEAL),
           ("Total permintaan", f"{angka(data.q.sum(), 2)} t", "seluruh pelanggan", TEAL),
           ("Kapasitas kendaraan", f"{angka(data.par['Q'], 1)} t", "per unit", TEAL),
           ("Kendaraan minimum", f"{int(np.ceil(data.q.sum() / data.par['Q']))}", "batas bawah dari kapasitas", TEAL)])
    st.dataframe(pd.DataFrame({"Node": range(len(data.q)), "Permintaan (t)": data.q, "e": data.e, "l": data.l,
                               "E": data.E, "L": data.L}), hide_index=True, **W)
    st.caption("e–l = jendela waktu optimal (di luar ini kena denda), E–L = jendela toleransi. Waktu dalam jam desimal, 5,5 = 05:30.")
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
urut = {a: i for i, a in enumerate(urut_alg(df.algoritma.unique()))}
terbaik = df.assign(_u=df.algoritma.map(urut)).sort_values(["Z", "_u"]).iloc[0]
wt = WARNA.get(terbaik["algoritma"])
bagian(f"Hasil simulasi: {SK_LABEL[sk]}", f"Data {nama_data}. Z* di sini adalah Z terbaik dari simulasi ini, bukan dari eksperimen 30 ulangan.")
kartu([("Z terbaik", angka(terbaik["Z"]), NAMA.get(terbaik["algoritma"]), wt),
       ("Total biaya", angka(terbaik["biaya"]), "CNY", wt),
       ("Kendaraan", f"{int(terbaik['kendaraan'])}", "unit dipakai", wt),
       ("Kepuasan pelanggan", f"{angka(terbaik['kepuasan'], 1)}%", "rata-rata F(A)", wt)])

tab = st.tabs(["Peta rute", "Perbandingan", "Konvergensi", "Rute dan jadwal", "Kendala", "Unduh data"])
with tab[0]:
    pilih = st.radio("Algoritma", urut_alg(df.algoritma.unique()), format_func=lambda a: NAMA.get(a, a), horizontal=True,
                     label_visibility="collapsed")
    baris = df[df.algoritma == pilih].sort_values("Z").iloc[0]
    rute = parse_rute(baris["rute"])
    sol = vc.evaluasi(rute, data)
    peta_rute(rute, data, f"{NAMA.get(pilih, pilih)}: {sol['n']} kendaraan, {angka(sol['jarak'], 1)} km (matriks paper), "
                          f"{angka(sol['biaya'])} CNY", kunci="peta2")
with tab[1]:
    tampil_tabel(R)
    a, b = st.columns(2)
    best_per = df.loc[df.groupby("algoritma")["Z"].idxmin()].set_index("algoritma").loc[urut_alg(df.algoritma.unique())]
    fig = go.Figure()
    for nama_k, kol, w in [("C1 biaya tetap", "C1", SLATE), ("C2 transportasi", "C2", TEAL), ("C3 denda waktu", "C3", "#D9653B")]:
        fig.add_trace(go.Bar(x=[NAMA.get(x, x) for x in best_per.index], y=best_per[kol], name=nama_k, marker_color=w,
                             marker_line=dict(color="white", width=2), hovertemplate="%{y:.2f} CNY<extra>" + nama_k + "</extra>"))
    gaya(fig, barmode="stack", height=420, title="Komposisi biaya solusi terbaik", yaxis_title="CNY",
                      legend=dict(orientation="h", y=-0.18, x=0))
    with a:
        st.plotly_chart(fig, key="biaya2", **W)
    if (df.groupby("algoritma").size() > 1).any():
        with b:
            st.plotly_chart(plot_sebaran(df[df.algoritma != "G0"], "Nilai Z per ulangan"), key="sebaran2", **W)
with tab[2]:
    series = {a: [r["_rw"] for r in hasil if r["algoritma"] == a] for a in df.algoritma.unique() if a != "G0"}
    if series:
        st.plotly_chart(plot_konvergensi(series, bks, "Konvergensi rata-rata (gap terhadap Z terbaik simulasi ini)"),
                        key="konv2", **W)
    bagian("Semua ulangan")
    ul = df[["algoritma", "seed", "Z", "biaya", "kendaraan", "n_evals", "eval_terbaik", "waktu", "rute"]].copy()
    ul["algoritma"] = ul["algoritma"].map(lambda a: NAMA.get(a, a))
    ul.columns = ["Algoritma", "Seed", "Z", "Biaya (CNY)", "Kendaraan", "Evaluasi", "Evaluasi ke terbaik", "Waktu (detik)", "Rute"]
    st.dataframe(ul.style.format({"Z": "{:.3f}", "Biaya (CNY)": "{:.2f}", "Waktu (detik)": "{:.2f}"}), hide_index=True, **W)
with tab[3]:
    pilih2 = st.radio("Algoritma ", urut_alg(df.algoritma.unique()), format_func=lambda a: NAMA.get(a, a), horizontal=True,
                      label_visibility="collapsed")
    sol2 = vc.evaluasi(parse_rute(df[df.algoritma == pilih2].sort_values("Z").iloc[0]["rute"]), data)
    bagian("Rute per kendaraan")
    st.dataframe(vc.tabel_rute(sol2, data), hide_index=True, **W)
    bagian("Jadwal kedatangan")
    st.dataframe(vc.tabel_jadwal(sol2, data), hide_index=True, **W)
with tab[4]:
    pilih3 = st.radio("Algoritma  ", urut_alg(df.algoritma.unique()), format_func=lambda a: NAMA.get(a, a), horizontal=True,
                      label_visibility="collapsed")
    sol3 = vc.evaluasi(parse_rute(df[df.algoritma == pilih3].sort_values("Z").iloc[0]["rute"]), data)
    st.dataframe(vc.cek_kendala(sol3, data), hide_index=True, **W)
    catatan("Pers. 17 (jendela optimal) adalah kendala lunak: kunjungan di luar [e<sub>i</sub>, l<sub>i</sub>] boleh, tetapi didenda. "
            "Pada S3, kunjungan di luar jendela toleransi (E<sub>i</sub>, L<sub>i</sub>) kena penalti 1.000 per kunjungan.")
with tab[5]:
    bagian("Unduh data", "Ringkasan, semua ulangan, serta rute dan jadwal terbaik tiap algoritma.")
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        R.to_excel(w, sheet_name="Ringkasan", index=False)
        df.to_excel(w, sheet_name="Semua_ulangan", index=False)
        for a in urut_alg(df.algoritma.unique()):
            s_ = vc.evaluasi(parse_rute(df[df.algoritma == a].sort_values("Z").iloc[0]["rute"]), data)
            vc.tabel_rute(s_, data).to_excel(w, sheet_name=f"Rute_{a}"[:31], index=False)
            vc.tabel_jadwal(s_, data).to_excel(w, sheet_name=f"Jadwal_{a}"[:31], index=False)
    st.download_button("Unduh hasil (Excel)", buf.getvalue(), file_name=f"Hasil_Dashboard_UAS_{sk}.xlsx", type="primary")
