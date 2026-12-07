"""Dashboard Streamlit: Peforecasting Penumpang KRL Commuter Line Jabodetabek.

Jalankan dari folder UAS:   streamlit run app/streamlit_app.py
Tampilan bawaan membaca hasil analisis tersimpan; fitur interaktif memakai modul src/krl.py.
"""
import json
from html import escape
import re
import sys
import textwrap
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import krl  # noqa: E402
from map_view import peta_leaflet  # noqa: E402

st.set_page_config(page_title="KRL Jabodetabek | Analisis Penumpang", layout="wide", initial_sidebar_state="collapsed")

BIRU, ORANYE, HIJAU, MERAH, ABU = "#B51F35", "#A56A35", "#86536D", "#D1434C", "#989093"
GELAP = "#4D484B"
WARNA_MODEL = {"Seasonal naive": ABU, "SARIMA (pandemi dipakai apa adanya)": ORANYE,
               "SARIMA (pandemi = data hilang)": HIJAU, "SARIMAX (pandemi = data hilang) + Lebaran": BIRU}
LAYOUT = dict(margin=dict(l=18, r=28, t=52, b=40), legend=dict(orientation="h", y=-0.2),
              font=dict(family="Arial, sans-serif", size=12, color="#504044"), hovermode="x unified")

st.markdown(f"<style>{(Path(__file__).parent / 'dashboard.css').read_text()}</style>", unsafe_allow_html=True)

MODEL_LABEL = {"Seasonal naive": "Seasonal Naive", "SARIMA (pandemi dipakai apa adanya)": "SARIMA (dengan data pandemi)",
               "SARIMA (pandemi = data hilang)": "SARIMA (data pandemi dianggap kosong)",
               "SARIMAX (pandemi = data hilang) + Lebaran": "SARIMAX (dengan faktor Lebaran)"}


def tabel(data, **kwargs):
    """Readable labels, consistent numeric precision and bounded table scrolling."""
    frame = data.copy()
    labels = {"bulan_kosong": "Bulan kosong", "data_mulai": "Data mulai", "perubahan_%": "Perubahan (%)",
              "penumpang_ribu": "Perjalanan (ribu)", "bulan": "Bulan", "penjelasan": "Keterangan",
              "order": "Orde (p,d,q)", "seasonal": "Orde musiman", "rata2_per_hari_ribu": "Harian (ribu)",
              "jendela_lebaran": "Proporsi hari Lebaran", "sumber": "Jenis data", "cakupan_interval": "Cakupan interval (%)",
              "MAE": "MAE (ribu)", "RMSE": "RMSE (ribu)", "Bias": "Bias (ribu)", "MAPE": "MAPE (%)"}
    if "cakupan_interval" in frame.columns:
        frame["cakupan_interval"] = frame["cakupan_interval"] * 100
    if not isinstance(frame.index, pd.RangeIndex):
        frame.index = frame.index.map(lambda v: MODEL_LABEL.get(v, v))
        frame.index.name = frame.index.name or "Pengamatan"
        frame = frame.reset_index()
    if "model" in frame.columns:
        frame["model"] = frame["model"].replace(MODEL_LABEL)
    frame = frame.rename(columns=labels)
    config = {}
    for col in frame.columns:
        if pd.api.types.is_numeric_dtype(frame[col]) and not pd.api.types.is_bool_dtype(frame[col]):
            fmt = "%d" if pd.api.types.is_integer_dtype(frame[col]) else ("%.4f" if str(col) in ["ADF p", "KPSS p", "p_value", "p"] else "%.2f")
            config[col] = st.column_config.NumberColumn(str(col), format=fmt)
        elif str(col) in ["Keterangan", "model", "skenario"]:
            config[col] = st.column_config.TextColumn(str(col).capitalize(), width="large")
    kwargs.pop("hide_index", None)
    kwargs.setdefault("height", min(40 + len(frame) * 36 + 3, 440))
    st.dataframe(frame, hide_index=True, row_height=36, column_config=config, **kwargs)


def grafik(fig, **kwargs):
    """Gaya grafik bersama untuk seluruh halaman, termasuk tampilan peta."""
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      colorway=[BIRU, ORANYE, GELAP, HIJAU, MERAH, ABU],
                      title_font=dict(size=14, color="#352A2C"),
                      hoverlabel=dict(bgcolor="#FFFAFA", font_color="#352A2C", bordercolor="#E9CED1"),
                      separators=",.")
    is_map = any(t.type == "scattermap" for t in fig.data)
    if not is_map:
        fig.update_layout(margin=dict(l=30, r=35, t=60 if fig.layout.title.text else 25, b=85),
                          legend=dict(orientation="h", y=-.22, x=0, xanchor="left", yanchor="top", font=dict(size=11)))
        if fig.layout.title.text:
            fig.update_layout(title=dict(text="<br>".join(textwrap.wrap(fig.layout.title.text, 65)), x=.02, xanchor="left"))
        for trace in fig.data:
            if trace.name in MODEL_LABEL:
                trace.name = MODEL_LABEL[trace.name]
    fig.update_xaxes(showgrid=False, zeroline=False, tickfont=dict(size=11), automargin=True, title_standoff=16)
    fig.update_yaxes(gridcolor="rgba(111,65,70,.09)", zerolinecolor="rgba(111,65,70,.16)",
                     tickfont=dict(size=11), automargin=True, title_standoff=16)
    config = {"displaylogo": False, "responsive": True, "modeBarButtonsToRemove": ["lasso2d", "select2d"]}
    config.update(kwargs.pop("config", {}))
    st.plotly_chart(fig, width="stretch", theme=None, config=config, **kwargs)


# ============================================================ data
@st.cache_data(show_spinner=False)
def muat():
    mentah = krl.baca_mentah()
    lebar = krl.tabel_lebar(mentah)
    s = krl.seri_krl(mentah)
    siap = pd.read_csv(krl.PROCESSED / "krl_bulanan.csv", index_col="bulan", parse_dates=True)
    P = json.loads((ROOT / "output" / "hasil_pemodelan.json").read_text())
    R = json.loads((ROOT / "output" / "ringkasan_ramalan.json").read_text())
    meta = json.loads((krl.RAW / "metadata_sumber.json").read_text())
    return mentah, lebar, s, siap, P, R, meta


try:
    mentah, lebar, s, siap, P, R, meta = muat()
except FileNotFoundError as e:
    st.error(f"Data analisis belum tersedia. Hubungi pengelola dashboard.")
    st.stop()

K0 = krl.Konfigurasi(**{k: (tuple(v) if isinstance(v, list) else v) for k, v in P["konfigurasi"].items()})
ORDE = {n: (tuple(o["order"]), tuple(o["seasonal"])) for n, o in P["orde"].items()}
TERPILIH = P["terpilih"]
EV = pd.DataFrame(P["evaluasi"])
harian = s / s.index.days_in_month


@st.cache_data(show_spinner=False)
def muat_jaringan_cache():
    return krl.muat_jaringan()


def k_dari(**ubah) -> krl.Konfigurasi:
    return krl.Konfigurasi(**{**K0.__dict__, **ubah})


@st.cache_data(show_spinner="Melatih model")
def ramalan_cache(nama: str, h: int, alpha: float, sampai: str | None = None):
    k = k_dari(alpha=alpha)
    akhir = sampai or str(s.index[-1].date())
    r = krl.ramal_model(nama, s, k, akhir, h, ORDE)
    return r.tabel(), r.info


@st.cache_data(show_spinner="Menyiapkan pemodelan historis")
def pemodelan_historis_cache(nama: str):
    if nama == "Seasonal naive":
        prediksi = harian.shift(12) * s.index.days_in_month
        return prediksi.dropna()
    hasil = krl.ramal_model(nama, s, K0, str(s.index[-1].date()), 14, ORDE)
    k_model = k_dari(tangani_covid=krl.MODEL[nama]["covid"])
    target = krl.target_latih(s, k_model, str(s.index[-1].date()))
    prediksi_log = hasil.model.get_prediction(dynamic=False).predicted_mean
    prediksi = pd.Series(krl.ke_bulanan(prediksi_log, target.index), index=target.index)
    prediksi = prediksi.where(target.notna())
    prediksi.iloc[:13] = np.nan
    return prediksi


@st.cache_data(show_spinner="Menghitung ulang validasi dan uji")
def eksperimen_cache(awal_latih, covid_selesai, tangani_covid, sebelum, sesudah, pakai_lebaran):
    k = k_dari(awal_latih=awal_latih, covid_selesai=covid_selesai, tangani_covid=tangani_covid,
               lebaran_sebelum=sebelum, lebaran_sesudah=sesudah)
    orde = ORDE["SARIMAX (pandemi = data hilang) + Lebaran"] if pakai_lebaran else ORDE["SARIMA (pandemi = data hilang)"]
    out, garis = {}, {}
    for tahap, sampai in [("validasi", k.akhir_latih), ("uji", k.akhir_validasi)]:
        idx = s.loc[sampai:].index[1:13]
        r = krl.ramal_sarima(s, k, sampai, len(idx), *orde, pakai_lebaran=pakai_lebaran)
        out[tahap] = krl.metrik(s.loc[idx], r.prediksi)
        garis[tahap] = r.tabel()
    return out, garis, r.info


def tandai(fig, teks=True):
    fig.add_vline(x=pd.Timestamp("2013-07-01"), line_dash="dash", line_color=HIJAU)
    fig.add_vrect(x0=pd.Timestamp("2020-03-01"), x1=pd.Timestamp("2022-12-31"), fillcolor=MERAH, opacity=.07, line_width=0)
    if teks:
        fig.add_annotation(x=pd.Timestamp("2013-07-01"), y=1, yref="paper", text="Jul 2013: e-ticketing & tarif progresif",
                           showarrow=False, xanchor="left", yanchor="top", font=dict(size=11, color=HIJAU))
        fig.add_annotation(x=pd.Timestamp("2020-03-01"), y=1, yref="paper", text="Pandemi & PPKM", showarrow=False,
                           xanchor="left", yanchor="top", font=dict(size=11, color=MERAH))


_BULAN = {"January": "Januari", "February": "Februari", "March": "Maret", "May": "Mei", "June": "Juni", "July": "Juli",
          "August": "Agustus", "October": "Oktober", "December": "Desember", "Aug": "Agu", "Oct": "Okt", "Dec": "Des"}


def id_(teks: str) -> str:
    """Nama bulan Inggris (hasil strftime) menjadi bahasa Indonesia."""
    return re.sub(r"\b(" + "|".join(_BULAN) + r")\b", lambda m: _BULAN[m.group(1)], str(teks))


def juta(x):
    return f"{x / 1000:,.2f} jt".replace(",", "X").replace(".", ",").replace("X", ".")


def angka(x, d=2):
    return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def ikon(nama):
    bentuk = {
        "stasiun": '<rect x="5" y="3" width="14" height="15" rx="4"/><path d="M5 10h14M8 22l3-4m5 4-3-4"/><path d="M8 14h1m6 0h1"/>',
        "lintas": '<path d="M5 5v8a6 6 0 0 0 6 6h8M5 5h9a5 5 0 0 1 5 5v9"/><circle cx="5" cy="5" r="2"/><circle cx="19" cy="19" r="2"/>',
        "lokasi": '<path d="M19 10c0 5-7 11-7 11S5 15 5 10a7 7 0 0 1 14 0Z"/><circle cx="12" cy="10" r="2"/>',
    }
    return f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{bentuk[nama]}</svg>'


def reset_peta():
    st.session_state["peta_lintas"] = "Semua lintas"
    st.session_state["peta_fokus"] = "Seluruh lintas"
    st.session_state["peta_dasar"] = "Terang"
    st.session_state["peta_label"] = False


# ============================================================ navigasi
HALAMAN = ["Ringkasan", "Data & Kualitas", "Eksplorasi Data", "Tahapan & Pemodelan", "Evaluasi Model",
           "Forecasting Interaktif", "Peta & Cari Rute", "Eksperimen Sensitivitas", "Kesimpulan & Rekomendasi"]
def buka_halaman(nama):
    st.session_state["halaman"] = nama


label_halaman = {"Ringkasan": "Ringkasan", "Data & Kualitas": "Data", "Eksplorasi Data": "Eksplorasi",
                 "Tahapan & Pemodelan": "Pemodelan", "Evaluasi Model": "Evaluasi",
                 "Forecasting Interaktif": "Forecasting", "Peta & Cari Rute": "Peta & rute",
                 "Eksperimen Sensitivitas": "Sensitivitas", "Kesimpulan & Rekomendasi": "Kesimpulan"}
with st.container(key="topbar"):
    logo, menu = st.columns([1.15, 5], vertical_alignment="center")
    with logo:
        logo_svg = (Path(__file__).parent / "logo_lintas.svg").read_text()
        st.markdown(f'<div class="brand"><div class="brand-mark">{logo_svg}</div><div><strong>lintas<span>.</span>krl</strong>'
                    '<small>ATLAS PERJALANAN</small></div></div>', unsafe_allow_html=True)
    with menu:
        hal = st.radio("Navigasi", HALAMAN, format_func=lambda x: label_halaman.get(x, x),
                       horizontal=True, label_visibility="collapsed", key="halaman")

st.markdown(f'<div class="page-context"><span>KRL Jabodetabek / <strong>{escape(label_halaman.get(hal, hal))}</strong></span>'
            f'<span class="data-status">Data sampai {id_(f"{s.index[-1]:%B %Y}")}</span></div>', unsafe_allow_html=True)

uji_terpilih = EV[(EV.tahap == "uji") & (EV.model == TERPILIH)].iloc[0]
uji_naive = EV[(EV.tahap == "uji") & (EV.model == "Seasonal naive")].iloc[0]
ram = pd.DataFrame({k: R["ramalan"][k] for k in ["prediksi", "bawah", "atas"]}, index=pd.to_datetime(R["ramalan"]["bulan"]))

ALUR_ANALISIS = ["Ringkasan", "Data & Kualitas", "Eksplorasi Data", "Tahapan & Pemodelan",
                 "Evaluasi Model", "Forecasting Interaktif", "Kesimpulan & Rekomendasi"]
PANDUAN = {
    "Ringkasan": ("1 · Tujuan analisis", "Berapa jumlah perjalanan KRL yang perlu diperkirakan untuk bulan-bulan mendatang?", "Mulai dari tujuan dan hasil utama, lalu telusuri data serta cara memperoleh hasilnya."),
    "Data & Kualitas": ("2 · Kenali data", "Data apa yang dipakai dan apakah datanya layak dianalisis?", "Data BPS berisi total perjalanan bulanan seluruh jaringan. Peta memakai sumber terpisah dan tidak masuk model."),
    "Eksplorasi Data": ("3 · Temukan pola", "Bagaimana perjalanan berubah dari waktu ke waktu?", "Amati tren, pandemi, dan Lebaran. Temuan ini menjadi alasan penyiapan data dan pemilihan metode."),
    "Tahapan & Pemodelan": ("4 · Pilih model", "Model mana yang paling baik pada periode validasi?", "Empat kandidat dibandingkan pada periode yang sama. Model dipilih dari MAPE validasi, lalu diuji pada periode berikutnya."),
    "Evaluasi Model": ("5 · Periksa hasil", "Seberapa dekat prediksi dengan aktual pada data uji?", "Model sudah dipilih. Sekarang bandingkan prediksinya dengan aktual November 2025–Oktober 2026."),
    "Forecasting Interaktif": ("6 · Lihat forecasting", "Setelah diuji, berapa perkiraan perjalanan ke depan?", "Model dilatih ulang sampai Oktober 2026 untuk membuat forecasting. Aktual pada periode mendatang belum tersedia."),
    "Kesimpulan & Rekomendasi": ("7 · Gunakan hasil", "Apa kesimpulan dan bagaimana hasilnya dapat digunakan?", "Hubungkan pola data, hasil evaluasi, dan forecasting dengan rekomendasi serta batas penggunaannya."),
    "Peta & Cari Rute": ("Fitur tambahan · Peta dan rute", "Bagaimana menelusuri jaringan dan memperkirakan perjalanan?", "Waktu dan tarif adalah perkiraan. Forecasting penumpang tetap untuk seluruh jaringan per bulan, bukan untuk rute tertentu."),
    "Eksperimen Sensitivitas": ("Analisis tambahan · Uji asumsi", "Apakah hasil tetap masuk akal jika asumsi diubah?", "Bagian ini mendukung penalaran statistik dan pembahasan keterbatasan. Pengaturan utama tidak otomatis berubah."),
}
langkah, pertanyaan, tujuan = PANDUAN[hal]
st.markdown(f'<div class="analysis-guide"><small>{langkah}</small><strong>{pertanyaan}</strong><p>{tujuan}</p></div>', unsafe_allow_html=True)

# ============================================================ 1. RINGKASAN
if hal == "Ringkasan":
    st.markdown('''<div class="hero"><div class="hero-content"><div class="eyebrow">JABODETABEK &nbsp; / &nbsp; ANGKUTAN PERKOTAAN</div>
                <h1>Atlas KRL Jabodetabek</h1>
                <p>Jelajahi jaringan dan pantau pola perjalanan. Forecasting bulanan membantu melihat kebutuhan penumpang ke depan.</p></div>
                <div class="hero-aside"><div class="hero-aside-label">RUANG LINGKUP</div><h3>KRL Jabodetabek</h3>
                <p>Data BPS bulanan mencakup perjalanan di seluruh jaringan. Peta menggunakan data OpenStreetMap.</p>
                <div class="hero-aside-bottom"><span>DATA AKTUAL</span><b>JAN 2006 — OKT 2026</b></div></div></div>''', unsafe_allow_html=True)
    st.markdown('<div class="section-kicker">RINGKASAN DATA</div>', unsafe_allow_html=True)
    judul_stat, filter_tahun = st.columns([3, 1], vertical_alignment="bottom")
    judul_stat.subheader("Perjalanan dalam setahun")
    tahun_ringkas = filter_tahun.selectbox("Tahun pengamatan", list(range(2006, s.index[-1].year + 1)), index=s.index[-1].year - 2006)
    nilai_tahun = s.loc[str(tahun_ringkas)]
    nilai_lalu = s.loc[str(tahun_ringkas - 1)] if tahun_ringkas > s.index[0].year else None
    n_bulan = len(nilai_tahun)
    total = nilai_tahun.sum()
    rata = total / sum(nilai_tahun.index.days_in_month)
    persen = 100 * (total / nilai_lalu.iloc[:n_bulan].sum() - 1) if nilai_lalu is not None else None
    st.caption(f"BPS · {tahun_ringkas} · {n_bulan} bulan data aktual" + (" · Tahun belum lengkap" if n_bulan < 12 else "") + " · Satuan perjalanan, bukan orang unik")
    c = st.columns(4)
    c[0].metric("Total perjalanan", juta(total), f"{angka(persen, 1)}% dari periode sama tahun sebelumnya" if persen is not None else "Tahun pertama pengamatan", delta_color="off")
    c[1].metric("Rata-rata per hari", f"{angka(rata, 0)} rb", "Selama periode tersedia", delta_color="off")
    c[2].metric("Bulan tertinggi", juta(nilai_tahun.max()), id_(nilai_tahun.idxmax().strftime("%B %Y")), delta_color="off")
    c[3].metric("Rata-rata selisih prediksi (MAPE)", f"{angka(uji_terpilih.MAPE)}%", "Data uji · semakin kecil semakin baik", delta_color="off")
    st.markdown(f'<div class="summary-strip"><div><small>Model terpilih</small><strong>SARIMAX dengan efek Lebaran</strong></div>'
                f'<div><small>Estimasi total 2026</small><strong>{angka(R["total_tahunan_juta"]["2026"], 1)} juta perjalanan</strong></div>'
                '<div><small>Periode forecasting</small><strong>November 2026 sampai Desember 2027</strong></div></div>', unsafe_allow_html=True)

    st.markdown('<div class="section-kicker">PETA JARINGAN</div>', unsafe_allow_html=True)
    map_title, map_action = st.columns([3, 1], vertical_alignment="center")
    map_title.subheader("Lintas dan stasiun")
    map_action.button("Cari rute", on_click=buka_halaman, args=("Peta & Cari Rute",), width="stretch")
    st.caption("Pilih lintas untuk menjelajahi jaringan. Jumlah penumpang per stasiun tidak tersedia dalam data BPS.")
    jaringan = muat_jaringan_cache()
    posisi = {item["nama"]: (item["lat"], item["lon"]) for item in jaringan["stasiun"]}
    with st.container(key="map_toolbar"):
        c_lintas, c_stasiun, c_dasar = st.columns([2, 2, 1.3])
        lintas_pilihan = c_lintas.selectbox("Lintas KRL", ["Semua lintas"] + list(jaringan["lin"]), key="peta_lintas")
        tampil_stasiun = list(posisi) if lintas_pilihan == "Semua lintas" else jaringan["lin"][lintas_pilihan]["urutan"]
        fokus = c_stasiun.selectbox("Cari stasiun", ["Seluruh lintas"] + sorted(set(tampil_stasiun)), key="peta_fokus")
        dasar = c_dasar.selectbox("Peta dasar", ["Terang", "Jalan"], key="peta_dasar")
        pengaturan, reset = st.columns([3, 1], vertical_alignment="center")
        label_stasiun = pengaturan.toggle("Nama stasiun", value=False, key="peta_label")
        reset.button("Atur ulang peta", on_click=reset_peta, width="stretch")
    tampil_stasiun = list(dict.fromkeys(tampil_stasiun))
    peta_leaflet(jaringan, selected=lintas_pilihan, focus=fokus, labels=label_stasiun, basemap=dasar, height=510)
    legenda = "".join(f'<span><i style="background:{escape(l["warna"])}"></i>{escape(n)}</span>'
                      for n, l in jaringan["lin"].items() if lintas_pilihan == "Semua lintas" or n == lintas_pilihan)
    st.markdown(f'<div class="map-legend">{legenda}</div>', unsafe_allow_html=True)
    jaringan_kartu = st.columns(3)
    anggota = [n for n,l in jaringan["lin"].items() if fokus in l["urutan"]] if fokus in posisi else []
    info_jaringan = [
        ("stasiun", "Stasiun ditampilkan", str(len(tampil_stasiun)), "Titik stasiun pada pilihan lintas"),
        ("lintas", "Cakupan peta", "6 lintas" if lintas_pilihan == "Semua lintas" else "1 lintas", lintas_pilihan),
        ("lokasi", "Stasiun pilihan", fokus if fokus in posisi else "Belum dipilih", " / ".join(anggota) if anggota else "Cari stasiun untuk melihat lokasinya"),
    ]
    for col, (nama_ikon, label, nilai, detail) in zip(jaringan_kartu, info_jaringan):
        col.markdown(f'<div class="network-card"><div class="network-card-head"><span class="network-icon">{ikon(nama_ikon)}</span>'
                     f'<span>{escape(label)}</span></div><strong>{escape(nilai)}</strong><p>{escape(detail)}</p></div>', unsafe_allow_html=True)
    st.markdown("Jaringan dan peta dasar: [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). Garis lintas bersifat skematik; data ini tidak memuat penumpang per stasiun.")

    judul, pilihan = st.columns([3, 2], vertical_alignment="center")
    judul.markdown("#### Perjalanan aktual dan forecasting")
    periode = pilihan.segmented_control("Periode grafik", ["Sejak 2019", "Seluruh periode"], default="Sejak 2019", label_visibility="collapsed")
    hist = s.loc["2019":] if periode != "Seluruh periode" else s

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=hist.index, y=hist / 1000, name="Aktual BPS", line=dict(color=GELAP, width=1.8)))
    fig.add_trace(go.Scatter(x=list(ram.index) + list(ram.index[::-1]), y=list(ram.atas / 1000) + list(ram.bawah[::-1] / 1000),
                             fill="toself", fillcolor="rgba(181,31,53,.15)", line=dict(width=0), name="interval 95%", hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=ram.index, y=ram.prediksi / 1000, name="forecasting", line=dict(color=BIRU, width=2.4)))
    if periode == "Seluruh periode":
        tandai(fig)
    else:
        fig.add_vrect(x0="2020-03-01", x1="2022-12-31", fillcolor=ABU, opacity=.09, line_width=0,
                      annotation_text="Pandemi dan PPKM", annotation_position="top left")
    fig.update_layout(**LAYOUT, height=370,
                      yaxis_title="juta perjalanan")
    grafik(fig)

    st.markdown('<div class="section-kicker">JELAJAHI RAMALAN</div>', unsafe_allow_html=True)
    st.subheader("Forecasting per bulan")
    st.caption("Pilih bulan untuk melihat forecasting bulanan dan rentang prediksinya. Angka berlaku untuk seluruh jaringan KRL.")
    bulan_pilihan = st.selectbox("Bulan forecasting", list(ram.index), format_func=lambda t: id_(t.strftime("%B %Y")))
    v = ram.loc[bulan_pilihan]
    c = st.columns(3)
    c[0].metric("Forecasting perjalanan", juta(v.prediksi), id_(bulan_pilihan.strftime("%B %Y")), delta_color="off")
    c[1].metric("Batas bawah 95%", juta(v.bawah), "Interval prediksi", delta_color="off")
    c[2].metric("Batas atas 95%", juta(v.atas), "Interval prediksi", delta_color="off")
    fig_bulan = go.Figure()
    fig_bulan.add_trace(go.Scatter(x=list(ram.index) + list(ram.index[::-1]),
                                 y=list(ram.atas / 1000) + list(ram.bawah[::-1] / 1000),
                                 fill="toself", fillcolor="rgba(181,31,53,.13)", line=dict(width=0), name="Interval prediksi 95%", hoverinfo="skip"))
    fig_bulan.add_trace(go.Scatter(x=ram.index, y=ram.prediksi / 1000, mode="lines+markers",
                                 line=dict(color=BIRU, width=2), name="Forecasting"))
    fig_bulan.add_trace(go.Scatter(x=[bulan_pilihan], y=[v.prediksi / 1000], mode="markers",
                                 marker=dict(color=BIRU, size=11, line=dict(color="#fff", width=2)), name="Bulan pilihan"))
    fig_bulan.update_layout(**LAYOUT, height=345, yaxis_title="juta perjalanan per bulan",
                           xaxis=dict(tickmode="array", tickvals=ram.index[::2],
                                      ticktext=[id_(t.strftime("%b %y")) for t in ram.index[::2]]))
    grafik(fig_bulan)
    st.caption("Forecasting November 2026 sampai Desember 2027 berdasarkan data BPS. Pilihan bulan menyorot hasil yang tersedia.")

    a, b = st.columns(2)
    with a:
        st.markdown("#### Tujuan analisis")
        st.markdown("""
Analisis ini memperkirakan jumlah perjalanan KRL Jabodetabek untuk mendukung perencanaan kapasitas.
Forecasting disertai interval prediksi agar ketidakpastiannya dapat dipertimbangkan.

**Rumusan masalah**
1. Bagaimana pola penumpang KRL 2006–2026 (tren, musiman, peristiwa)?
2. Model apa yang paling akurat untuk 12 bulan ke depan, dan bagaimana menangani pandemi serta Lebaran yang bergeser?
3. Berapa perkiraan penumpang November 2026 – Desember 2027?
""")
    with b:
        st.markdown("#### Yang perlu diperhatikan")
        st.markdown(f"""
- **Lebaran 2027:** model memperkirakan penurunan sementara pada Maret. Tanggal Lebaran digunakan sebagai variabel karena bergeser setiap tahun.
- **Akurasi:** MAPE uji model terpilih **{angka(uji_terpilih.MAPE)}%**, dibandingkan {angka(uji_naive.MAPE)}% pada seasonal naive.
- **Konteks historis:** perubahan tiket dan tarif pada 2013 serta pandemi 2020 sampai 2022 memengaruhi pola perjalanan.
""")
        st.markdown('<div class="peringatan"><b>Batas klaim:</b> forecasting berasal dari pola historis dan tidak memperhitungkan kebijakan baru '
                    '(tarif, jalur, gangguan besar). Angka adalah jumlah <b>perjalanan</b>, bukan orang unik.</div>', unsafe_allow_html=True)

# ============================================================ 2. DATA & KUALITAS
elif hal == "Data & Kualitas":
    st.title("Data dan sumber")
    st.caption("Cakupan pengamatan, definisi variabel, dan pemeriksaan kualitas data sebelum pemodelan.")
    c = st.columns(4)
    c[0].metric("Sumber", "BPS", "Tabel Statistik bps.go.id", delta_color="off")
    c[1].metric("Unit analisis", "Bulan", "Jan 2006 – Okt 2026", delta_color="off")
    c[2].metric("Panjang deret KRL", f"{len(s)} bulan", "tanpa bulan kosong", delta_color="off")
    c[3].metric("Cakupan analisis", "Jabodetabek", "Seluruh jaringan KRL", delta_color="off")

    st.markdown("#### Sumber dan kamus variabel")
    m = meta[0]
    st.markdown(f'''<div class="source-grid">
    <a class="source-card" href="{escape(m['url'])}" target="_blank" rel="noopener"><small>DATA PERJALANAN</small><strong>Badan Pusat Statistik</strong><p>Tabel jumlah penumpang kereta api, baris Jabodetabek.</p><span>Buka tabel BPS</span></a>
    <a class="source-card" href="https://www.openstreetmap.org/relation/16877210" target="_blank" rel="noopener"><small>JARINGAN DAN STASIUN</small><strong>OpenStreetMap</strong><p>Relasi rute dan koordinat stasiun. Lisensi ODbL.</p><span>Lihat sumber geografis</span></a>
    <a class="source-card" href="https://holidays.readthedocs.io/en/latest/auto_gen_docs/indonesia/" target="_blank" rel="noopener"><small>KALENDER PERHITUNGAN</small><strong>Indonesia holidays</strong><p>Tanggal libur untuk menghitung variabel Lebaran.</p><span>Lihat dokumentasi kalender</span></a></div>''', unsafe_allow_html=True)
    with st.expander("Rincian sumber geografis dan lisensi"):
        for nama, ids in muat_jaringan_cache()["relasi_osm"].items():
            tautan = ", ".join(f"[Relasi {i}](https://www.openstreetmap.org/relation/{i})" for i in ids)
            st.markdown(f"**{nama}:** {tautan}")
        st.markdown("Jaringan dan peta dasar: [OpenStreetMap](https://www.openstreetmap.org/copyright). Data jaringan berlisensi Open Database License. Tampilan Terang menggunakan peta yang sama dengan warna netral.")
    st.markdown(f"""
| Aspek | Keterangan |
|---|---|
| Tabel | [{m['judul']}]({m['url']}) · diperbarui BPS {m['diperbarui_bps']} · diakses {m['diakses']} |
| Sumber asli dalam tabel BPS | [PT Kereta Api Indonesia](https://www.kai.id/profil-perusahaan), [KAI Commuter](https://commuterline.id/), dan [Dinas Perhubungan DKI Jakarta](https://dishub.jakarta.go.id/) |
| Target | **Jabodetabek** = penumpang KRL Commuter Line (ribu perjalanan per bulan) |
| Turunan | rata-rata per hari = bulanan ÷ jumlah hari; log rata-rata per hari = target model |
| Variabel Lebaran | proporsi hari dalam sebulan dari 7 hari sebelum sampai 7 hari sesudah Idul Fitri (kalender perhitungan: [Python holidays](https://holidays.readthedocs.io/en/latest/auto_gen_docs/indonesia/)) |
| Periode pandemi | Maret 2020 – Desember 2022 ([pencabutan PPKM, 30 Desember 2022](https://setkab.go.id/presiden-jokowi-umumkan-pencabutan-kebijakan-ppkm/)) |
""")

    a, b = st.columns(2)
    with a:
        st.markdown("#### Kelengkapan per moda")
        kos = pd.DataFrame({"bulan_kosong": lebar.isna().sum(), "data_mulai": [id_(f"{lebar[c].first_valid_index():%b %Y}") for c in lebar]})
        tabel(kos, width="stretch")
        st.caption("Kereta bandara, MRT, LRT, dan Whoosh baru masuk tabel BPS sejak 2024. Nov–Des 2026 belum dirilis.")
    with b:
        st.markdown("#### Konsistensi dan pencocokan")
        sel = lebar["Total"] - lebar[["Jawa (Jabodetabek+Non Jabodetabek)", "Non Jawa (Sumatera + Sulawesi)", "Kereta Bandara", "MRT", "LRT",
                                       "Kereta cepat (Whoosh)"]].sum(axis=1, min_count=1)
        st.markdown(f"""
- **Duplikat:** {int(mentah.duplicated(['tahun', 'bulan', 'kereta_api']).sum())} · **bulan KRL kosong:** {int(s.isna().sum())}
- **Total vs jumlah moda:** {int((sel.abs() > 5).sum())} bulan berselisih > 5 ribu. **Oktober 2009** selisih {angka(sel.abs().max(), 0)} ribu
  (Total sama dengan September 2009, kemungkinan salah salin di BPS). Baris KRL konsisten; Total tidak dipakai model.
- **Pencocokan publikasi:** lima angka bulanan sesuai dengan publikasi pembanding pada ketelitian yang ditampilkan.
""")
        with st.expander("Lihat publikasi pembanding"):
            st.markdown("""
| Periode | Angka pembanding | Publikasi |
|---|---:|---|
| Sep 2024 | 27,6 juta | [Bisnis.com, 4 Nov 2024](https://ekonomi.bisnis.com/read/20241104/98/1812922/bps-jumlah-angkutan-penumpang-dan-barang-kereta-api-turun-per-september-2024) |
| Okt 2024 | 29,9 juta | [Bisnis.com, 2 Des 2024](https://ekonomi.bisnis.com/read/20241202/98/1820781/bps-catat-378-juta-orang-naik-kereta-sepanjang-oktober-2024) |
| Feb 2025 | 27,2 juta | [Bisnis.com, 9 Apr 2025](https://ekonomi.bisnis.com/read/20250409/98/1867411/lesu-jumlah-penumpang-kereta-api-hanya-42-juta-pada-februari-2025) |
| Mar 2025 | 26,97 juta | [GoodStats, 12 Mei 2025](https://data.goodstats.id/statistic/jumlah-penumpang-kereta-api-capai-40-juta-pada-maret-2025-liZla) |
| Jul 2025 | 31,4 juta | [KAI Commuter, 8 Agu 2025](https://www.kci.id/id/informasi-publik/berita/kai-commuter-catat-rekor-pengguna-harian-juli-2025-jumlah-pengguna-commuter-line-jabodetabek-tembus-31-4-juta) |
""")
            st.caption("Berita dipakai untuk pencocokan angka. Deret analisis tetap berasal dari tabel BPS.")
        st.markdown('<div class="catatan">Data mengikuti tabel BPS tahun 2006–2026. Titik pada sumber digunakan sebagai pemisah ribuan, sedangkan tanda "-" menunjukkan data kosong.</div>', unsafe_allow_html=True)

    st.markdown("#### Bulan dengan perubahan perjalanan yang sangat besar")
    dlog = np.log(harian).diff()
    q1, q3 = dlog.quantile([.25, .75])
    anom = dlog[(dlog < q1 - 3 * (q3 - q1)) | (dlog > q3 + 3 * (q3 - q1))]
    penjelasan = {"2013-07": "e-ticketing & tarif progresif (1 Jul 2013)", "2020-03": "awal pandemi", "2020-04": "PSBB",
                  "2020-06": "PSBB transisi", "2021-07": "PPKM Darurat (Delta)", "2021-09": "pelonggaran PPKM",
                  "2021-10": "pelonggaran PPKM", "2022-02": "gelombang Omicron", "2022-03": "pemulihan sesudah Omicron"}
    tabel(pd.DataFrame({"bulan": anom.index.strftime("%b %Y").map(id_), "perubahan_%": ((np.exp(anom) - 1) * 100).round(1).values,
                               "penumpang_ribu": s[anom.index].values, "penjelasan": [penjelasan.get(f"{t:%Y-%m}", "") for t in anom.index]}),
                 hide_index=True, width="stretch")
    st.caption("Perubahan ekstrem bertepatan dengan perubahan layanan atau pandemi. Data tetap dipertahankan; periode pandemi ditangani khusus saat pemodelan.")

    st.markdown("#### Tabel data")
    rentang = st.slider("Rentang tahun", 2006, int(s.index[-1].year), (2023, int(s.index[-1].year)))
    tampil = s.loc[str(rentang[0]):str(rentang[1])].to_frame("KRL Jabodetabek (ribu perjalanan)")
    tampil.index = tampil.index.strftime("%Y-%m")
    tabel(tampil, width="stretch", height=320)
    st.download_button("Unduh CSV (ribu perjalanan)", tampil.to_csv().encode("utf-8"), "penumpang_kereta_bps.csv", "text/csv")

# ============================================================ 3. EDA
elif hal == "Eksplorasi Data":
    st.title("Pola perjalanan KRL Jabodetabek")
    st.caption("Telusuri tren, pola tahunan, dan perubahan perjalanan pada bulan Lebaran.")
    tren_tab, musim_tab, teknis_tab = st.tabs(["Tren perjalanan", "Musiman dan Lebaran", "Rincian statistik"])
    with tren_tab:
        with st.container(key="eda_controls"):
            ukuran = st.radio("Ukuran perjalanan", ["Total per bulan", "Rata-rata per hari"], horizontal=True)
            rentang = st.slider("Rentang tahun", 2006, int(s.index[-1].year), (2014, int(s.index[-1].year)))
        x = s.loc[str(rentang[0]):str(rentang[1])]
        y = x / 1000 if ukuran == "Total per bulan" else x / x.index.days_in_month
        unit = "juta perjalanan per bulan" if ukuran == "Total per bulan" else "ribu perjalanan per hari"
        fig = go.Figure(go.Scatter(x=x.index, y=y, mode="lines", name="KRL Jabodetabek", line=dict(color=BIRU, width=2)))
        if rentang[0] <= 2013:
            tandai(fig)
        else:
            fig.add_vrect(x0="2020-03-01", x1="2022-12-31", fillcolor=ABU, opacity=.09, line_width=0,
                          annotation_text="Pandemi dan PPKM", annotation_position="top left")
        fig.update_layout(**LAYOUT, height=400, yaxis_title=unit, showlegend=False)
        grafik(fig)
        st.markdown('<div class="catatan"><b>Cara membaca:</b> garis menunjukkan perjalanan KRL tiap bulan. Rata-rata per hari menghilangkan perbedaan jumlah hari, sehingga Februari dapat dibandingkan dengan bulan lain.</div>', unsafe_allow_html=True)
        with st.expander("Bandingkan total bulanan dan rata-rata harian"):
            st.image(str(ROOT / "output/figures/02_efek_hari.png"), width="stretch")
    with musim_tab:
        fitri = krl.tanggal_idul_fitri()
        st.markdown("#### Dalam setahun, kapan perjalanan lebih rendah?")
        th_ops = list(range(2014, 2020)) + [2023, 2024, 2025]
        tahun_musim = st.selectbox("Tahun yang ditampilkan", th_ops, index=len(th_ops) - 1)
        x = harian.loc[str(tahun_musim)]
        beda = (x / x.mean() - 1) * 100
        f = fitri.loc[tahun_musim]
        nama_bulan = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
        fig = go.Figure(go.Scatter(x=nama_bulan, y=beda, mode="lines+markers", line=dict(color=BIRU, width=2.5),
                                  marker=dict(size=6), name=str(tahun_musim),
                                  hovertemplate="%{x}: %{y:.1f}% dari rata-rata tahun itu<extra></extra>"))
        fig.add_hline(y=0, line_color=ABU, line_dash="dot")
        fig.add_trace(go.Scatter(x=[nama_bulan[f.month - 1]], y=[beda.iloc[f.month - 1]], mode="markers",
                                marker=dict(size=14, color=ORANYE, line=dict(color="#fff", width=2)),
                                name=id_(f"Lebaran {f:%d %b}")))
        fig.update_layout(**LAYOUT, height=340, yaxis_title="Selisih dari rata-rata (%)", yaxis_ticksuffix="%")
        grafik(fig)
        st.caption("Nol berarti sama dengan rata-rata tahun itu. Nilai negatif berarti lebih rendah. Titik berwarna menandai bulan Idul Fitri.")
        st.caption("Perubahan dihitung terhadap rata-rata harian pada tahun yang dipilih: (rasio − 1) × 100.")
        st.markdown("#### Seberapa besar penurunan pada bulan Lebaran?")
        baris = []
        for tahun, tanggal in fitri.loc[2014:int(s.index[-1].year)].items():
            if 2020 <= tahun <= 2022:
                continue
            mb = tanggal.to_period("M").to_timestamp()
            sebelum, sesudah = mb - pd.DateOffset(months=1), mb + pd.DateOffset(months=1)
            if sesudah in harian.index:
                baris.append({"tahun": str(tahun), "tanggal": id_(tanggal.strftime("%d %b")),
                              "beda": 100 * (harian[mb] / harian[[sebelum, sesudah]].mean() - 1)})
        ef = pd.DataFrame(baris)
        rata_efek = ef.beda.mean()
        fig = go.Figure(go.Bar(y=ef.tahun, x=ef.beda, orientation="h", marker_color=BIRU,
                              text=[f"{angka(v, 1)}%" for v in ef.beda], textposition="outside",
                              customdata=ef.tanggal, cliponaxis=False,
                              hovertemplate="%{y}: %{x:.1f}%<br>Idul Fitri %{customdata}<extra></extra>"))
        fig.update_layout(**LAYOUT, height=410, yaxis=dict(type="category", autorange="reversed", title="Tahun"),
                          xaxis=dict(title="Perubahan (%)", ticksuffix="%",
                                     range=[min(-14, ef.beda.min() * 1.2), 1]))
        grafik(fig)
        st.markdown(f'<div class="catatan"><b>Rata-rata {angka(rata_efek, 1)}%.</b> Perjalanan harian pada bulan Lebaran dibandingkan dengan rata-rata bulan sebelum dan sesudahnya. Tahun pandemi 2020–2022 tidak disertakan. Ini perbandingan deskriptif, bukan bukti sebab-akibat.</div>', unsafe_allow_html=True)
        with st.expander("Lihat data pembanding dan pola seluruh tahun"):
            tabel(ef.rename(columns={"tahun": "Tahun", "tanggal": "Idul Fitri", "beda": "Perubahan (%)"}).round(2), hide_index=True, width="stretch")
            st.image(str(ROOT / "output/figures/03_musiman.png"), width="stretch")
    with teknis_tab:
        st.markdown("#### Pemisahan tren, musiman, dan residual")
        st.caption("Periode 2014–2019. Tren, pola musiman, dan variasi yang belum terjelaskan ditampilkan pada panel terpisah.")
        st.image(str(ROOT / "output/figures/04_stl.png"), width="stretch")
        st.markdown("#### Apakah pola data cocok untuk model?")
        st.caption("ACF/PACF memeriksa hubungan perjalanan bulan ini dengan bulan-bulan sebelumnya. Hasilnya membantu menentukan bentuk SARIMA.")
        st.image(str(ROOT / "output/figures/05_acf_pacf.png"), width="stretch")
        from statsmodels.tsa.stattools import adfuller, kpss
        y = np.log(harian.loc["2014":"2019"])
        hasil_uji = [{"Deret": nama, "ADF p": adfuller(x, autolag="AIC")[1], "KPSS p": kpss(x, regression="c", nlags="auto")[1]}
                     for nama, x in [("Log level", y), ("Selisih pertama", y.diff().dropna())]]
        tabel(pd.DataFrame(hasil_uji).round(3), hide_index=True, width="stretch")
        st.caption("Uji ADF dan KPSS belum sepakat bahwa data cukup stabil. Model memakai perubahan dari bulan sebelumnya (d = 1); bentuk musiman dibandingkan dengan AIC pada data latih.")

# ============================================================ 4. TAHAPAN & PEMODELAN
elif hal == "Tahapan & Pemodelan":
    st.title("Pemodelan perjalanan KRL")
    st.caption("Dari penyiapan data hingga pemilihan model dan pemeriksaan ketepatan forecasting.")
    st.markdown(
        "**Mengapa memakai SARIMA dan SARIMAX?** Data berbentuk urutan bulanan, memiliki tren dan pola tahunan. "
        "SARIMA mempelajari hubungan antarbulan; SARIMAX menambahkan informasi Lebaran. "
        "Seasonal Naive menjadi pembanding sederhana: memakai rata-rata harian bulan yang sama setahun sebelumnya."
    )
    pendek = MODEL_LABEL
    tab_data, tab_model, tab_cek = st.tabs(["1. Penyiapan data", "2. Pemilihan model", "3. Pemeriksaan model"])
    with tab_data:
        langkah = [("Samakan dasar perbandingan", "Jumlah perjalanan bulanan dibagi jumlah hari agar Februari bisa dibandingkan dengan bulan lain. Skala log membantu pemodelan."),
                   ("Perubahan pola perjalanan", "Latih mulai Januari 2014. Maret 2020–Desember 2022 dianggap hilang."),
                   ("Perhitungkan Lebaran", "Model diberi informasi hari di sekitar Idul Fitri, dari 7 hari sebelum hingga 7 hari sesudahnya. Tanggalnya bergeser setiap tahun.")]
        for col, (judul, isi) in zip(st.columns(3), langkah):
            col.markdown(f'<div class="kartu langkah"><h4>{judul}</h4>{isi}</div>', unsafe_allow_html=True)
        st.markdown("#### Target yang masuk ke model")
        st.caption("Nilai harian 2014–2026. Jeda pada garis adalah periode pandemi yang dianggap hilang.")
        target = krl.target_latih(s, K0, str(s.index[-1].date()))
        fig = go.Figure(go.Scatter(x=target.index, y=np.exp(target), mode="lines", connectgaps=False,
                                  line=dict(color=BIRU, width=2), name="Rata-rata harian"))
        fig.add_vrect(x0=K0.covid_mulai, x1="2022-12-31", fillcolor=ABU, opacity=.1, line_width=0)
        fig.update_layout(**LAYOUT, height=340, showlegend=False, yaxis_title="ribu perjalanan per hari")
        grafik(fig)
        st.markdown("#### Setiap bagian data memiliki tugas berbeda")
        for col, (judul, periode, isi) in zip(st.columns(3), [
            ("Latih", "Jan 2014 – Okt 2024", "Estimasi parameter dan pemilihan orde dengan AIC."),
            ("Validasi", "Nov 2024 – Okt 2025", "Memilih model berdasarkan MAPE."),
            ("Uji", "Nov 2025 – Okt 2026", "Mengukur akurasi akhir setelah model dipilih.")]):
            col.markdown(f'<div class="kartu langkah"><h4>{judul}</h4><b>{periode}</b><br>{isi}</div>', unsafe_allow_html=True)
    with tab_model:
        st.markdown(
            '<div class="catatan"><b>Tahap pemilihan model.</b> Nilai di sini adalah MAPE validasi '
            '(November 2024–Oktober 2025). Nilai ini dipakai untuk memilih model. '
            'MAPE uji pada halaman Evaluasi berasal dari periode berikutnya, sehingga angkanya dapat berbeda.</div>',
            unsafe_allow_html=True,
        )
        st.markdown("#### Model mana yang memiliki nilai MAPE paling kecil?")
        st.caption("Perbandingan pada data validasi · November 2024–Oktober 2025. Nilai lebih kecil menunjukkan prediksi lebih akurat.")
        val = EV[EV.tahap == "validasi"].set_index("model").loc[list(krl.MODEL)]
        peringkat = val.sort_values("MAPE")
        mape_terpilih = float(val.loc[TERPILIH, "MAPE"])
        mape_naive = float(val.loc["Seasonal naive", "MAPE"])
        penurunan = (mape_naive - mape_terpilih) / mape_naive * 100
        with st.container(key="model_comparison"):
            st.markdown(
                f'<div class="model-result">'
                f'<div><span class="model-badge">MODEL TERPILIH</span>'
                f'<h3>{escape(pendek[TERPILIH])}</h3>'
                f'<p>MAPE {angka(penurunan, 1)}% lebih rendah dibanding Seasonal Naive.</p></div>'
                f'<div class="model-score"><span>MAPE validasi</span>'
                f'<strong>{angka(mape_terpilih)}<small>%</small></strong></div></div>',
                unsafe_allow_html=True,
            )
            label_model = [pendek[m].replace(" (", "<br>(") for m in peringkat.index]
            fig = go.Figure(go.Bar(
                x=peringkat.MAPE,
                y=label_model,
                orientation="h",
                width=0.46,
                marker=dict(
                    color=[BIRU if m == TERPILIH else "#B5C5D0" for m in peringkat.index],
                    line_width=0,
                    cornerradius=4,
                ),
                text=[f"<b>{angka(v)}%</b>" for v in peringkat.MAPE],
                textposition="outside",
                textfont=dict(size=13, color="#334F60"),
                cliponaxis=False,
                hovertemplate="%{y}<br>MAPE validasi: %{x:.2f}%<extra></extra>",
            ))
            fig.update_layout(
                height=310,
                margin=dict(l=12, r=65, t=16, b=48),
                font=dict(family="Arial, sans-serif", size=12, color="#536B7A"),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                showlegend=False,
                separators=",.",
                hoverlabel=dict(bgcolor="white", font_color="#24343F"),
                xaxis=dict(
                    title=dict(text="MAPE validasi (%)", font_size=11, standoff=16),
                    range=[0, peringkat.MAPE.max() * 1.18],
                    ticksuffix="%", dtick=1,
                    showgrid=True, gridcolor="#EDF1F4", zeroline=False,
                    tickfont_size=11, fixedrange=True,
                ),
                yaxis=dict(
                    autorange="reversed", showgrid=False, zeroline=False,
                    automargin=True, tickfont_size=12, fixedrange=True,
                ),
            )
            st.plotly_chart(fig, width="stretch", theme=None,
                            config={"displayModeBar": False, "responsive": True})
            st.markdown(
                '<div class="model-footnote"><span class="model-legend-dot"></span>'
                'Merah: model terpilih <span class="model-footnote-separator">·</span> '
                'Pemilihan berdasarkan MAPE validasi; data uji dipakai untuk evaluasi akhir.</div>',
                unsafe_allow_html=True,
            )
        st.markdown("#### Aktual, pemodelan, dan proyeksi")
        kontrol_model, kontrol_waktu = st.columns([2, 1])
        model_grafik = kontrol_model.selectbox(
            "Model pada grafik", list(krl.MODEL),
            index=list(krl.MODEL).index(TERPILIH), format_func=lambda m: MODEL_LABEL[m],
            key="model_grafik_pemodelan",
        )
        sejak = kontrol_waktu.selectbox("Tampilkan sejak", [2015, 2019, 2023, 2024], index=2)
        aktual = s.loc[str(sejak):]
        historis = pemodelan_historis_cache(model_grafik).loc[str(sejak):]
        proyeksi, _ = ramalan_cache(model_grafik, 14, 0.05)
        warna_aktual, warna_model, warna_proyeksi = "#5574A2", "#C4775D", "#8E81AA"
        fig = go.Figure()
        if "batas_bawah" in proyeksi:
            fig.add_trace(go.Scatter(
                x=list(proyeksi.index) + list(proyeksi.index[::-1]),
                y=list(proyeksi.batas_atas / 1000) + list(proyeksi.batas_bawah[::-1] / 1000),
                fill="toself", fillcolor="rgba(196,119,93,.13)",
                line=dict(width=0), name="Interval prediksi 95%", hoverinfo="skip",
                legendrank=4,
            ))
        for x, y, nama, warna in [
            (aktual.index, aktual / 1000, "Aktual BPS", warna_aktual),
            (historis.index, historis / 1000, "Pemodelan historis (data pelatihan)", warna_model),
        ]:
            fig.add_trace(go.Scatter(
                x=x, y=y, name=nama, mode="lines+markers", connectgaps=False,
                line=dict(color=warna, width=2.5),
                marker=dict(size=5, line=dict(color="white", width=1)),
                legendrank=1 if nama == "Aktual BPS" else 2,
                hovertemplate="%{x|%b %Y}<br>%{y:.2f} juta<extra>" + nama + "</extra>",
            ))
        fig.add_trace(go.Scatter(
            x=[s.index[-1], *proyeksi.index],
            y=[s.iloc[-1] / 1000, *(proyeksi.prediksi / 1000)],
            name="Proyeksi ke depan", mode="lines+markers",
            line=dict(color=warna_proyeksi, width=2.8, dash="dash"),
            marker=dict(size=5, line=dict(color="white", width=1)), legendrank=3,
            hovertemplate="%{x|%b %Y}<br>%{y:.2f} juta<extra>Proyeksi ke depan</extra>",
        ))
        batas_proyeksi = s.index[-1] + pd.Timedelta(days=15)
        fig.add_vline(x=batas_proyeksi, line_dash="dash", line_color="#BAC8D5", line_width=1)
        fig.add_annotation(x=batas_proyeksi, y=1.06, yref="paper", text="Mulai proyeksi",
                           showarrow=False, font=dict(size=11, color="#7C8C9C"), xanchor="left")
        fig.update_layout(
            height=440, margin=dict(l=16, r=24, t=40, b=85),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Arial, sans-serif", size=12, color="#62778C"),
            separators=",.", hovermode="x unified",
            legend=dict(orientation="h", x=0, y=-.22, font_size=11),
            xaxis=dict(showgrid=False, zeroline=False, dtick="M6", tickformat="%b %Y"),
            yaxis=dict(title="Juta perjalanan per bulan", gridcolor="#E4EAF0", zeroline=False),
        )
        st.plotly_chart(fig, width="stretch", theme=None,
                        config={"displayModeBar": False, "responsive": True})
        st.caption(
            "Biru: aktual BPS. Jingga: pemodelan historis. Ungu putus-putus: proyeksi November 2026–Desember 2027. "
            "Area berwarna menunjukkan interval prediksi 95% jika tersedia."
        )
        st.caption(
            "Pemodelan historis merupakan prediksi satu langkah dengan parameter yang diestimasi dari seluruh data historis, "
            "sehingga kedekatannya dengan aktual bukan ukuran akurasi data baru. "
            "Untuk Seasonal Naive, prediksi memakai rata-rata harian bulan yang sama tahun sebelumnya. "
            "Akurasi pada data yang tidak dipakai melatih model dapat dilihat di halaman Evaluasi."
        )
        with st.expander("Orde model dan tabel hasil validasi"):
            g = st.selectbox("Model untuk rincian AIC", list(P["grid"]), format_func=lambda m: pendek[m])
            tabel(pd.DataFrame(P["grid"][g])[["order", "seasonal", "AIC", "BIC"]], hide_index=True, width="stretch")
            st.caption("Orde dipilih dari AIC data latih. AIC tidak dibandingkan lintas model yang memakai observasi berbeda.")
            tabel(val[["MAPE", "MAE", "RMSE", "Bias"]].rename(index=pendek).round(3), width="stretch")
    with tab_cek:
        st.markdown("#### Apakah masih ada pola yang terlewat?")
        dg = P["diagnostik"]
        st.markdown('<div class="catatan"><b>Pola berulang pada sisa kesalahan prediksi tidak terdeteksi oleh uji Ljung-Box.</b> Namun, ada selisih yang ekstrem (uji Jarque-Bera). Karena itu, rentang prediksi tetap perlu digunakan dengan hati-hati.</div>', unsafe_allow_html=True)
        st.image(str(ROOT / "output/figures/09_residual.png"), width="stretch",
                 caption="Residual model, hubungan antarresidual, dan distribusi selisih.")
        c = st.columns(3)
        c[0].metric("Ljung-Box, lag 12", angka(dg["ljung_box_p12"], 3), "p-value", delta_color="off")
        c[1].metric("Ljung-Box, lag 24", angka(dg["ljung_box_p24"], 3), "p-value", delta_color="off")
        c[2].metric("Jarque-Bera", angka(dg["jarque_bera_p"], 4), "p-value", delta_color="off")
        st.markdown("#### Seberapa peka hasil terhadap keputusan analis?")
        sens = pd.DataFrame(P["sensitivitas"]).set_index("skenario")
        skenario = st.selectbox("Skenario sensitivitas", list(sens.index))
        nilai = sens.loc[skenario]
        c = st.columns(2)
        c[0].metric("MAPE validasi", f"{angka(nilai.MAPE_validasi)}%", delta_color="off")
        c[1].metric("MAPE uji", f"{angka(nilai.MAPE_uji)}%", delta_color="off")
        st.caption("Perbandingan ini menjelaskan ketahanan hasil terhadap keputusan analisis. Model tidak dipilih berdasarkan selisih data uji.")
        with st.expander("Tabel seluruh skenario dan koefisien model"):
            tabel(sens.round(3), width="stretch")
            tabel(pd.DataFrame(P["koefisien_terpilih"]).T.round(4), width="stretch")

# ============================================================ 5. EVALUASI
elif hal == "Evaluasi Model":
    st.title("Seberapa dekat prediksi dengan aktual?")
    st.caption(f"Model yang dievaluasi: {MODEL_LABEL[TERPILIH]}. Periode uji: November 2025–Oktober 2026.")
    nilai_validasi = float(EV[(EV.tahap == "validasi") & (EV.model == TERPILIH)].iloc[0].MAPE)
    with st.container(key="evaluation_story"):
        st.markdown("#### Mengapa ada dua nilai MAPE?")
        kiri, kanan = st.columns(2)
        kiri.metric("1. MAPE validasi · memilih model", f"{angka(nilai_validasi)}%",
                    "Nov 2024–Okt 2025", delta_color="off")
        kanan.metric("2. MAPE uji · menilai hasil akhir", f"{angka(uji_terpilih.MAPE)}%",
                     "Nov 2025–Okt 2026", delta_color="off")
        st.markdown(
            "**Keduanya mengukur rata-rata besar selisih prediksi dalam persen, tetapi pada periode berbeda.** "
            "Setelah model dipilih dari validasi, model dilatih ulang sampai Oktober 2025 untuk memprediksi 12 bulan berikutnya. "
            "Karena data pelatihan dan bulan yang diprediksi berubah, nilai MAPE juga dapat berubah. "
            "**Untuk hasil akhir proyek, gunakan MAPE data uji. Nilai lebih kecil berarti prediksi lebih dekat ke aktual.**"
        )
    st.markdown("#### 1. Hasil utama pada data uji")
    c = st.columns(3)
    c[0].metric("Rata-rata selisih (%) · MAPE", f"{angka(uji_terpilih.MAPE)}%")
    c[1].metric("Rata-rata selisih jumlah · MAE", f"{angka(uji_terpilih.MAE / 1000)} juta", "perjalanan per bulan", delta_color="off")
    c[2].metric("MAPE pembanding · Seasonal Naive", f"{angka(uji_naive.MAPE)}%")
    st.caption("MAPE memakai besar selisih tanpa tanda positif/negatif. MAE menyatakan besar selisih yang sama dalam jumlah perjalanan. Keduanya semakin baik jika lebih kecil.")
    st.markdown("#### 2. Bandingkan prediksi dengan aktual")
    pembanding_uji = st.selectbox("Tambahkan model pembanding", [m for m in krl.MODEL if m != TERPILIH],
                                 index=0, format_func=lambda m: MODEL_LABEL[m], key="pembanding_uji")
    tampil_int = st.toggle("Tampilkan rentang prediksi 95% model terpilih", value=True)
    uji = {r["model"]: r for r in P["ramalan"]["uji"]}
    r = uji[TERPILIH]
    x = pd.to_datetime(r["bulan"])
    aktual_uji = s.loc[x]
    fig = go.Figure()
    if tampil_int and r["bawah"] is not None:
        fig.add_trace(go.Scatter(
            x=list(x) + list(x[::-1]),
            y=list(np.asarray(r["atas"]) / 1000) + list(np.asarray(r["bawah"])[::-1] / 1000),
            fill="toself", fillcolor="rgba(181,31,53,.10)", line=dict(width=0),
            name="Rentang prediksi 95%", hoverinfo="skip", legendrank=4,
        ))
    fig.add_trace(go.Scatter(x=x, y=aktual_uji / 1000, name="Aktual BPS",
                             line=dict(color="#5574A2", width=3), mode="lines+markers", legendrank=1))
    for m in [TERPILIH, pembanding_uji]:
        rr = uji[m]
        fig.add_trace(go.Scatter(
            x=pd.to_datetime(rr["bulan"]), y=np.asarray(rr["prediksi"]) / 1000,
            name="Prediksi model terpilih" if m == TERPILIH else MODEL_LABEL[m],
            line=dict(color=BIRU if m == TERPILIH else "#8C9AA4", width=2.4,
                      dash="solid" if m == TERPILIH else "dash"),
            mode="lines+markers", legendrank=2 if m == TERPILIH else 3,
        ))
    fig.update_layout(**LAYOUT, height=400, yaxis_title="Juta perjalanan per bulan")
    grafik(fig)
    st.caption("Semua garis prediksi dibuat tanpa memakai aktual pada periode uji. Garis yang lebih dekat ke aktual memiliki selisih lebih kecil. Area berwarna adalah rentang prediksi model terpilih.")
    pred = np.asarray(r["prediksi"])
    selisih_persen = (pred / aktual_uji.to_numpy() - 1) * 100
    per_bulan = pd.DataFrame({
        "Bulan": x.strftime("%b %Y").map(id_),
        "Aktual (juta)": aktual_uji.to_numpy() / 1000,
        "Prediksi (juta)": pred / 1000,
        "Selisih (juta)": (pred - aktual_uji.to_numpy()) / 1000,
        "Selisih (%)": selisih_persen,
    })
    terbesar = int(np.argmax(np.abs(selisih_persen)))
    st.markdown("#### 3. Pada bulan mana prediksi paling berbeda?")
    fig = go.Figure(go.Bar(
        x=per_bulan.Bulan, y=selisih_persen,
        marker_color=["#C4775D" if v > 0 else "#5574A2" for v in selisih_persen],
        text=[f"{angka(v, 1)}%" for v in selisih_persen], textposition="outside",
    ))
    fig.add_hline(y=0, line_color="#A5B4BF", line_width=1)
    fig.update_layout(**LAYOUT, height=310, yaxis_title="(Prediksi − aktual) ÷ aktual (%)")
    grafik(fig)
    st.caption("Di atas nol: prediksi terlalu tinggi. Di bawah nol: prediksi terlalu rendah. Semakin dekat ke nol semakin baik. MAPE adalah rata-rata besar selisih ini setelah tanda negatif diabaikan.")
    st.markdown(
        f'<div class="catatan"><b>Selisih persentase terbesar: {per_bulan.Bulan.iloc[terbesar]} '
        f'({angka(selisih_persen[terbesar])}%).</b> Model terpilih memiliki MAPE uji '
        f'{angka(uji_terpilih.MAPE)}%, dibandingkan {angka(uji_naive.MAPE)}% pada Seasonal Naive. '
        'Ini hasil pada satu periode uji, sehingga belum menjamin kinerja yang sama untuk semua periode mendatang.</div>',
        unsafe_allow_html=True,
    )
    with st.expander("Lihat angka aktual dan prediksi setiap bulan"):
        tabel(per_bulan, width="stretch")
    with st.expander("Bandingkan empat model pada periode uji yang sama"):
        tb = EV[EV.tahap == "uji"].set_index("model").loc[list(krl.MODEL), ["MAPE", "MAE", "RMSE", "Bias", "cakupan_interval"]]
        tabel(tb, width="stretch")
        st.caption("MAE, RMSE, dan Bias pada tabel memakai ribu perjalanan. Tanda kosong berarti interval tidak disediakan untuk model tersebut.")
    with st.expander("Ukuran tambahan: RMSE, Bias, dan rentang prediksi"):
        st.markdown(
            f"- **RMSE: {angka(uji_terpilih.RMSE / 1000)} juta perjalanan.** Memberi bobot lebih besar pada selisih yang besar. "
            "SARIMA dengan data pandemi dianggap kosong memiliki RMSE lebih rendah; model terpilih unggul pada MAPE dan MAE.\n"
            f"- **Bias: {angka(uji_terpilih.Bias / 1000)} juta perjalanan.** Rata-rata prediksi dikurangi aktual; "
            "nilai negatif berarti prediksi cenderung lebih rendah.\n"
            f"- **Aktual di dalam rentang prediksi 95%: {angka(uji_terpilih.cakupan_interval * 100, 0)}%.** "
            "Cakupan pada 12 bulan ini tidak menjamin rentang akan selalu sesuai pada periode berikutnya."
        )

# ============================================================ 6. RAMALAN INTERAKTIF
elif hal == "Forecasting Interaktif":
    st.title("Forecasting penumpang")
    st.caption("Atur model, jumlah bulan, dan interval prediksi. Model menggunakan data sampai Oktober 2026.")
    c1, c2, c3 = st.columns([2, 1, 1])
    model = c1.selectbox("Model", list(krl.MODEL), index=list(krl.MODEL).index(TERPILIH), format_func=lambda m: MODEL_LABEL[m])
    h = c2.slider("Horizon (bulan)", 1, 24, 14)
    tingkat = c3.select_slider("Interval prediksi", [80, 90, 95, 99], value=95)
    tab, info = ramalan_cache(model, h, 1 - tingkat / 100)

    sama = (model == TERPILIH and h == len(ram) and tingkat == 95 and np.allclose(tab.prediksi.round(1), ram.prediksi, atol=0.11))
    if sama:
        st.caption("Hasil sesuai dengan analisis utama. Interval menunjukkan rentang ketidakpastian forecasting.")
    elif model == TERPILIH and h == len(ram) and tingkat == 95:
        st.error("Hasil analisis perlu diperbarui. Hubungi pengelola dashboard.")

    tampil_sejak = st.slider("Tampilkan data sejak", 2006, 2025, 2019)
    fig = go.Figure()
    hist = s.loc[str(tampil_sejak):]
    fig.add_trace(go.Scatter(x=hist.index, y=hist / 1000, name="Aktual BPS", line=dict(color=GELAP, width=1.8)))
    hasil_uji = next(r for r in P["ramalan"]["uji"] if r["model"] == model)
    bulan_uji = pd.to_datetime(hasil_uji["bulan"])
    prediksi_uji = pd.Series(hasil_uji["prediksi"], index=bulan_uji)
    tampil_uji = prediksi_uji.loc[str(tampil_sejak):]
    fig.add_trace(go.Scatter(
        x=tampil_uji.index, y=tampil_uji / 1000,
        name="Prediksi pada data uji", mode="lines+markers",
        line=dict(color="#287FA3", width=2.6, dash="dash"),
        marker=dict(size=5),
        hovertemplate="%{x|%b %Y}<br>Prediksi uji: %{y:.2f} juta<extra></extra>",
    ))
    if "batas_bawah" in tab:
        fig.add_trace(go.Scatter(x=list(tab.index) + list(tab.index[::-1]), y=list(tab.batas_atas / 1000) + list(tab.batas_bawah[::-1] / 1000),
                                 fill="toself", fillcolor="rgba(181,31,53,.15)", line=dict(width=0), name=f"interval {tingkat}%", hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=tab.index, y=tab.prediksi / 1000, name="Forecasting ke depan", line=dict(color=WARNA_MODEL[model], width=2.4), mode="lines+markers"))
    fitri = krl.tanggal_idul_fitri()
    for t, d in fitri.items():
        if tab.index[0] <= d <= tab.index[-1] + pd.offsets.MonthEnd(0):
            fig.add_vline(x=d, line_dash="dot", line_color=MERAH)
            fig.add_annotation(x=d, y=1, yref="paper", text=id_(f"Idul Fitri {d:%d %b %Y}"), showarrow=False, yanchor="top", font=dict(color=MERAH, size=11))
    fig.update_layout(**LAYOUT, height=440, yaxis_title="juta perjalanan")
    grafik(fig)

    aktual_uji = s.reindex(bulan_uji)
    selisih_uji = prediksi_uji - aktual_uji
    mape_uji = (selisih_uji.abs() / aktual_uji).mean() * 100
    bulan_selisih_terbesar = (selisih_uji.abs() / aktual_uji).idxmax()
    st.caption(
        "Garis biru putus-putus: prediksi November 2025–Oktober 2026 dari model yang dilatih "
        "sampai Oktober 2025, dibandingkan dengan aktual BPS. "
        "Garis forecasting ke depan belum dapat dinilai karena data aktualnya belum tersedia."
    )
    c_uji = st.columns(3)
    c_uji[0].metric("MAPE data uji", f"{angka(mape_uji)}%")
    c_uji[1].metric("Rata-rata selisih absolut", f"{angka(selisih_uji.abs().mean() / 1000, 2)} juta")
    c_uji[2].metric("Selisih persentase terbesar", id_(f"{bulan_selisih_terbesar:%B %Y}"),
                    f"{angka((selisih_uji.abs() / aktual_uji).max() * 100)}%", delta_color="off")
    with st.expander("Bandingkan prediksi dengan aktual per bulan"):
        cek_uji = pd.DataFrame({
            "Aktual (juta)": aktual_uji / 1000,
            "Prediksi (juta)": prediksi_uji / 1000,
            "Selisih (juta)": selisih_uji / 1000,
            "Selisih absolut (%)": selisih_uji.abs() / aktual_uji * 100,
        })
        cek_uji.index = cek_uji.index.strftime("%b %Y").map(id_)
        cek_uji.index.name = "Bulan"
        tabel(cek_uji, width="stretch")

    out = tab.copy()
    out["rata2_per_hari_ribu"] = out.prediksi / out.index.days_in_month
    out["jendela_lebaran"] = krl.fitur_lebaran(out.index).values
    a, b = st.tabs(["Tabel forecasting bulanan", "Ringkasan tahunan"])
    with a:
        t2 = (out / [1000 if c in ("prediksi", "batas_bawah", "batas_atas") else 1 for c in out.columns]).round(2)
        t2.index = t2.index.strftime("%b %Y").map(id_)
        t2 = t2.rename(columns={"prediksi": "forecasting (juta)", "batas_bawah": "batas bawah (juta)", "batas_atas": "batas atas (juta)"})
        tabel(t2, width="stretch", height=420)
        st.download_button("Unduh forecasting (CSV)", out.to_csv(index_label="bulan").encode("utf-8"), "ramalan_krl.csv", "text/csv")
    with b:
        st.markdown("#### Ringkasan")
        th = pd.concat([s, out.prediksi]).groupby(lambda t: t.year).agg(["sum", "count"])
        th = th[th["count"] == 12].loc[2023:]
        th["total (juta)"] = th["sum"] / 1000
        th["sumber"] = ["aktual" if y < s.index[-1].year else ("aktual + forecasting" if y == s.index[-1].year else "forecasting") for y in th.index]
        tabel(th[["total (juta)", "sumber"]].round(1), width="stretch")
        puncak = out.rata2_per_hari_ribu.idxmax()
        st.metric("Rata-rata harian tertinggi", f"{angka(out.rata2_per_hari_ribu.max(), 0)} rb/hari", id_(f"{puncak:%B %Y}"), delta_color="off")
        if info.get("koef_lebaran") is not None:
            st.caption(f"Orde {info['order']}{info['seasonal']}[12] · AIC {angka(info['aic'], 1)} · koef. Lebaran {angka(info['koef_lebaran'], 3)}")
        st.markdown('<div class="catatan">Untuk kapasitas, gunakan <b>batas atas</b>; untuk proyeksi pendapatan konservatif, <b>batas bawah</b>. '
                    'Interval melebar seiring horizon.</div>', unsafe_allow_html=True)

# ============================================================ PETA & CARI RUTE
elif hal == "Peta & Cari Rute":
    st.title("Peta dan rute KRL")
    st.caption("Peta dan rute memakai data stasiun OpenStreetMap. Waktu tempuh dan tarif adalah perkiraan, bukan jadwal resmi. "
               "Bagian bawah menghubungkan tanggal perjalanan dengan hasil peforecasting.")
    jar = muat_jaringan_cache()
    nama_st = sorted(s_["nama"] for s_ in jar["stasiun"])
    pos = {s_["nama"]: (s_["lat"], s_["lon"]) for s_ in jar["stasiun"]}
    c1, c2, c3, c4 = st.columns([2, 2, 1.3, 1])
    asal = c1.selectbox("Stasiun asal", nama_st, index=nama_st.index("Bogor"))
    tujuan = c2.selectbox("Stasiun tujuan", nama_st, index=nama_st.index("Tanah Abang"))
    tgl = c3.date_input("Tanggal perjalanan", value=pd.Timestamp("2026-12-07").date(), min_value=pd.Timestamp("2026-11-01").date(),
                        max_value=pd.Timestamp("2027-12-31").date())
    jam = c4.time_input("Jam berangkat", value=pd.Timestamp("2026-12-07 07:00").time(), step=300)
    with st.expander("Asumsi waktu tempuh (bisa diubah)"):
        a1, a2, a3 = st.columns(3)
        kec = a1.slider("Kecepatan rata-rata saat berjalan (km/jam)", 30, 70, 45)
        henti = a2.slider("Waktu berhenti per stasiun (menit)", 0.5, 3.0, 1.0, 0.5)
        transit = a3.slider("Waktu pindah kereta di stasiun transit (menit)", 3, 30, 10)
        st.caption("Dengan asumsi bawaan, Jakarta Kota ke Bogor (53 km, 23 ruas) sekitar 94 menit.")

    rute = krl.cari_rute(jar, asal, tujuan, kec, henti, transit) if asal != tujuan else None
    kiri, kanan = st.columns([3, 2])
    with kiri:
        peta_leaflet(jar, route={**rute, "asal": asal, "tujuan": tujuan} if rute else None, height=580)
        st.markdown("Jaringan: [OpenStreetMap](https://www.openstreetmap.org/copyright). Garis lintas digambar secara skematik.")
    with kanan:
        if asal == tujuan:
            st.info("Pilih stasiun asal dan tujuan yang berbeda.")
        elif not rute:
            st.error("Rute tidak ditemukan.")
        else:
            berangkat = pd.Timestamp.combine(tgl, jam)
            tiba = berangkat + pd.Timedelta(minutes=rute["menit"])
            m1, m2 = st.columns(2)
            m1.metric("Perkiraan waktu tempuh", f"{int(rute['menit'] // 60)} j {int(round(rute['menit'] % 60))} mnt" if rute["menit"] >= 60
                      else f"{int(round(rute['menit']))} mnt")
            m2.metric("Perkiraan tiba", f"{tiba:%H:%M}", f"berangkat {berangkat:%H:%M}", delta_color="off")
            m3, m4 = st.columns(2)
            m3.metric("Perkiraan tarif", f"Rp{rute['tarif']:,}".replace(",", "."), f"{angka(rute['km'], 1)} km", delta_color="off")
            m4.metric("Stasiun / transit", f"{rute['jumlah_stasiun']} / {len(rute['transit'])}", delta_color="off")
            st.markdown("#### Langkah perjalanan")
            for i, r in enumerate(rute["ruas"], 1):
                warna = jar["lin"][r["lin"]]["warna"]
                st.markdown(f'<div class="kartu" style="border-left:6px solid {warna};margin-bottom:8px"><b>{i}. Lin {r["lin"]}</b><br>'
                            f'{r["stasiun"][0]} ke {r["stasiun"][-1]} · {len(r["stasiun"]) - 1} stasiun<br>'
                            f'<span style="opacity:.75;font-size:.88rem">{" · ".join(r["stasiun"])}</span></div>', unsafe_allow_html=True)
                if i < len(rute["ruas"]):
                    st.markdown(f"Pindah kereta di **{r['stasiun'][-1]}** (asumsi {transit} menit)")
            st.caption("Tarif: Rp3.000 untuk 25 km pertama + Rp1.000 per 10 km berikutnya; jarak = garis lurus antarstasiun (rel sebenarnya ±2% lebih panjang).")

    st.divider()
    st.markdown("### Hubungan dengan hasil peforecasting")
    bulan = pd.Timestamp(tgl).to_period("M").to_timestamp()
    harian_all = pd.concat([harian, ram.prediksi / ram.index.days_in_month])
    if bulan in harian_all.index:
        nilai = harian_all[bulan]
        sumber = "aktual BPS" if bulan <= s.index[-1] else "forecasting model"
        rata12 = harian.iloc[-12:].mean()
        f = krl.di_jendela_lebaran(tgl, K0.lebaran_sebelum, K0.lebaran_sesudah)
        k1, k2, k3 = st.columns(3)
        k1.metric(id_(f"Rata-rata penumpang per hari, {bulan:%B %Y}"), f"{angka(nilai, 0)} rb", sumber, delta_color="off")
        k2.metric("Dibanding rata-rata 12 bulan terakhir", f"{100 * (nilai / rata12 - 1):+.1f}%".replace(".", ","),
                  f"rata-rata {angka(rata12, 0)} rb/hari", delta_color="off")
        k3.metric("Periode sekitar Lebaran", "Ya" if f is not None else "Tidak", id_(f"Idul Fitri {f:%d %b %Y}") if f is not None else "di luar H-7 sampai H+7",
                  delta_color="off")
        gb = harian_all.loc["2025-01":]
        fig = go.Figure(go.Bar(x=gb.index, y=gb.values, marker_color=[ORANYE if t == bulan else (BIRU if t > s.index[-1] else ABU) for t in gb.index],
                               hovertemplate="%{x|%b %Y}: %{y:.0f} rb/hari<extra></extra>"))
        if bulan > s.index[-1]:
            b = ram.loc[bulan]
            dh = bulan.days_in_month
            fig.add_trace(go.Scatter(x=[bulan, bulan], y=[b.bawah / dh, b.atas / dh], mode="lines", line=dict(color=MERAH, width=3),
                                     name="interval 95%", hoverinfo="skip"))
        fig.update_layout(**LAYOUT, height=300, yaxis_title="ribu perjalanan per hari", showlegend=False,
                          title="Rata-rata penumpang per hari: aktual, forecasting, dan bulan perjalanan")
        grafik(fig)
        if f is not None:
            st.markdown(f'<div class="peringatan">Tanggal perjalanan berada di periode sekitar Lebaran (Idul Fitri ' + id_(f'{f:%d %B %Y}') + f'). Model menunjukkan '
                        'perjalanan komuter di periode ini cenderung lebih sepi, tetapi pola mudik dan jadwal khusus bisa berbeda.</div>', unsafe_allow_html=True)
    st.markdown('<div class="catatan"><b>Batas penggunaan:</b> forecasting berlaku untuk <b>seluruh jaringan KRL per bulan</b>. Data BPS tidak memuat '
                'penumpang per stasiun, per rute, atau per jam, sehingga dashboard <b>tidak</b> meramalkan kepadatan rute atau jam tertentu. '
                'Jam berangkat hanya dipakai untuk menghitung perkiraan jam tiba.</div>', unsafe_allow_html=True)

# ============================================================ 7. EKSPERIMEN
elif hal == "Eksperimen Sensitivitas":
    st.title("Analisis sensitivitas")
    st.caption("Coba ubah awal data, penanganan pandemi, atau periode pengaruh Lebaran. Bandingkan hasilnya dengan pengaturan utama; nilai MAPE lebih kecil berarti selisih prediksi lebih kecil. Bentuk SARIMA tetap sama.")
    c1, c2, c3 = st.columns(3)
    awal = c1.select_slider("Data latih mulai", [f"{t}-01-01" for t in range(2006, 2020)], value=K0.awal_latih,
                            format_func=lambda x: x[:4])
    covid = c2.radio("Masa pandemi", ["hilang", "biarkan"], format_func=lambda x: {"hilang": "tidak digunakan saat melatih model", "biarkan": "tetap digunakan saat melatih model"}[x],
                     horizontal=True)
    akhir_covid = c3.select_slider("Akhir data yang dianggap terdampak pandemi", [f"{t}-{b:02d}-01" for t in (2021, 2022, 2023) for b in (6, 12)], value=K0.covid_selesai,
                                   format_func=lambda x: id_(pd.Timestamp(x).strftime("%b %Y")), disabled=(covid == "biarkan"))
    c4, c5 = st.columns([1, 2])
    pakai = c4.toggle("Pakai variabel Lebaran", value=True)
    jendela = c5.slider("Pengaruh Lebaran: hari sebelum dan sesudah Idul Fitri", 0, 14, (K0.lebaran_sebelum, K0.lebaran_sesudah), disabled=not pakai)

    hasil, garis, info = eksperimen_cache(awal, akhir_covid, covid, jendela[0], jendela[1], pakai)
    utama, _, _ = eksperimen_cache(K0.awal_latih, K0.covid_selesai, "hilang", K0.lebaran_sebelum, K0.lebaran_sesudah, True)
    c = st.columns(4 if pakai else 3)
    c[0].metric("MAPE validasi", f"{angka(hasil['validasi']['MAPE'])}%", f"{angka(hasil['validasi']['MAPE'] - utama['validasi']['MAPE'])} vs utama",
                delta_color="inverse")
    c[1].metric("MAPE uji", f"{angka(hasil['uji']['MAPE'])}%", f"{angka(hasil['uji']['MAPE'] - utama['uji']['MAPE'])} vs utama", delta_color="inverse")
    c[2].metric("Seasonal naive (uji)", f"{angka(uji_naive.MAPE)}%", delta_color="off")
    if pakai:
        c[3].metric("Arah pengaruh Lebaran", angka(info["koef_lebaran"], 3), f"p = {info['p_lebaran']:.1e}", delta_color="off")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=s.loc["2023":].index, y=s.loc["2023":] / 1000, name="aktual", line=dict(color=GELAP, width=2)))
    for tahap, w in [("validasi", ORANYE), ("uji", BIRU)]:
        g = garis[tahap]
        fig.add_trace(go.Scatter(x=g.index, y=g.prediksi / 1000, name=f"forecasting {tahap}", line=dict(color=w, width=2.2)))
    fig.update_layout(**LAYOUT, height=400, yaxis_title="juta perjalanan")
    grafik(fig)
    st.markdown('<div class="peringatan"><b>Hati-hati:</b> jangan memilih pengaturan berdasarkan MAPE uji terbaik. Itu memakai data uji untuk memilih '
                '(kebocoran data), sehingga akurasi uji tidak lagi jujur. Halaman tambahan ini mengecek apakah kesimpulan banyak berubah saat asumsi analisis diubah.</div>',
                unsafe_allow_html=True)

# ============================================================ 8. KESIMPULAN
elif hal == "Kesimpulan & Rekomendasi":
    st.title("Kesimpulan dan rekomendasi")
    st.caption("Temuan analisis, pertimbangan penggunaan forecasting, dan batas data yang tersedia.")
    a, b, c = st.columns(3)
    a.markdown('<div class="kartu"><h4>Pola perjalanan</h4>Tren meningkat dengan dua perubahan besar: reformasi tiket dan tarif <b>Juli 2013</b> dan '
               '<b>pandemi 2020–2022</b>. Pola bulanan berubah; perjalanan cenderung menurun pada bulan <b>Idul Fitri yang bergeser</b> (sekitar −7%).</div>',
               unsafe_allow_html=True)
    b.markdown(f'<div class="kartu"><h4>Kinerja model</h4><b>{MODEL_LABEL[TERPILIH]}</b> memiliki MAPE terendah pada validasi dan uji: '
               f'<b>{angka(uji_terpilih.MAPE)}%</b> pada data uji, dibandingkan Seasonal Naive {angka(uji_naive.MAPE)}%.</div>',
               unsafe_allow_html=True)
    c.markdown(f'<div class="kartu"><h4>Proyeksi penumpang</h4>Estimasi 2026 sekitar <b>{angka(R["total_tahunan_juta"]["2026"], 1)} juta</b>, '
               f'2027 sekitar <b>{angka(R["total_tahunan_juta"]["2027"], 1)} juta</b> perjalanan, dengan penurunan sementara <b>Maret 2027</b> (Lebaran).</div>',
               unsafe_allow_html=True)
    st.markdown("")
    st.markdown("#### Rekomendasi")
    st.markdown("""
| Untuk | Rekomendasi | Dasar |
|---|---|---|
| Perencanaan kapasitas | Gunakan **batas atas interval** untuk bulan dengan rata-rata harian tertinggi | Kekurangan kapasitas lebih mahal daripada kelebihan |
| Lebaran 2027 | Siapkan penyesuaian operasional sekitar **Maret 2027** | Koefisien Lebaran signifikan dan konsisten |
| Pemantauan | Bandingkan realisasi dengan interval; jika keluar interval 2 bulan berturut-turut, latih ulang model | Deteksi dini perubahan pola |
| Analisis lanjutan | Kumpulkan data per stasiun dan per jam | Keputusan harian butuh resolusi lebih tinggi |
""")
    a, b = st.columns(2)
    with a:
        st.markdown("#### Keterbatasan dan pengembangan")
        st.markdown("""
| Keterbatasan | Pengembangan |
|---|---|
| Data bulanan agregat | Data harian per stasiun (KAI Commuter) |
| Tanpa variabel kebijakan selain Lebaran | Intervensi tarif/jalur, jumlah perjalanan kereta |
| Pandemi dianggap hilang | Model yang membedakan pola sebelum dan sesudah pandemi |
| Satu titik awal validasi dan uji | Ulangi pengujian pada beberapa periode (*rolling-origin*) |
| Sisa kesalahan prediksi memiliki nilai ekstrem | Uji rentang prediksi dengan pengambilan sampel ulang (*bootstrap*) |
| Data dapat direvisi BPS | Ambil ulang sebelum dipakai |
""")
    with b:
        st.markdown("#### Penalaran statistik · Critical Thinking dan Statistical Reasoning")
        st.markdown("""
| Prinsip | Penerapan |
|---|---|
| Pahami yang diukur | Perjalanan, bukan orang unik |
| Bandingkan adil | Rata-rata per hari |
| Perubahan pola perjalanan | Mulai 2014; pandemi = data hilang |
| Kalender bergeser | Variabel Lebaran |
| Hindari kebocoran | Latih ke validasi ke uji sekali |
| Ukur ketidakpastian | Interval prediksi & cakupan |
| Cek asumsi | Ljung-Box, Jarque-Bera |
| Pembanding minimal | Seasonal naive |
| Asosiasi ≠ sebab | Penurunan bertepatan dengan periode libur, bukan bukti satu penyebab tunggal |
""")
    st.markdown("#### Sumber")
    st.markdown(f"""
- BPS, [Jumlah Penumpang Kereta Api (Ribu Orang)]({meta[0]['url']}), diakses {meta[0]['diakses']}.
- JPNN (2013), [e-Ticketing dan Tarif Progresif Diberlakukan](https://m.jpnn.com/news/e-ticketing-dan-tarif-progresif-diberlakukan).
- Setkab RI (30 Des 2022), [Presiden Jokowi Umumkan Pencabutan Kebijakan PPKM](https://setkab.go.id/presiden-jokowi-umumkan-pencabutan-kebijakan-ppkm/).
- Kalender perhitungan: [Python holidays untuk Indonesia](https://holidays.readthedocs.io/en/latest/auto_gen_docs/indonesia/).
- Jaringan, stasiun, dan peta dasar: [OpenStreetMap contributors](https://www.openstreetmap.org/copyright).
""")
    st.caption("Forecasting mengikuti pola historis. Perubahan layanan, kebijakan, dan gangguan perjalanan dapat mengubah realisasi.")

if hal in ["Eksplorasi Data", "Tahapan & Pemodelan", "Forecasting Interaktif", "Eksperimen Sensitivitas"]:
    with st.expander("Arti istilah yang dipakai pada halaman ini"):
        st.markdown("""
| Istilah | Arti sederhana |
|---|---|
| Aktual | Angka perjalanan yang sudah tercatat oleh BPS |
| Prediksi / forecasting / proyeksi | Perkiraan model; belum tentu sama dengan aktual |
| Data latih | Data untuk menghitung parameter model |
| Validasi | Periode pembanding untuk memilih model |
| Data uji | Periode terpisah untuk menilai hasil model setelah dipilih |
| MAPE | Rata-rata besar selisih prediksi terhadap aktual, dalam persen; semakin kecil semakin baik |
| Interval prediksi 95% | Rentang prediksi berdasarkan asumsi model; bukan jaminan aktual pasti masuk rentang |
| Residual | Sisa kesalahan prediksi pada data yang digunakan dalam pemodelan |
| Orde dan AIC | Orde menentukan bentuk SARIMA; AIC membantu memilih bentuk pada data latih yang sama |
| Koefisien Lebaran | Nilai yang menggambarkan arah hubungan periode Lebaran dengan perjalanan; negatif berarti cenderung turun |
""")

if hal in ALUR_ANALISIS:
    urutan = ALUR_ANALISIS.index(hal)
    if urutan + 1 < len(ALUR_ANALISIS):
        berikut = ALUR_ANALISIS[urutan + 1]
        st.button(f"Lanjut: {label_halaman[berikut]}", on_click=buka_halaman, args=(berikut,), key="lanjut_analisis")
elif hal in ["Eksperimen Sensitivitas", "Peta & Cari Rute"]:
    st.button("Lanjut ke kesimpulan analisis", on_click=buka_halaman,
              args=("Kesimpulan & Rekomendasi",), key="kembali_alur")

st.markdown(f'<div class="app-footer"><b>Lintas KRL</b> · Analisis perjalanan Jabodetabek<br><a href="{meta[0]["url"]}" target="_blank" rel="noopener">Data BPS</a> · <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> · <a href="https://holidays.readthedocs.io/en/latest/" target="_blank" rel="noopener">Kalender holidays</a><br>'
            'Angka menunjukkan jumlah perjalanan. Forecasting per bulan berlaku untuk seluruh jaringan.</div>', unsafe_allow_html=True)
