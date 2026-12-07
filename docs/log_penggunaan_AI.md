# AI Usage & Prompt Documentation

Diisi **selama** pengerjaan (syarat soal: mencerminkan penggunaan sebenarnya). Pada akhir project, ekspor ke PDF.
Bagian bertanda `[ISI SENDIRI]` harus ditulis oleh mahasiswa.

> **Catatan:** pada 30 Nov 2026 project dikerjakan dengan topik *clustering kesejahteraan 514 kab/kota* (prompt 1–13, kini diarsipkan di
> `Praktikum/UAS_arsip_clustering_kesejahteraan/`). Pada 5 Des 2026 topik diganti total menjadi *forecasting penumpang KRL Jabodetabek* (prompt 14 dst.).
> Riwayat lama tetap dicantumkan karena soal meminta dokumentasi penggunaan AI yang sebenarnya.

## 1. Identitas AI

| Tool | Model | Tujuan penggunaan |
|---|---|---|
| Claude Code (aplikasi desktop, tab Code) | Claude Sonnet 5.5 (prompt 1–6, 8–10), Claude Opus 5.5 (prompt 7, 11 dst.) | Memahami soal, mencari data, menyiapkan proyek, menulis kode dan draf interpretasi |

## 2. Prompt Documentation

| No | Tanggal | Prompt (disalin apa adanya) |
|---|---|---|
| 1 | 30-11-2026 | (melampirkan PDF soal UAS) "pelajari secara detail , tugasnya disuruh apa, dan saya memilih projek yang nomor 1 , unutk datasetnya juga pake apa silahkan carikan di internet, dan setupkan projeknya untuk saya ( kita mulai dari projek menggunakan notebok dulu jangan langsung buat ke dashboardnya )" |
| 1a | 30-11-2026 | Jawaban atas pertanyaan AI tentang topik dan izin mengambil 8 tabel BPS: memilih "Setuju, unduh (Recommended)". Pilihan lain: "Jawa Timur saja" dan "Cari topik lain". |
| 2 | 30-11-2026 | "Lanjut tahap 2" (sama dengan salah satu pilihan jawaban yang ditawarkan AI di akhir prompt 1) |
| 3 | 30-11-2026 | "Jelaskan tahap 2 dulu" |
| 4 | 30-11-2026 | "coba lanjut ke step selanjutnya" |
| 5 | 30-11-2026 | "Jelaskan tahap 3 dulu" |
| 6 | 30-11-2026 | "jadi ini prosesnya sudah sampai mana" |
| 7 | 30-11-2026 | (model diganti ke Claude Opus 5.5) "Cek data: cocokkan beberapa angka tiap tabel dengan situs BPS. File CSV-nya dibuat dari isi halaman, bukan unduhan asli BPS. cek ini pastikan datanya udah sesuai , data harus real semua dan sesuai dengan tema yang saya kerjakan" |
| 8 | 30-11-2026 | "berarti untuk kode notebook sudah ya" |
| 9 | 30-11-2026 | "berikan disini task yang sudah dan belom" |
| 10 | 30-11-2026 | "Mencocokkan minimal 5 wilayah per tabel ... ini maksdunya gimana" |
| 11 | 30-11-2026 | "kamu yang check silahkan buka bps" (AI mencocokkan 40 angka; lihat docs/verifikasi_data.md bagian 1b) |
| 12 | 30-11-2026 | "kalo sudah , coba rapihkan notebooknya buat jadi lebih enak dilihat, bagi jadi beberapa notebook gitu ( tapi jangan kebanyakan juga )" |
| 13 | 30-11-2026 | (melampirkan screenshot struktur proyek Apps Script: appsscript.json, Code.gs, Data.gs, MapData.gs, Index.html, Telegram.gs) "oke sekarang mari kita ke dashboardnya , silahkan buat dashboardnya pastikan design standar dashbpard dan isi dashboard sesuai ketentuan dan informatif juga dashboardnya , silahkan buat pakai google app script aja ya , dan untuk strukturnya coa ikuti yang di ss itu contoh struktur projek saya di appscript yang pernah saya bikin, silahkan berikan file filenya disini dalam bentuk belakangnya itu ada txtnya biar saya tinggal copy paste aja semua ke dashboardnya" |
| 13a | 30-11-2026 | Jawaban atas pertanyaan AI: peta "Titik per kab/kota", Telegram "Tidak perlu", sumber koordinat "cahyadsn/wilayah" |
| 14 | 30-11-2026 | "Deploy dulu, nanti kabari" (dashboard Apps Script tidak jadi dipakai) |
| 15 | 05-12-2026 | "ada perubahan projek , saya mau temanya tentang jakarta , dari modul coba pilih saya maunya itu tentang KRL jakarta gitu coba kalo masalah data datanya coba cari di internet , atau ambil dari projek saya yang lumina , sesuaikan semuanya serta nanti untuk di dashboardnya juga , pakai streamlit ya , jadi diubah total" |
| 16 | 05-12-2026 | "kan ini ada forcasting juga ya , buat ada mapnya juga untuk fitur mencari jalur krl dari mana kemana gitu lalu jam berapanya kan itu ada ke forcast juga ya , tambahkan fitur itu" |
| 16a | 05-12-2026 | Jawaban atas pertanyaan AI: "Rute + ramalan sistem" (tanpa angka per jam) dan izin mengunduh data stasiun OSM |

## 3. AI Output & Verification

### 3.1 Output dan pemanfaatannya (prompt 1)
- Ringkasan ketentuan soal.
- Usulan topik dan 8 indikator BPS 2025. Usulan topik dan variabel berasal dari AI, lalu disetujui mahasiswa.
- Data mentah dari halaman BPS, struktur proyek, dan notebook tahap 1 beserta draf interpretasinya.

### 3.2 Pemeriksaan yang dilakukan AI
Ini pemeriksaan otomatis oleh AI dan **tidak menggantikan** verifikasi mahasiswa.
- Notebook dijalankan penuh dari awal tanpa error.
- `assert`: 514 wilayah, 38 provinsi, 416 kabupaten dan 98 kota, variabel persentase berada di rentang 0–100.
- Duplikat di Papua: tidak ada wilayah dengan dua nilai berbeda. Semua tabel cocok dengan 514 wilayah acuan.
- Angka kunci dalam narasi dicocokkan dengan output sel.
- Beberapa nilai dicocokkan dengan tampilan situs (contoh: Simeulue, kemiskinan 15,52 dan RLS 10,09). Tidak semua sel diperiksa manual.

### 3.3 Kendala, kesalahan, dan keterbatasan yang ditemukan selama proses
| Temuan | Tindakan |
|---|---|
| Hasil pencarian web banyak mengarah ke CSV rakitan mahasiswa di GitHub | Tidak dipakai; data diambil dari bps.go.id |
| Tabel UHH yang pertama dibuka AI hanya tersedia sampai 2024 | Diganti dengan seri UHH Long Form SP2020 yang punya data 2025 |
| Tombol unduh CSV tidak menghasilkan file di browser AI | Isi tabel dibaca dengan skrip dan diurai otomatis tanpa diketik ulang |
| Notebook pertama gagal: kernel `python3` mengarah ke `.venv` proyek lain | Dibuat kernel khusus di `.venv` proyek ini |
| Notebook gagal pada `DataFrame.style` karena `jinja2` tidak terpasang | Diganti format teks biasa |
| Angka pengeluaran di heatmap tampil dalam notasi ilmiah | Format label diperbaiki |

### 3.3b Tahap 2 (prompt 2)
**Output:** kode dan draf interpretasi bagian 9–16 notebook. Keputusan analitik berikut **diusulkan AI** dan perlu Anda nilai sendiri:
imputasi KNN, z-score tanpa transformasi, fuzzifier m = 1,5, aturan pemilihan model, K-Means k = 3, dan ambang daerah perbatasan 0,6.
Aturan pemilihan dirumuskan **setelah** eksplorasi awal.

**Pemeriksaan oleh AI:**
- Notebook dijalankan penuh: 40 sel kode, tanpa error.
- FCM manual: baris U berjumlah 1, fungsi objektif tidak naik, dan hasil m = 1,05 sama dengan K-Means (ARI 1,0).
- Hasil akhir dihitung ulang dengan skrip terpisah (seed 7, `n_init` 100): ARI 1,0 dan silhouette sama (0,2945). Pustaka yang dipakai sama, jadi ini bukan verifikasi independen metodenya.
- Narasi dicocokkan dengan output sel dan grafik utama.

| Kesalahan atau keterbatasan yang ditemukan | Tindakan |
|---|---|
| **Klaim salah di draf AI:** BIC GMM kovarians penuh disebut minimum keseluruhan. Output menunjukkan minimum keseluruhan adalah diagonal k = 8 (8539 vs 8660) | Narasi dan tabel keputusan diperbaiki |
| Draf menyebut elbow tidak punya siku tegas tanpa menjelaskan tikungannya | Diperjelas: ada tikungan di sekitar k = 3–4, tidak tajam |
| Legenda grafik PCA bertuliskan "None" | Diperbaiki |
| Hopkins tinggi juga muncul pada data tanpa kelompok | Ditambah model nol kopula Gaussian untuk silhouette |
| FCM m = 2,0 sangat kabur dan menghasilkan cluster kosong pada k besar | Dipakai m = 1,5, dengan tabel perbandingan |
| Hasil tidak tahan terhadap Yeo-Johnson (ARI 0,59) dan penghapusan 15 daerah ekstrem (ARI 0,39) | Dilaporkan sebagai keterbatasan |

### 3.3c Penjelasan tahap 2 (prompt 3)
**Output:** penjelasan di chat tentang tiap langkah tahap 2 dan contoh pertanyaan yang mungkin muncul. Tidak ada file yang diubah saat itu;
baris ini ditambahkan ke log pada giliran berikutnya (hari yang sama). Penjelasan tersebut menyebut satu poin yang belum ada di notebook
("stabil belum berarti alami"), yang kemudian ditambahkan pada prompt 4.
Pemanfaatan oleh saya: `[ISI SENDIRI]`

### 3.3d Tahap 3 (prompt 4)
**Output:** kode dan draf interpretasi bagian 17–25 notebook. **Usulan AI** yang perlu Anda nilai sendiri: nama cluster,
pemakaian k = 4 sebagai lensa tambahan, pengelompokan provinsi menjadi 7 kelompok pulau, insight, rekomendasi, dan kesimpulan.

**Pemeriksaan oleh AI:** notebook dijalankan penuh (52 sel kode, tanpa error); angka dalam narasi dicocokkan dengan output; grafik utama diperiksa.

| Kesalahan atau keterbatasan pada draf AI | Perbaikan |
|---|---|
| Insight menyatakan C1 dan C2 dibedakan "bukan oleh kemiskinan atau sanitasi" (berlebihan: |δ| 0,63 dan 0,51) | Diubah menjadi "paling jelas dibedakan oleh RLS dan pengeluaran" |
| Lapisan K4-3 disebut "menengah-bawah" secara umum, padahal RLS-nya tidak lebih rendah (8,71 vs 8,45) | Dirinci per indikator |
| Boxplot disebut tumpang tindih tanpa membedakan kotak dan rentang | Diperjelas |
| Grafik kuartil dan daerah perbatasan belum diinterpretasikan | Interpretasi ditambahkan |

### 3.3e Penjelasan tahap 3 dan status (prompt 5–6)
Penjelasan di chat; tidak ada file yang diubah. Pemanfaatan oleh saya: `[ISI SENDIRI]`

### 3.3f Verifikasi data (prompt 7)
Rincian lengkap ada di `docs/verifikasi_data.md`. Ringkasnya:
- 8 tabel dibaca ulang dari situs BPS dan dibandingkan **seluruh selnya** dengan CSV (sidik jari SHA-256): semuanya identik.
- Dataset gabungan diperiksa ulang dengan cara berbeda: 4.112 sel, 0 berbeda.
- Dicocokkan dengan rilis resmi BPS (IPM 2025, TPT Agustus 2025) dan angka kemiskinan beberapa kabupaten di Jawa Timur: sama.
- **Temuan:** tabel sanitasi BPS Provinsi Kalimantan Barat memakai konsep berbeda dan angkanya lebih rendah daripada tabel nasional.
  Tabel nasional tetap dipakai agar definisinya seragam; catatan ditambahkan ke bagian 5 notebook (hanya teks, notebook tidak dijalankan ulang).

### 3.3g Pemecahan notebook (prompt 12)
Notebook gabungan dipecah menjadi 01 (bagian 1–8), 02 (9–16), dan 03 (17–25), masing-masing dengan sel setup dan daftar isi.
Perubahan kode: notebook 02 menyimpan `data_model_imputasi.csv`; notebook 03 membacanya dan memeriksa ulang bahwa K-Means menghasilkan cluster yang sama;
model k = 4 di notebook 03 dipanggil langsung dengan `KMeans` (pengaturan sama).
**Pemeriksaan:** ketiga notebook dijalankan berurutan tanpa error; 50 sel kode yang sama dengan versi lama menghasilkan angka identik
(3 tabel hanya berbeda karena label kolom "cluster" kini tampil); `hasil_cluster_2025.csv` dan `ringkasan_model.json` identik.
Notebook lama dipindah ke `arsip/`.

### 3.3h Dashboard Google Apps Script (prompt 13)
**Output:** folder `dashboard_appscript/` (appsscript.json, Code.gs, Data.gs, MapData.gs, Index.html sebagai .txt), skrip `buat_data_dashboard.py`,
dan sel "Ekspor untuk dashboard" di notebook 02 dan 03. **Keputusan AI yang perlu Anda nilai:** isi dan susunan 9 halaman, pilihan Plotly.js,
peta OpenStreetMap, dan sumber koordinat (bukan BPS; github.com/cahyadsn/wilayah, MIT, Kepmendagri 2025).

**Pemeriksaan oleh AI:**
- Dashboard diuji di browser lokal dengan memuat Data.gs dan MapData.gs persis seperti di Apps Script: 9 halaman, 0 error JavaScript, semua grafik terisi;
  interaksi (pilih k, filter, warna peta, urutkan tabel, reset) dicoba; tampilan ponsel tidak melebar ke samping.
- Angka yang dihitung ulang di dashboard sama dengan notebook: median dan pusat z per cluster, statistik deskriptif, korelasi TPT–kemiskinan, silhouette 0,2945.
- Penambahan sel ekspor tidak mengubah hasil (`hasil_cluster_2025.csv` identik); label K-Means k = 3 di ekspor sama dengan model utama.
- **Belum diuji di Google Apps Script sungguhan** (AI tidak punya akses ke akun Anda).

| Masalah yang ditemukan | Tindakan |
|---|---|
| Koordinat Wakatobi di sumber salah (bujur 23,54) | Dikoreksi menjadi 123,54 dan dicatat di file koordinat dan MapData.gs |
| 2 nama tidak cocok (Ogan Komering Ilir = "Kabupaten Ogan Komering"; Siau Tagulandang Biaro berawalan "Kep.") | Alias ditambahkan; 514/514 cocok |
| Alamat Plotly di cdnjs 404 | Diganti ke cdn.jsdelivr.net (diuji 200) |
| Peta dasar CARTO meminta API key (tanda air) | Diganti OpenStreetMap |
| Beberapa label/legenda grafik terpotong atau menimpa sumbu | Diperbaiki |
- Keterbatasan pemeriksaan: semua pembanding berasal dari BPS atau media yang mengutip BPS; tabel air minum per provinsi tidak dibandingkan dengan sumber kedua.

### 3.4 Proyek baru: forecasting penumpang KRL (prompt 15)
**Keputusan yang diambil AI** (perlu Anda nilai sendiri):
- Memilih **Project 2 (forecasting)**, karena data KRL yang tersedia berupa deret waktu bulanan, bukan data per stasiun.
- Folder lama dipindah ke arsip, tidak dihapus.
- Memasang paket `streamlit`, `plotly`, dan `holidays` di `.venv`.
- Rancangan model: target rata-rata harian dalam log, data mulai 2014, Maret 2020–Desember 2022 dianggap hilang, variabel Lebaran H-7…H+7,
  4 model, serta pembagian latih (s.d. Okt 2024) → validasi (Nov 2024–Okt 2025) → uji (Nov 2025–Okt 2026).

**Data:**
- Proyek Lumina ternyata tidak berisi data KRL Jakarta (isinya data Bandung Raya dan data kereta Eropa), sehingga tidak dipakai.
- Tabel BPS *Jumlah Penumpang Kereta Api* 2006–2026 dibaca per tahun dari halaman BPS.
- Lima angka dicocokkan dengan berita yang mengutip BPS: 5/5 cocok. Konsistensi internal tabel juga dicek.
- Tanggal Idul Fitri diambil dari paket `holidays` dan cocok dengan tanggal yang diketahui.

**Pemeriksaan oleh AI:**
- Tiga notebook dijalankan penuh tanpa error.
- Dashboard diuji di browser: 8 halaman tanpa error, dan angka bawaannya identik dengan notebook (diperiksa otomatis di halaman Ramalan).
- Semua kombinasi pilihan interaktif dicoba lewat modul.

| Kesalahan atau keterbatasan yang ditemukan | Tindakan |
|---|---|
| ETS tidak bisa dibandingkan adil (data pascapandemi < 2 siklus pada tahap validasi) | Diganti susunan 4 model berbasis keputusan penalaran; alasan ditulis di notebook 01 bagian 7 |
| Jika pandemi dianggap selesai Juni 2022, peringkat model di validasi dan uji berbalik | Batas Desember 2022 (PPKM dicabut) dipakai, dan pilihan lain masuk analisis sensitivitas |
| **Draf AI salah:** lonjakan Juli 2013 ditulis +33% (output: +26%) | Diperbaiki |
| **Draf AI salah:** selisih pertama disebut stasioner, padahal ADF tidak menolak akar unit | Narasi diubah: uji tidak sepakat; keputusan d = 1 dijelaskan |
| **Draf AI salah:** memakai data sebelum 2013 disebut memperburuk ramalan, padahal uji membaik | Narasi sensitivitas ditulis ulang; model tidak diganti agar data uji tidak bocor |
| Baris Total BPS Okt 2009 tidak konsisten (selisih 470 ribu) | Dicatat sebagai temuan kualitas data; baris Total tidak dipakai |
| Warna garis grafik tidak terbaca pada tema gelap | Diganti warna yang kontras di kedua tema |

### 3.4b Fitur Peta & Cari Rute (prompt 16)
- **Masalah data yang AI sampaikan sebelum membuat fitur:** data BPS hanya berisi total bulanan seluruh jaringan. Ramalan per rute atau per jam tidak bisa dibuat tanpa mengarang angka.
  Saya memilih versi rute dengan ramalan sistem, tanpa angka per jam.
- **Data:** stasiun dan lintas dari OpenStreetMap (ODbL), 81 stasiun, 6 lintas, 6 stasiun transit.
  Koordinat dicek (selisih titik peron maksimum 440 m); panjang Jakarta Kota–Bogor 53,4 km dan Tanah Abang–Rangkasbitung 70,2 km.
- **Kendala:** graf rel OSM terputus di beberapa titik (Manggarai, Duri), sehingga jarak sepanjang rel tidak andal.
  Dipakai jarak garis lurus antarstasiun; pada ruas yang tersambung, rasio rel/garis lurus median 1,02.
- **Asumsi AI yang perlu Anda nilai:** kecepatan 45 km/jam, berhenti 1 menit, transit 10 menit (dapat diubah di dashboard). Tarif mengikuti skema Rp3.000 per 25 km + Rp1.000 per 10 km.
- **Kesalahan teknis yang diperbaiki:** Plotly 7 tidak lagi punya `Scattermapbox` (diganti `Scattermap`); nama bulan tampil dalam bahasa Inggris (diganti bahasa Indonesia).

### 3.5 Verifikasi oleh mahasiswa
- [ ] Tahap 3: pilih 1 daerah dari tiap cluster, baca profilnya di `hasil_cluster_2025.csv`, dan nilai apakah nama clusternya masuk akal. Hasil: `[ISI SENDIRI]`
- [ ] Tahap 3: nama cluster dan rekomendasi mana yang saya ubah, dan mengapa? `[ISI SENDIRI]`
- [ ] Tahap 2: hitung manual satu z-score dan satu jarak ke pusat cluster; pastikan daerah tersebut masuk ke pusat terdekat. Hasil: `[ISI SENDIRI]`
- [ ] Tahap 2: apakah saya setuju dengan k = 3? Alasan saya sendiri: `[ISI SENDIRI]`
- [ ] Buka 8 URL di `metadata_sumber.json`, pilih 2025, cocokkan minimal 5 wilayah per tabel. Atas permintaan saya (prompt 11), AI sudah mencocokkan 40 angka sampel dan seluruh sel; tuliskan apakah saya juga mengecek sendiri. Hasil: `[ISI SENDIRI]`
- [ ] Hitung manual satu contoh median, batas IQR, dan korelasi (misalnya di Excel). Hasil: `[ISI SENDIRI]`
- [ ] Baca setiap interpretasi: apakah didukung output? Bagian yang diubah: `[ISI SENDIRI]`
- [ ] Cocokkan bagian 7 notebook dengan materi Critical Thinking dari dosen. Perubahan: `[ISI SENDIRI]`

## 4. Critical Reflection

Ditulis sendiri oleh mahasiswa.
- Kontribusi AI: `[ISI SENDIRI]`
- Kesalahan atau keterbatasan output AI yang saya temukan: `[ISI SENDIRI]`
- Keputusan analitik yang saya ambil sendiri: `[ISI SENDIRI]`
- Hal yang saya pelajari: `[ISI SENDIRI]`

## 5. Perapian notebook dan environment (7 Desember 2026)

- Tool: Codex di ChatGPT; nama model tidak diverifikasi.
- Permintaan: memeriksa dependensi, melengkapi environment proyek, serta merapikan kode dan meringkas penjelasan notebook.
- Tindakan: menyalin paket lokal dengan versi yang sesuai ke `.venv` karena akses PyPI terblokir; memeriksa versi dan `pip check`; membuat kernel `uas-ast-krl`; menyederhanakan markdown dan memisahkan perintah kode yang sebelumnya satu baris.
- Ringkasan tujuan, keputusan analisis, dan keterbatasan tetap disertakan.
