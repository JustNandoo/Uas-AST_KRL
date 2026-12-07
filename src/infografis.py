"""Grafik untuk infografis 1 halaman (dipanggil dari notebook 03, bagian 21).

Semua grafik dibuat dengan matplotlib dari data dan hasil model proyek ini, lalu disimpan ke
output/figures/info_*.png. Infografis hanya menempelkan file PNG tersebut, sehingga setiap
grafik di infografis bisa ditelusuri ke sel notebook yang membuatnya.

Ukuran figur dinyatakan dalam piksel tampilan (100 px = 1 inci); file disimpan 2x lebih tajam.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import ConnectionPatch, Rectangle

KERTAS, TINTA, MERAH, REDUP, GARIS, LEMBUT = "#F4F1EA", "#161616", "#C8102E", "#6E6A62", "#CFC9BC", "#E6E1D6"
BLN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
SERIF, SANS = "Georgia", "Arial"
DPI_SIMPAN = 200


def gaya():
    plt.rcParams.update({
        "font.family": SANS, "font.size": 8, "axes.facecolor": KERTAS, "figure.facecolor": KERTAS,
        "savefig.facecolor": KERTAS, "axes.edgecolor": TINTA, "axes.grid": False, "axes.spines.top": False,
        "axes.spines.right": False, "axes.spines.left": False, "xtick.color": TINTA, "ytick.color": REDUP,
        "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "ytick.left": False, "hatch.color": GARIS,
        "hatch.linewidth": 0.8,
    })


def id_(x: float, d: int = 1) -> str:
    """Format angka Indonesia: koma desimal, titik ribuan."""
    return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def per_hari(seri: pd.Series) -> pd.Series:
    """Ribu perjalanan per bulan -> juta perjalanan per hari."""
    return seri / seri.index.days_in_month / 1000


def fig_px(w: int, h: int):
    return plt.figure(figsize=(w / 100, h / 100), dpi=100)


def simpan(fig, path):
    fig.savefig(path, dpi=DPI_SIMPAN, facecolor=KERTAS)


def _grid_y(ax, nilai, fmt=lambda v: id_(v, 1)):
    ax.set_yticks(nilai)
    ax.set_yticklabels([fmt(v) for v in nilai])
    for v in nilai:
        ax.axhline(v, color=GARIS, lw=0.5, zorder=0)
    ax.tick_params(axis="y", length=0, pad=4)


# ------------------------------------------------------------------ 1. konteks 20 tahun + zoom 2024-2027
def grafik_ramalan(s: pd.Series, r95: pd.DataFrame, r80: pd.DataFrame, fitri: pd.Series, w=1027, h=290):
    """s: ribu/bulan; r95/r80: kolom prediksi, batas_bawah, batas_atas (ribu/bulan)."""
    gaya()
    hr = per_hari(s)
    fd = per_hari(r95.prediksi)
    a95, b95 = per_hari(r95.batas_atas), per_hari(r95.batas_bawah)
    a80, b80 = per_hari(r80.batas_atas), per_hari(r80.batas_bawah)
    fig = fig_px(w, h)
    bawah, tinggi = 34 / h, (h - 34 - 22) / h
    axL = fig.add_axes([30 / w, bawah, 320 / w, tinggi])
    axR = fig.add_axes([420 / w, bawah, 540 / w, tinggi])

    # kiri: 2006-2026
    x0, x1 = pd.Timestamp("2006-01-01"), pd.Timestamp("2027-12-01")
    axL.set_xlim(x0, x1); axL.set_ylim(0, 1.2)
    _grid_y(axL, [0, 0.4, 0.8, 1.2])
    axL.axvspan(pd.Timestamp("2020-03-01"), pd.Timestamp("2023-01-01"), facecolor="none", hatch="////", edgecolor=GARIS, lw=0)
    axL.fill_between(hr.index, 0, hr.values, color=LEMBUT, lw=0)
    axL.plot(hr.index, hr.values, color=TINTA, lw=0.9)
    axL.add_patch(Rectangle((pd.Timestamp("2024-01-01"), 0.6), x1 - pd.Timestamp("2024-01-01"), 0.6, fill=False, ec=MERAH, lw=1))
    th = [pd.Timestamp(f"{t}-01-01") for t in (2006, 2010, 2014, 2018, 2022, 2026)]
    axL.set_xticks(th); axL.set_xticklabels([t.year for t in th])
    axL.tick_params(axis="x", length=3)
    j = pd.Timestamp("2013-07-01")
    axL.plot(j, hr[j], "o", color=TINTA, ms=3.5)
    axL.text(j - pd.DateOffset(months=4), 0.66, "Juli 2013", fontsize=8.5, fontfamily=SERIF, fontweight="bold", color=TINTA, ha="right")
    axL.text(j - pd.DateOffset(months=4), 0.635, "tarif baru per km,\nnaik 26% sebulan", fontsize=7.5, color=REDUP, va="top", ha="right")
    p = hr.loc["2020-03":"2022-12"]; pm = p.idxmin()
    axL.plot(pm, p.min(), "o", color=TINTA, ms=3.5)
    axL.text(pm - pd.DateOffset(months=4), p.min(), f"{BLN[pm.month - 1]} {pm.year}: {id_(p.min() * 1000, 0)} rb",
             fontsize=7.5, fontweight="bold", ha="right", va="center", color=TINTA)
    axL.text(pd.Timestamp("2021-08-01"), 0.04, "pandemi", fontsize=7, color=REDUP, ha="center", fontweight="bold")
    axL.text(0, 1.06, "Jan 2006 – Okt 2026", transform=axL.transAxes, fontsize=8, color=REDUP)

    # kanan: 2024-2027
    i0 = pd.Timestamp("2024-01-01")
    axR.set_xlim(i0 - pd.DateOffset(days=10), pd.Timestamp("2027-12-20")); axR.set_ylim(0.6, 1.2)
    _grid_y(axR, [0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2])
    axR.axhline(1.0, color=TINTA, lw=0.8, ls=(0, (1, 3)))
    axR.text(1.01, (1.0 - 0.6) / 0.6, "1 juta", transform=axR.transAxes, fontsize=8.5, fontfamily=SERIF, fontweight="bold", va="center")
    for t in (2024, 2025, 2026, 2027):
        d = fitri[t]
        axR.axvline(d, color=MERAH, lw=0.5, ls=(0, (2, 3)))
        axR.text(d, 0.605, f" Lebaran {d.day} {BLN[d.month - 1]}", rotation=90, fontsize=6.8, color=MERAH, ha="right", va="bottom", fontweight="bold")
    ix = [hr.index[-1]] + list(fd.index)
    sambung = lambda ser: [hr.iloc[-1]] + list(ser.values)
    axR.fill_between(ix, sambung(b95), sambung(a95), color=MERAH, alpha=0.12, lw=0)
    axR.fill_between(ix, sambung(b80), sambung(a80), color=MERAH, alpha=0.30, lw=0)
    akt = hr.loc["2024-01":]
    axR.plot(akt.index, akt.values, color=TINTA, lw=1.5, marker="o", ms=2.4)
    axR.plot(ix, sambung(fd), color=MERAH, lw=1.7)
    axR.plot(fd.index, fd.values, "o", ms=3.4, mfc=KERTAS, mec=MERAH, mew=1.3)
    xv = hr.index[-1] + pd.DateOffset(days=15)
    axR.axvline(xv, color=TINTA, lw=0.7)
    axR.text(xv - pd.DateOffset(days=12), 1.215, "data BPS", ha="right", fontsize=8, fontweight="bold", clip_on=False)
    axR.text(xv + pd.DateOffset(days=12), 1.215, "ramalan", ha="left", fontsize=8, fontweight="bold", color=MERAH, clip_on=False)
    dm = hr.idxmax()
    axR.annotate(f"Rekor {BLN[dm.month - 1]} {dm.year}", (dm, hr.max()), xytext=(dm - pd.DateOffset(months=1), 1.17), ha="right",
                 fontsize=8.5, fontfamily=SERIF, fontweight="bold", arrowprops=dict(arrowstyle="-", lw=0.6))
    axR.text(dm - pd.DateOffset(months=1), 1.145, f"{id_(hr.max(), 2)} juta per hari", ha="right", fontsize=7.5, color=REDUP, va="top")
    dp = fd.idxmax()
    axR.annotate(f"Puncak\n{BLN[dp.month - 1]} {dp.year}", (dp, fd.max()), xytext=(1.01, 0.93), textcoords="axes fraction",
                 fontsize=8.5, fontfamily=SERIF, fontweight="bold", color=MERAH, va="center",
                 arrowprops=dict(arrowstyle="-", lw=0.6, color=MERAH))
    axR.text(1.01, 0.84, f"{id_(fd.max(), 2)} juta", transform=axR.transAxes, fontsize=7.5, color=REDUP)
    mar = pd.Timestamp("2027-03-01")
    axR.annotate(f"Maret 2027: {id_(fd[mar], 2)} juta", (mar, b95[mar]), xytext=(mar + pd.DateOffset(days=8), 0.74),
                 fontsize=8.5, fontfamily=SERIF, fontweight="bold", color=MERAH, arrowprops=dict(arrowstyle="-", lw=0.6, color=MERAH))
    axR.text(mar + pd.DateOffset(days=8), 0.725, "satu-satunya bulan jauh di bawah\n1 juta, karena Lebaran", fontsize=7.5, color=REDUP, va="top")
    tik = pd.date_range("2024-01-01", "2027-10-01", freq="QS-JAN")
    axR.set_xticks([t for t in tik if t.month in (1, 7, 10)])
    axR.set_xticklabels([str(t.year) if t.month == 1 else BLN[t.month - 1] for t in tik if t.month in (1, 7, 10)])
    for lab in axR.get_xticklabels():
        if lab.get_text().isdigit():
            lab.set_fontweight("bold")
    axR.tick_params(axis="x", length=3)
    axR.text(0, 1.06, "2024 – 2027, diperbesar", transform=axR.transAxes, fontsize=8, color=REDUP)
    # garis zoom
    for yy, yR in ((1.2, 1.0), (0.6, 0.0)):
        fig.add_artist(ConnectionPatch((x1, yy), (-0.075, yR), "data", "axes fraction", axesA=axL, axesB=axR, color=MERAH, lw=0.7))
    return fig


# ------------------------------------------------------------------ 2. kalender Lebaran
def grafik_kalender(s: pd.Series, r95: pd.DataFrame, fitri: pd.Series, w=520, h=300):
    gaya()
    hr = per_hari(s); fd = per_hari(r95.prediksi)
    full = pd.concat([hr, fd.loc[fd.index > hr.index[-1]]])
    th = list(range(2014, 2028))
    fig = fig_px(w, h)
    ax = fig.add_axes([40 / w, 26 / h, (w - 44) / w, (h - 26 - 22) / h])
    ax.set_xlim(0, 12); ax.set_ylim(len(th), 0); ax.axis("off")

    def warna(v):
        if v < 0:
            a = min(1, -v / 0.12); return (200 / 255, 16 / 255, 46 / 255, 0.08 + 0.85 * a)
        a = min(1, v / 0.08); return (22 / 255, 22 / 255, 22 / 255, 0.05 + 0.55 * a)

    for m in range(12):
        ax.text(m + 0.5, -0.35, BLN[m], ha="center", va="bottom", fontsize=7.5, color=REDUP, fontweight="bold")
    titik = []
    for k, t in enumerate(th):
        ax.text(-0.15, k + 0.5, t, ha="right", va="center", fontsize=7.5, color=MERAH if t == 2027 else TINTA,
                fontweight="bold" if t == 2027 else "normal")
        if 2020 <= t <= 2022:
            ax.add_patch(Rectangle((0.03, k + 0.06), 11.94, 0.88, facecolor="none", hatch="////", edgecolor=GARIS, lw=0))
            if t == 2021:
                ax.text(6, k + 0.5, "pandemi, tidak dipakai", ha="center", va="center", fontsize=7.5, color=REDUP, fontweight="bold",
                        bbox=dict(fc=KERTAS, ec="none", pad=2))
        else:
            sr = full.loc[str(t)]; rata = sr.mean()
            for d, v in sr.items():
                ax.add_patch(Rectangle((d.month - 1 + 0.04, k + 0.06), 0.92, 0.88, facecolor=warna(v / rata - 1), lw=0))
                if d > hr.index[-1]:
                    ax.add_patch(Rectangle((d.month - 1 + 0.04, k + 0.06), 0.92, 0.88, facecolor="none", ec=MERAH, lw=0.7, ls=(0, (2, 2))))
        f = fitri[t]
        titik.append((f.month - 1 + (f.day - 0.5) / f.days_in_month, k + 0.5))
    xs, ys = zip(*titik)
    ax.plot(xs, ys, color=TINTA, lw=0.9)
    ax.plot(xs, ys, "o", ms=4.6, mfc=KERTAS, mec=TINTA, mew=1.3)
    # legenda
    lg = fig.add_axes([40 / w, 0, (w - 44) / w, 18 / h]); lg.axis("off"); lg.set_xlim(0, w - 44); lg.set_ylim(0, 18)
    lg.text(0, 7, "Di bawah rata-rata tahunnya", fontsize=7, color=REDUP, va="center")
    for i, v in enumerate((-0.12, -0.08, -0.04, 0, 0.04, 0.08)):
        lg.add_patch(Rectangle((130 + i * 20, 2), 18, 10, facecolor=warna(v), lw=0))
    lg.text(254, 7, "di atas", fontsize=7, color=REDUP, va="center")
    lg.plot([300], [7], "o", ms=4.6, mfc=KERTAS, mec=TINTA, mew=1.3)
    lg.text(308, 7, "tanggal Idul Fitri", fontsize=7, color=REDUP, va="center")
    lg.add_patch(Rectangle((392, 2), 18, 10, facecolor="none", ec=MERAH, lw=0.7, ls=(0, (2, 2))))
    lg.text(415, 7, "ramalan", fontsize=7, color=REDUP, va="center")
    return fig


def efek_lebaran(s: pd.Series, fitri: pd.Series) -> dict:
    """% beda penumpang harian bulan Idul Fitri dibanding rata-rata bulan sebelum dan sesudahnya."""
    hr = per_hari(s); ef = {}
    for t, d in fitri.loc[2014:2026].items():
        m = d.to_period("M").to_timestamp(); nb = [m - pd.DateOffset(months=1), m + pd.DateOffset(months=1)]
        ef[t] = None if 2020 <= t <= 2022 or nb[1] not in hr.index else (hr[m] / hr[nb].mean() - 1) * 100
    return ef


# ------------------------------------------------------------------ 3. uji 12 bulan + MAPE
def grafik_uji(s: pd.Series, uji: dict, w=460, h=200):
    """uji: satu entri P['ramalan']['uji'] (bulan, prediksi, bawah, atas) untuk model terpilih."""
    gaya()
    idx = pd.to_datetime(uji["bulan"])
    d = pd.DataFrame({k: per_hari(pd.Series(uji[k], index=idx)) for k in ("prediksi", "bawah", "atas")})
    d["akt"] = per_hari(s.reindex(idx))
    fig = fig_px(w, h)
    ax = fig.add_axes([30 / w, 22 / h, (w - 34) / w, (h - 22 - 8) / h])
    ax.set_xlim(-0.6, len(d) - 0.4); ax.set_ylim(0.8, 1.2)
    _grid_y(ax, [0.8, 0.9, 1.0, 1.1, 1.2])
    x = np.arange(len(d))
    ax.bar(x, d.atas - d.bawah, bottom=d.bawah, width=0.5, color=LEMBUT, lw=0)
    ax.hlines(d.prediksi, x - 0.32, x + 0.32, color=MERAH, lw=1.8)
    ax.plot(x, d.akt, "o", color=TINTA, ms=4.4)
    ax.set_xticks(x); ax.set_xticklabels([BLN[t.month - 1] if t.month != 1 else "Jan'26" for t in idx], fontsize=7)
    ax.tick_params(axis="x", length=0); ax.spines["bottom"].set_visible(False)
    gal = (d.prediksi / d.akt - 1) * 100
    i = int(np.argmax(np.abs(gal.values))); t = idx[i]
    ax.annotate(f"{BLN[t.month - 1]} {t.year}: meleset {id_(abs(gal.iloc[i]), 1)}%", (i, d.akt.iloc[i]), xytext=(i + 0.45, 0.855),
                fontsize=8, fontfamily=SERIF, fontweight="bold", arrowprops=dict(arrowstyle="-", lw=0.6))
    ax.text(i + 0.45, 0.835, "tetap di dalam rentang", fontsize=7, color=REDUP, va="top")
    return fig


NAMA_PENDEK = [("Seasonal naive", "Pakai angka tahun lalu"),
               ("SARIMA (pandemi dipakai apa adanya)", "SARIMA, pandemi ikut dihitung"),
               ("SARIMA (pandemi = data hilang)", "SARIMA, pandemi dikosongkan"),
               ("SARIMAX (pandemi = data hilang) + Lebaran", "SARIMAX + variabel Lebaran")]


def grafik_mape(mape: pd.Series, terpilih: str, w=460, h=104):
    """mape: MAPE uji per nama model (persen)."""
    gaya()
    fig = fig_px(w, h)
    ax = fig.add_axes([178 / w, 16 / h, (w - 178 - 40) / w, (h - 16 - 4) / h])
    ax.set_xlim(0, 7); ax.set_ylim(len(NAMA_PENDEK) - 0.5, -0.5)
    ax.set_yticks([]); ax.spines["bottom"].set_visible(False)
    for v in (0, 2, 4, 6):
        ax.axvline(v, color=GARIS, lw=0.5, zorder=0)
    ax.set_xticks([0, 2, 4, 6]); ax.set_xticklabels(["0%", "2%", "4%", "6%"]); ax.tick_params(axis="x", length=0, colors=REDUP)
    for j, (k, nm) in enumerate(NAMA_PENDEK):
        v = mape[k]; c = MERAH if k == terpilih else TINTA; tb = "bold" if k == terpilih else "normal"
        ax.hlines(j, 0, v, color=c, lw=1); ax.plot(v, j, "o", color=c, ms=6)
        ax.text(-0.25, j, nm, ha="right", va="center", fontsize=8, color=c, fontweight=tb, clip_on=False)
        ax.text(v + 0.2, j, f"{id_(v, 2)}%", va="center", fontsize=8, color=c, fontweight="bold")
    return fig


# ------------------------------------------------------------------ 4. validasi empat model
def grafik_validasi(s: pd.Series, validasi: list, terpilih: str, w=580, h=214):
    """validasi: P['ramalan']['validasi'] (empat model)."""
    gaya()
    fig = fig_px(w, h)
    ax = fig.add_axes([34 / w, 22 / h, (w - 34 - 136) / w, (h - 22 - 10) / h])
    idx = pd.to_datetime(validasi[0]["bulan"])
    hr = per_hari(s)
    lihat = hr.loc["2024-01":idx[-1]]
    ax.axvspan(idx[0] - pd.DateOffset(days=15), idx[-1] + pd.DateOffset(days=15), color=LEMBUT, lw=0, zorder=0)
    ax.text(idx[0], 1.065, " periode validasi\n Nov 2024 – Okt 2025", fontsize=7, color=REDUP, va="top")
    ax.set_ylim(0.8, 1.07)
    _grid_y(ax, [0.8, 0.85, 0.9, 0.95, 1.0, 1.05], fmt=lambda v: id_(v, 2))
    warna = {"Seasonal naive": "#B8B2A6", "SARIMA (pandemi dipakai apa adanya)": "#8E897F",
             "SARIMA (pandemi = data hilang)": "#5E5A53", terpilih: MERAH}
    nama = {"Seasonal naive": "Tahun lalu", "SARIMA (pandemi dipakai apa adanya)": "SARIMA, pandemi dihitung",
            "SARIMA (pandemi = data hilang)": "SARIMA, pandemi kosong", terpilih: "SARIMAX + Lebaran"}; label = []
    for r in validasi:
        p = per_hari(pd.Series(r["prediksi"], index=idx)); c = warna[r["model"]]; tb = r["model"] == terpilih
        ax.plot(p.index, p.values, color=c, lw=1.8 if tb else 1.1, zorder=3 if tb else 2)
        label.append([p.iloc[-1], nama[r["model"]], c, tb])
    ax.plot(lihat.index, lihat.values, color=TINTA, lw=1.6, marker="o", ms=2.4, zorder=4)
    label.append([lihat.iloc[-1], "data BPS", TINTA, True])
    label.sort(key=lambda z: -z[0])
    ylim = ax.get_ylim(); jarak = (ylim[1] - ylim[0]) * 0.065
    for k in range(1, len(label)):
        label[k][0] = min(label[k][0], label[k - 1][0] - jarak)
    for y, nm, c, tb in label:
        ax.text(idx[-1] + pd.DateOffset(days=22), y, nm, color=c, fontsize=7.5, va="center", fontweight="bold" if tb else "normal", clip_on=False)
    tik = [pd.Timestamp(x) for x in ("2024-01-01", "2024-07-01", "2025-01-01", "2025-07-01")]
    ax.set_xticks(tik); ax.set_xticklabels(["Jan 2024", "Jul", "Jan 2025", "Jul"]); ax.tick_params(axis="x", length=3)
    ax.set_xlim(pd.Timestamp("2023-12-15"), idx[-1] + pd.DateOffset(days=15))
    ax.text(0, 1.02, "juta perjalanan per hari", transform=ax.transAxes, fontsize=7, color=REDUP)
    return fig
