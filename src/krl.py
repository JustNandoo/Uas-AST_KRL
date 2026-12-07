"""Modul analisis dan peramalan penumpang KRL Commuter Line Jabodetabek.

Dipakai bersama oleh notebook (01-03) dan dashboard Streamlit (app/streamlit_app.py),
sehingga angka di keduanya selalu sama untuk pengaturan yang sama.

Sumber data: BPS, tabel "Jumlah Penumpang Kereta Api (Ribu Orang)", baris "Jabodetabek"
(data asli dari PT KAI Commuter). Kalender libur: paket `holidays` (Indonesia).
"""
from __future__ import annotations

import itertools
import warnings
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.diagnostic import acorr_ljungbox
from statsmodels.tsa.statespace.sarimax import SARIMAX

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"

MODA_UTAMA = "Jabodetabek"
SEMUA_MODA = ["Jabodetabek", "Non Jabodetabek (Jawa)", "Non Jawa (Sumatera + Sulawesi)", "Kereta Bandara", "MRT", "LRT",
              "Kereta cepat (Whoosh)"]


@dataclass
class Konfigurasi:
    """Seluruh keputusan analitik di satu tempat. Nilai bawaan = model utama di notebook."""
    awal_latih: str = "2014-01-01"          # sesudah reformasi KRL Juli 2013 (e-ticketing & tarif progresif)
    covid_mulai: str = "2020-03-01"         # bulan yang dianggap terdampak pandemi
    covid_selesai: str = "2022-12-01"      # PPKM dicabut 30 Desember 2022
    tangani_covid: str = "hilang"           # "hilang" = dianggap missing (Kalman filter), "biarkan" = dipakai apa adanya
    akhir_latih: str = "2024-10-01"         # tahap seleksi model
    akhir_validasi: str = "2025-10-01"      # data uji = sesudah tanggal ini
    lebaran_sebelum: int = 7                # jendela libur Lebaran: H-7 ...
    lebaran_sesudah: int = 7                # ... sampai H+7
    alpha: float = 0.05                     # interval prediksi 95%
    grid_p: tuple = (0, 1, 2)
    grid_q: tuple = (0, 1, 2)
    grid_P: tuple = (0, 1)
    grid_D: tuple = (0, 1)
    grid_Q: tuple = (0, 1)
    d: int = 1

    def ringkas(self) -> dict:
        return {k: (list(v) if isinstance(v, tuple) else v) for k, v in self.__dict__.items()}


# ---------------------------------------------------------------- data
def baca_mentah() -> pd.DataFrame:
    """Membaca tabel BPS (bentuk panjang). Titik = pemisah ribuan, '-' = tidak ada data."""
    r = pd.read_csv(RAW / "bps_penumpang_kereta_api_2006_2026.csv", dtype={"nilai_teks_ribu_orang": str})
    teks = r["nilai_teks_ribu_orang"].str.strip()
    assert teks.str.fullmatch(r"-|\d{1,3}(\.\d{3})*").all(), "format angka tak dikenal"
    r["ribu_orang"] = pd.to_numeric(teks.str.replace(".", "", regex=False).replace("-", np.nan))
    r["bulan_awal"] = pd.to_datetime(dict(year=r.tahun, month=r.bulan, day=1))
    return r


def tabel_lebar(mentah: pd.DataFrame | None = None) -> pd.DataFrame:
    """Satu kolom per moda, indeks bulanan, sampai bulan terakhir yang terisi."""
    r = baca_mentah() if mentah is None else mentah
    w = r.pivot(index="bulan_awal", columns="kereta_api", values="ribu_orang").asfreq("MS")
    akhir = w[MODA_UTAMA].last_valid_index()
    return w.loc[:akhir]


def seri_krl(mentah: pd.DataFrame | None = None) -> pd.Series:
    s = tabel_lebar(mentah)[MODA_UTAMA].rename("penumpang_ribu")
    assert s.notna().all(), "ada bulan kosong di tengah deret KRL"
    return s


# ---------------------------------------------------------------- kalender
def tanggal_idul_fitri() -> pd.Series:
    lib = pd.read_csv(RAW / "libur_nasional_id_2006_2027.csv", parse_dates=["tanggal"])
    hari1 = lib[lib.nama_libur.str.contains("Idul Fitri") & ~lib.nama_libur.str.contains("Cuti|kedua|Pengganti", case=False)]
    return hari1.groupby(hari1.tanggal.dt.year).tanggal.min().rename("idul_fitri")


def fitur_lebaran(index: pd.DatetimeIndex, sebelum: int = 7, sesudah: int = 7) -> pd.Series:
    """Proporsi hari dalam sebulan yang jatuh di jendela Lebaran (H-sebelum s.d. H+sesudah)."""
    hari = pd.DatetimeIndex(np.concatenate([pd.date_range(f - pd.Timedelta(days=sebelum), f + pd.Timedelta(days=sesudah))
                                            for f in tanggal_idul_fitri()]))
    jumlah = pd.Series(1, index=hari).groupby(hari.to_period("M")).sum()
    nilai = jumlah.reindex(index.to_period("M")).fillna(0).to_numpy() / index.days_in_month.to_numpy()
    return pd.Series(nilai, index=index, name="lebaran")


# ---------------------------------------------------------------- transformasi
def ke_harian_log(s: pd.Series) -> pd.Series:
    """Target model: log rata-rata penumpang per hari (menghapus efek jumlah hari, menstabilkan varians)."""
    return np.log(s / s.index.days_in_month)


def ke_bulanan(log_harian, index: pd.DatetimeIndex) -> np.ndarray:
    return np.exp(np.asarray(log_harian, dtype=float)) * index.days_in_month.to_numpy()


def target_latih(s: pd.Series, k: Konfigurasi, sampai: str) -> pd.Series:
    y = ke_harian_log(s).loc[k.awal_latih:sampai].copy()
    if k.tangani_covid == "hilang":
        y[(y.index >= k.covid_mulai) & (y.index <= k.covid_selesai)] = np.nan
    return y


def masa_depan(akhir: pd.Timestamp, h: int) -> pd.DatetimeIndex:
    return pd.date_range(akhir + pd.offsets.MonthBegin(1), periods=h, freq="MS")


# ---------------------------------------------------------------- metrik
def metrik(aktual, prediksi) -> dict:
    a, p = np.asarray(aktual, float), np.asarray(prediksi, float)
    e = a - p
    return {"MAE": float(np.mean(np.abs(e))), "RMSE": float(np.sqrt(np.mean(e ** 2))),
            "MAPE": float(100 * np.mean(np.abs(e / a))), "Bias": float(np.mean(p - a))}


# ---------------------------------------------------------------- model
@dataclass
class HasilRamalan:
    nama: str
    index: pd.DatetimeIndex
    prediksi: np.ndarray                    # ribu orang per bulan
    bawah: np.ndarray | None = None
    atas: np.ndarray | None = None
    info: dict = field(default_factory=dict)
    model: object = None

    def tabel(self) -> pd.DataFrame:
        d = pd.DataFrame({"prediksi": self.prediksi}, index=self.index)
        if self.bawah is not None:
            d["batas_bawah"], d["batas_atas"] = self.bawah, self.atas
        return d


def ramal_seasonal_naive(s: pd.Series, sampai: str, h: int, alpha: float = 0.05) -> HasilRamalan:
    """Pembanding: nilai bulan yang sama setahun sebelumnya (dalam rata-rata per hari)."""
    y = ke_harian_log(s.loc[:sampai])
    idx = masa_depan(y.index[-1], h)
    lalu = np.array([y.get(t - pd.DateOffset(years=1), np.nan) for t in idx])
    for j in range(h):                                  # horizon > 12: ulangi musim terakhir
        if np.isnan(lalu[j]):
            lalu[j] = lalu[j - 12]
    return HasilRamalan("Seasonal naive", idx, ke_bulanan(lalu, idx))


def _sarimax(y, order, sorder, exog=None):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return SARIMAX(y, exog=exog, order=order, seasonal_order=(*sorder, 12)).fit(disp=False, maxiter=200)


def pilih_orde(y: pd.Series, k: Konfigurasi, exog: pd.Series | None = None) -> pd.DataFrame:
    """Grid search orde SARIMA berdasarkan AIC (hanya memakai data latih)."""
    baris = []
    for p, q, P, D, Q in itertools.product(k.grid_p, k.grid_q, k.grid_P, k.grid_D, k.grid_Q):
        try:
            m = _sarimax(y, (p, k.d, q), (P, D, Q), exog)
            baris.append({"order": (p, k.d, q), "seasonal": (P, D, Q), "AIC": m.aic, "BIC": m.bic, "konvergen": bool(m.mle_retvals.get("converged", True))})
        except Exception:                                  # kombinasi yang gagal diestimasi dilewati
            continue
    t = pd.DataFrame(baris).sort_values("AIC").reset_index(drop=True)
    return t


def ramal_sarima(s: pd.Series, k: Konfigurasi, sampai: str, h: int, order, sorder, pakai_lebaran: bool) -> HasilRamalan:
    y = target_latih(s, k, sampai)
    idx = masa_depan(y.index[-1], h)
    X = Xf = None
    if pakai_lebaran:
        X = fitur_lebaran(y.index, k.lebaran_sebelum, k.lebaran_sesudah)
        Xf = fitur_lebaran(idx, k.lebaran_sebelum, k.lebaran_sesudah)
    m = _sarimax(y, order, sorder, X)
    f = m.get_forecast(h, exog=Xf)
    ci = f.conf_int(alpha=k.alpha)
    nama = f"SARIMAX{tuple(order)}{tuple(sorder)}[12] + Lebaran" if pakai_lebaran else f"SARIMA{tuple(order)}{tuple(sorder)}[12]"
    info = {"order": tuple(order), "seasonal": tuple(sorder), "aic": float(m.aic), "bic": float(m.bic),
            "n_obs": int(y.notna().sum()), "n_missing": int(y.isna().sum())}
    if pakai_lebaran:
        info["koef_lebaran"] = float(m.params["lebaran"])
        info["p_lebaran"] = float(m.pvalues["lebaran"])
    return HasilRamalan(nama, idx, ke_bulanan(f.predicted_mean, idx), ke_bulanan(ci.iloc[:, 0], idx),
                        ke_bulanan(ci.iloc[:, 1], idx), info, m)


def diagnostik_residual(model) -> dict:
    """Uji residual SARIMA(X): autokorelasi (Ljung-Box) dan normalitas (Jarque-Bera)."""
    res = pd.Series(model.resid).iloc[13:].dropna()          # 13 bulan pertama dibuang (efek inisialisasi)
    lb = acorr_ljungbox(res, lags=[12, 24], return_df=True)
    jb = stats.jarque_bera(res)
    return {"n": int(len(res)), "ljung_box_p12": float(lb.lb_pvalue.iloc[0]), "ljung_box_p24": float(lb.lb_pvalue.iloc[1]),
            "jarque_bera_p": float(jb.pvalue), "skew": float(stats.skew(res)), "kurtosis": float(stats.kurtosis(res)),
            "residual": res}


# ---------------------------------------------------------------- alur lengkap
# Empat model; masing-masing menambah satu keputusan penalaran dibanding model sebelumnya.
MODEL = {
    "Seasonal naive": {"jenis": "naive"},
    "SARIMA (pandemi dipakai apa adanya)": {"jenis": "sarima", "covid": "biarkan", "lebaran": False},
    "SARIMA (pandemi = data hilang)": {"jenis": "sarima", "covid": "hilang", "lebaran": False},
    "SARIMAX (pandemi = data hilang) + Lebaran": {"jenis": "sarima", "covid": "hilang", "lebaran": True},
}


def _k_varian(k: Konfigurasi, spek: dict) -> Konfigurasi:
    return Konfigurasi(**{**k.__dict__, "tangani_covid": spek["covid"]})


def ramal_model(nama: str, s: pd.Series, k: Konfigurasi, sampai: str, h: int, orde: dict) -> HasilRamalan:
    spek = MODEL[nama]
    if spek["jenis"] == "naive":
        r = ramal_seasonal_naive(s, sampai, h)
    else:
        r = ramal_sarima(s, _k_varian(k, spek), sampai, h, *orde[nama], pakai_lebaran=spek["lebaran"])
    r.nama = nama
    return r


def pilih_semua_orde(s: pd.Series, k: Konfigurasi, sampai: str) -> tuple[dict, dict]:
    grid, orde = {}, {}
    for nama, spek in MODEL.items():
        if spek["jenis"] == "naive":
            continue
        kv = _k_varian(k, spek)
        y = target_latih(s, kv, sampai)
        X = fitur_lebaran(y.index, k.lebaran_sebelum, k.lebaran_sesudah) if spek["lebaran"] else None
        grid[nama] = pilih_orde(y, kv, X)
        orde[nama] = (tuple(grid[nama].iloc[0]["order"]), tuple(grid[nama].iloc[0]["seasonal"]))
    return grid, orde


def jalankan_semua(k: Konfigurasi | None = None, s: pd.Series | None = None) -> dict:
    """Latih -> validasi (memilih model) -> uji (laporan akhir, tanpa memilih ulang).

    Orde SARIMA dipilih dengan AIC pada data latih saja; model dipilih dengan MAPE validasi.
    """
    k = k or Konfigurasi()
    s = seri_krl() if s is None else s
    val_idx = s.loc[k.akhir_latih:k.akhir_validasi].index[1:]
    uji_idx = s.loc[k.akhir_validasi:].index[1:]
    grid, orde = pilih_semua_orde(s, k, k.akhir_latih)

    hasil, tabel = {}, []
    for tahap, sampai, idx in [("validasi", k.akhir_latih, val_idx), ("uji", k.akhir_validasi, uji_idx)]:
        hasil[tahap] = [ramal_model(n, s, k, sampai, len(idx), orde) for n in MODEL]
        for r in hasil[tahap]:
            a = s.loc[idx].to_numpy()
            cakup = float(np.mean((a >= r.bawah) & (a <= r.atas))) if r.bawah is not None else np.nan
            tabel.append({"tahap": tahap, "model": r.nama, **metrik(a, r.prediksi), "cakupan_interval": cakup})
    tabel = pd.DataFrame(tabel)
    terpilih = tabel[tabel.tahap == "validasi"].set_index("model")["MAPE"].idxmin()
    return {"konfigurasi": k, "seri": s, "akhir_data": s.index[-1], "grid": grid, "orde": orde, "hasil": hasil,
            "evaluasi": tabel, "terpilih": terpilih}


def ramal_ke_depan(s: pd.Series, k: Konfigurasi, nama: str, orde: dict, h: int) -> HasilRamalan:
    """Ramalan operasional: model dilatih dengan seluruh data sampai bulan terakhir."""
    return ramal_model(nama, s, k, str(s.index[-1].date()), h, orde)


# ---------------------------------------------------------------- jaringan & rute (fitur peta dashboard)
# Data stasiun/lintas: OpenStreetMap (ODbL). Data ini TIDAK dipakai dalam model peramalan.
import heapq
import math


def muat_jaringan() -> dict:
    import json
    return json.loads((RAW / "krl_jaringan_osm.json").read_text())


def tarif_krl(km: float) -> int:
    """Skema tarif KRL Jabodetabek: Rp3.000 untuk 25 km pertama, + Rp1.000 per 10 km berikutnya (dibulatkan ke atas)."""
    return 3000 + 1000 * math.ceil(max(0.0, km - 25) / 10)


def cari_rute(jar: dict, asal: str, tujuan: str, kecepatan_kmj: float = 45.0, henti_menit: float = 1.0,
              transit_menit: float = 10.0) -> dict | None:
    """Rute tercepat (perkiraan) dengan Dijkstra pada simpul (stasiun, lintas).

    Waktu ruas = jarak / kecepatan jalan + waktu berhenti di stasiun; pindah lintas menambah waktu transit.
    Semua parameter waktu adalah ASUMSI yang bisa diubah, bukan jadwal resmi.
    """
    if asal == tujuan:
        return None
    adj = {}
    for e in jar["tepi"]:
        w = e["km_lurus"] / kecepatan_kmj * 60 + henti_menit
        for a, b in ((e["dari"], e["ke"]), (e["ke"], e["dari"])):
            adj.setdefault((a, e["lin"]), []).append(((b, e["lin"]), w, e["km_lurus"]))
    lin_per_stasiun = {}
    for (s_, l) in list(adj):
        lin_per_stasiun.setdefault(s_, set()).add(l)
    for s_, ls in lin_per_stasiun.items():
        for l1 in ls:
            for l2 in ls:
                if l1 != l2:
                    adj[(s_, l1)].append(((s_, l2), transit_menit, 0.0))
    mulai = [(0.0, 0.0, (asal, l), [(asal, l)]) for l in lin_per_stasiun.get(asal, [])]
    heapq.heapify(mulai)
    selesai = set()
    while mulai:
        t, km, simpul, jalur = heapq.heappop(mulai)
        if simpul in selesai:
            continue
        selesai.add(simpul)
        if simpul[0] == tujuan:
            ruas = []                                   # gabungkan stasiun berurutan per lintas
            for st, l in jalur:
                if ruas and ruas[-1]["lin"] == l:
                    if ruas[-1]["stasiun"][-1] != st:
                        ruas[-1]["stasiun"].append(st)
                else:
                    ruas.append({"lin": l, "stasiun": [st]})
            ruas = [r for r in ruas if len(r["stasiun"]) > 1]
            return {"menit": t, "km": km, "tarif": tarif_krl(km), "ruas": ruas,
                    "transit": [r["stasiun"][0] for r in ruas[1:]],
                    "jumlah_stasiun": sum(len(r["stasiun"]) - 1 for r in ruas)}
        for nxt, w, d in adj.get(simpul, []):
            if nxt not in selesai:
                heapq.heappush(mulai, (t + w, km + d, nxt, jalur + [nxt]))
    return None


def di_jendela_lebaran(tanggal, sebelum: int = 7, sesudah: int = 7):
    """Mengembalikan tanggal Idul Fitri jika `tanggal` jatuh di jendela H-sebelum…H+sesudah, selain itu None."""
    t = pd.Timestamp(tanggal)
    for f in tanggal_idul_fitri():
        if f - pd.Timedelta(days=sebelum) <= t <= f + pd.Timedelta(days=sesudah):
            return f
    return None
