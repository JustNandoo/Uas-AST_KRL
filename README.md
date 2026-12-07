# UAS Praktikum Analisa Statistika Terapan (Gasal 2026/2027)

**Project 2, Statistical Forecasting:** peramalan jumlah penumpang **KRL Commuter Line Jabodetabek** per bulan.

Jadwal UAS di lembar soal: **Selasa, 8 Desember 2026**. Ketentuan lengkap tersedia di [`docs/soal_uas_ast_2026_2027.pdf`](docs/soal_uas_ast_2026_2027.pdf).

## Struktur

```
Uas-AST_KRL/
├── notebooks/
│   ├── 01_Data_dan_EDA.ipynb              bagian 1–7: masalah, data, kualitas, EDA, critical thinking, alasan metode
│   ├── 02_Pemodelan_Forecasting.ipynb     bagian 8–13: preprocessing, split, orde AIC, 4 model, validasi, diagnostik, sensitivitas
│   └── 03_Evaluasi_dan_Ramalan.ipynb      bagian 14–21: evaluasi uji, ramalan Nov 2026–Des 2027, rekomendasi, kesimpulan, grafik infografis
├── src/krl.py                             semua logika analisis (dipakai notebook DAN dashboard → hasil selalu sama)
├── src/map_view.py                        komponen Leaflet untuk penjelajahan jaringan dan hasil pencarian rute
├── src/infografis.py                      fungsi grafik infografis (dipanggil notebook 03 bagian 21 → output/figures/info_*.png)
├── infografis/                            infografis_krl_A3.pdf / .png (final, A3) + salinan HTML
├── app/streamlit_app.py                   dashboard Streamlit (9 halaman, termasuk Peta & Cari Rute)
├── app/dashboard.css                      tema dan komponen antarmuka bersama
├── app/leaflet.html                       peta interaktif, popup stasiun, lapisan lintas, dan kontrol tampilan
├── data/raw/                              tabel BPS 2006–2026 (teks asli), kalender libur, jaringan stasiun OSM, metadata sumber
├── data/processed/                        data siap model dan hasil ramalan (dibuat notebook)
├── output/                                hasil_pemodelan.json, ringkasan_ramalan.json, figures/ (dibuat notebook)
├── docs/log_penggunaan_AI.md              dokumentasi AI (luaran wajib)
├── docs/soal_uas_ast_2026_2027.pdf        modul/soal UAS dari dosen
├── .streamlit/config.toml                 tema dashboard
└── requirements.txt
```

## Menjalankan

1. **Persiapan:** dari akar repo, buat lingkungan Python dan pasang dependensi:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

2. **Notebook:** buka direktori `notebooks/` di PyCharm/Jupyter dengan interpreter `.venv/bin/python`,
   lalu **Run All** berurutan 01 → 02 → 03. Notebook 02 butuh sekitar 1 menit.
3. **Dashboard** (dari akar repo):

```bash
.venv/bin/python -m streamlit run app/streamlit_app.py
```

   Buka http://localhost:8501. Dashboard membaca output notebook, jadi jalankan notebook dulu jika `output/` belum ada.

4. **Online (opsional):** deploy repo ini di Streamlit Community Cloud dengan *main file* `app/streamlit_app.py`.
   Folder `data/` dan `output/` sudah disertakan di repo.

## Ringkasan hasil

| | |
|---|---|
| Data | BPS, penumpang KRL Jabodetabek bulanan, Jan 2006 – Okt 2026 (250 bulan) |
| Model terpilih | SARIMAX(2,1,1)(1,0,1)[12] + variabel Lebaran; masa pandemi Mar 2020 – Des 2022 dianggap data hilang |
| Akurasi uji (Nov 2025 – Okt 2026) | MAPE 2,43% (seasonal naive 6,16%); cakupan interval 95%: 12/12 bulan |
| Ramalan | 2026 ≈ 367,0 juta perjalanan; 2027 ≈ 378,5 juta (+3,1%); turun sementara Maret 2027 (Idul Fitri 10 Maret) |

## Fitur Peta & Cari Rute

- **Peta interaktif:** Leaflet 1.9.4, dengan popup stasiun, zoom, lapisan lintas, dan penanda asal/transit/tujuan. Peta dasar Jalan memakai OpenStreetMap; Terang memakai peta yang sama dengan warna netral. Pemuatan pustaka dan ubin peta memerlukan koneksi internet.
- **Data:** 81 stasiun dan 6 lintas KRL Jabodetabek dari OpenStreetMap (ODbL), diambil 5 Des 2026 (`data/raw/krl_jaringan_osm.json`).
  Data ini **bukan data BPS** dan tidak dipakai dalam model peramalan.
- **Rute:** rute tercepat (algoritma Dijkstra) dengan transit. Jarak = garis lurus antarstasiun berurutan (rel sebenarnya sekitar 2% lebih panjang).
- **Waktu tempuh dan jam tiba:** perkiraan dari asumsi yang bisa diubah (kecepatan 45 km/jam, berhenti 1 menit per stasiun, transit 10 menit), bukan jadwal resmi.
- **Tarif:** Rp3.000 untuk 25 km pertama + Rp1.000 per 10 km berikutnya (perkiraan).
- **Hubungan dengan ramalan:** bulan perjalanan → rata-rata penumpang per hari (aktual atau ramalan) untuk **seluruh jaringan**, serta peringatan jendela Lebaran.
  Data BPS tidak memuat penumpang per stasiun, rute, atau jam, sehingga kepadatan per rute atau per jam **tidak diramalkan**.

## Acuan antarmuka

- [Calcite: layouts](https://developers.arcgis.com/calcite-design-system/foundations/layouts/): kontrol dikelompokkan berdasarkan konteks, peta sebagai area utama, dan panel informasi di dekat peta.
- [ArcGIS Dashboards: author effective dashboards](https://doc.arcgis.com/en/dashboards/latest/reference/author-effective-dashboards.htm): hierarki informasi, warna seperlunya, dan visualisasi yang mudah dibaca.
- [Esri: Transit Operations](https://www.esri.com/en-us/industries/transit/business-areas/operations): contoh penyandingan peta jaringan dengan metrik transportasi. Dashboard ini memakai data bulanan historis, sehingga tidak menampilkan status operasi langsung.
- Sumber data, kalender, publikasi pembanding, dan relasi geografis dapat dibuka melalui tautan pada halaman Data. Informasi analisis menggunakan bahasa untuk pengguna; asal berkas teknis dijelaskan dalam dokumentasi proyek.

## Daftar luaran

| No | Luaran (bagian E soal) | Status |
|---|---|---|
| 1 | Dashboard interaktif (Streamlit) | selesai, diuji lokal; belum di-deploy online |
| 2 | Notebook + dataset | selesai, perlu Anda pelajari dan verifikasi |
| 3 | Video 5–7 menit | belum |
| 4 | Infografis 1 halaman | selesai; semua grafiknya dibuat notebook 03 bagian 21 |
| 5 | Dokumentasi AI (PDF/spreadsheet) | sedang berjalan, bagian `[ISI SENDIRI]` belum diisi |

**Materi Critical Thinking (bagian B.3 soal):** notebook 01 bagian 6 dan notebook 03 bagian 19 disusun dari prinsip umum. Sesuaikan dengan materi dosen.
