# Catatan Temuan Skripsi (bahan penulisan)

Disusun 19 Des 2026 dari file di `final/`. Label: **[BUKTI]** = ada di file (disebut), **[DUGAAN]** = belum teruji. "belum terverifikasi" = angka dari catatan pemilik yang tidak ditemukan di file yang dibaca.

## 1. Ringkasan, tujuan, pertanyaan penelitian

Skripsi menilai **kecukupan data** (produktivitas BPS/Distanhor, iklim lokal CHIRPS/ERA5-Land, indeks Niño 3.4) untuk menganalisis keterhubungan El Niño dengan anomali produktivitas padi, jagung, dan cabai rawit di Jawa Barat. Prediksi (Ridge, EBM) adalah **instrumen evaluasi**, bukan tujuan. Data sintetis menguji penyebab keterbatasan. Dashboard adalah media penyajian. Spasial hanya dimensi kualitas data. Perubahan fokus dari judul awal **perlu disetujui pembimbing**.

Tujuan: menentukan apakah data riil cukup untuk mendeteksi hubungan ENSO–anomali produktivitas, dan faktor apa yang membatasinya.

- **PP1.** Apakah data riil (7–9 tahun yield per komoditas) menunjukkan sinyal prediktif iklim/ENSO di atas baseline rata-rata per wilayah?
- **PP2.** Faktor mana yang paling membatasi deteksi: jumlah tahun, kualitas target, kekasaran fitur, atau variasi spasial?
- **PP3.** Data seperti apa (tahun, kualitas, resolusi) yang cukup, dan berapa kekuatan sinyal minimum yang bisa dideteksi (MDE)?

## 2. Peta file

| Item | Fungsi |
|---|---|
| `01_data/real/` | Data mentah: yield 3 komoditas, iklim bulanan 3 potongan, `nino34.long.anom.csv`, `oni.csv` |
| `01_data/processed/` | `dataset_model_*`, `yield_anomaly_*`, `yield_anomaly_fold_*` (hasil audit dan windowing) |
| `01_data/synthetic/` | Paket dummy (hanya V0 dan V6, `p20_s0`) |
| `01_data/metadata/` | `sumber_data.md`, `manifest_data*.csv`, `manifest_kode_20261217.csv` |
| `02_audit/Audit_Preprocessing_Produktivitas_v5.ipynb` | Audit target; keluaran di `output_audit_produktivitas/` |
| `02_audit/Windowing_Iklim_Yield_Anomaly_v3.ipynb` | Fitur iklim/ENSO, `Layak_Model`; keluaran di `output_windowing/` |
| `03_diagnosis/Diagnosis_V3_Padi_Ridge.ipynb` | Diagnosis skill Ridge padi (H1–H5, permutasi, oracle) |
| `04_generator/generator_dummy.py` | Generator data sintetis V0–V6 |
| `04_generator/Generator_Data_Dummy_v1.ipynb` | Pembangkit paket dummy |
| `05_experiments/w2_core.py` | Model, mesin LOYO, bootstrap (modul bersama) |
| `05_experiments/Perbandingan_Model_v2.ipynb` | Eksperimen data riil |
| `05_experiments/Perbandingan_Model_Dummy_v1.ipynb` | Sapuan sintetis |
| `05_experiments/cek_identik.py` | Pembanding dua `ringkasan_metrik_utama.csv` |
| `08_results/real_evaluation/model_v2_filterfix/` | Hasil riil final (dengan filter `Layak_Model`) |
| `08_results/real_evaluation/model_v2/`, `model_v2_nofilter/`, `model_v2_cek/`, `model_v2_loglinear/` | Hasil lama, tanpa filter, uji identik, varian loglinear |
| `08_results/real_evaluation/perbandingan_filter.csv` | Sebelum vs sesudah filter |
| `08_results/analysis/sapuan_oni_v1/` | Sapuan sintetis (`hasil_sapuan.csv`, `tabel_gap`, `tabel_mde`, `tabel_penguraian_faktor`) |
| `08_results/diagnosis/v3_padi_ridge/` | Keluaran diagnosis |
| `07_dashboard/`, `06_analysis/` | Folder kosong |
| `_backup_20261219/` | Cadangan dua notebook sebelum edit |

## 3. Keputusan desain dan alasan

| Keputusan | Alasan |
|---|---|
| Ridge model utama, EBM pendamping, baseline REF = rata-rata anomali per wilayah (data latih) | Model hanya bermakna jika mengalahkan REF (v2, bagian 13). Model lain tetap di kode, nonaktif (`MODEL_OPSIONAL`) |
| Target anomali **linear**, dibentuk per fold tanpa tahun uji | Mencegah kebocoran lewat tren. Varian loglinear tersimpan terpisah. Tidak ada kolom penanda varian di file fold, jadi dijaga lewat konvensi |
| Evaluasi LOYO, unit inferensi = tahun | Baris dalam satu tahun tidak independen; hanya 7–9 tahun uji |
| `SEED=42`; bootstrap antar-tahun B=2000, CI 90% (persentil 5–95) | Semua di sel config |
| Metrik: Skill_vs_Nol, Skill_vs_REF (1 − SSE/SSE_ref), MAE, RMSE | Skill terhadap acuan lebih informatif daripada R² |
| `Ada_sinyal` = skill>0 **dan** batas bawah CI>0 **dan** menang di >50% tahun uji | Kriteria konservatif. Ambang efek minimum 0,02 direncanakan, **belum diterapkan** |
| Filter fold diiriskan dengan `Layak_Model` statis (`FILTER_LAYAK_MODEL=True`) | Baris yang dibuang di file statis harus ikut keluar di tiap fold (konsistensi) |
| Seed bootstrap per kombinasi: `(SEED + crc32("kom|model|fiturset|skenario")) % 2**32` | CI tidak bergeser jika daftar model berubah. Sudah ada di `w2_core.py` (baris ±247) |

## 4. Data riil: profil dan masalah kualitas

Baris layak statis (`Layak_Model`): padi 189, jagung 150, cabai 181 **[BUKTI: `laporan_filter_fold.csv`]**. Tahun layak: padi 7 (2015–2020, 2025), jagung 9, cabai 8 (2018–2025) **[BUKTI: `ringkasan_audit.csv`, `ringkasan_metrik_utama.csv`]**.

| Dimensi | Temuan | Status |
|---|---|---|
| Temporal | Padi tanpa 2021–2024; jagung tanpa 2023; hanya 1 tahun El Niño per komoditas (padi 2015, jagung 2015, cabai 2023) | [BUKTI: `ringkasan_audit.csv`; catatan v2 sel 13] |
| Temporal | Tahun 2025 padi dan 2024 jagung dari BPS (metodologi berbeda dari Distanhor), ditandai `TAHUN_SUMBER_BERBEDA` | [BUKTI: `sumber_data.md`] |
| Temporal | Iklim 1991–2025 punya 8 El Niño | **belum terverifikasi** (`enso_tahunan.csv` hanya 2000–2025: 5 El Niño = 2002, 2004, 2009, 2015, 2023) |
| Spasial | Varians target antar-tahun: padi 73,5%, jagung 29,4%, cabai 4,2% (antar-wilayah: 0,0 / 0,2 / 20,9%) | [BUKTI: `generator_dummy.py` baris 99–101]. Rentang "74–81 / 29–36 / ~4" **belum terverifikasi**. Audit memberi ukuran lain: variansi oleh tahun 60,5 / 14,0 / 4,0% |
| Spasial | Fitur iklim lokal 94–98% variasinya antar-tahun | **belum terverifikasi** (`profil_data_asli.py` tidak ada) |
| Kualitas target | Padi 2019 pergeseran seragam (60,5% variansi oleh tahun); nol: jagung 12, cabai 4; nol perlu konfirmasi: jagung 23, cabai 5; nilai rendah: jagung 3, cabai 7 | [BUKTI: `ringkasan_audit.csv`] |
| Kualitas target | Kota Bandung 2022 cabai: yield 152,22 identik lintas tahun; `Expected_Tidak_Wajar=True` dan `Layak_Model=False`. Sudah keluar **sebelum** irisan `Layak_Model` (jumlah 0 di sebelum dan sesudah) | [BUKTI: `yield_anomaly_fold_cabai_rawit.csv`, `dataset_model_cabai_rawit.csv`, `laporan_filter_fold.csv`; 4 dari 8 baris fold diperiksa] |
| Kualitas fitur | LST dan NDVI kosong di file iklim (bug ekstraksi GEE); fitur hanya CHIRPS/ERA5-Land + 2 fitur Niño | [BUKTI: `Iklim_Jabar_Bulanan_v2_*.csv`, `sumber_data.md`] |
| Kualitas fitur | Nino 3.4 PSL bukan ONI resmi CPC; detail HadISST/ERSSTv5 belum dikonfirmasi | [BUKTI: `sumber_data.md`] |

## 5. Hasil data riil (model_v2_filterfix)

Sumber: `08_results/real_evaluation/model_v2_filterfix/ringkasan_metrik_utama.csv`. CI = bootstrap 90% antar-tahun terhadap REF. Menang = tahun menang vs REF.

| Komoditas | Model | Fitur | n baris | Skill_vs_REF | CI bawah | CI atas | Menang | Ada_sinyal |
|---|---|---|---|---|---|---|---|---|
| Padi (7 th) | Ridge | ENSO saja | 189 | 0,001 | −0,022 | 0,013 | 4/7 | tidak |
| | Ridge | Iklim lokal | 189 | −0,055 | −0,143 | −0,008 | 3/7 | tidak |
| | Ridge | Iklim+ENSO | 189 | −0,298 | −0,464 | −0,009 | 2/7 | tidak |
| | EBM | ENSO saja | 189 | −0,380 | −1,042 | −0,075 | 3/7 | tidak |
| | EBM | Iklim lokal | 189 | −0,257 | −0,890 | 0,025 | 2/7 | tidak |
| | EBM | Iklim+ENSO | 189 | −0,318 | −0,811 | −0,101 | 1/7 | tidak |
| Jagung (9 th) | Ridge | ENSO saja | 144 | −0,102 | −0,213 | 0,009 | 5/9 | tidak |
| | Ridge | Iklim lokal | 144 | 0,083 | −0,016 | 0,164 | 6/9 | tidak |
| | Ridge | Iklim+ENSO | 144 | −0,175 | −0,278 | −0,008 | 4/9 | tidak |
| | EBM | ENSO saja | 144 | −0,137 | −0,292 | 0,004 | 3/9 | tidak |
| | EBM | Iklim lokal | 144 | **0,160** | **0,059** | 0,234 | 7/9 | **ya** |
| | EBM | Iklim+ENSO | 144 | 0,020 | −0,127 | 0,160 | 4/9 | tidak |
| Cabai (8 th) | Ridge | ENSO saja | 171 | 0,032 | −0,097 | 0,161 | 5/8 | tidak |
| | Ridge | Iklim lokal | 171 | 0,031 | −0,088 | 0,157 | 5/8 | tidak |
| | Ridge | Iklim+ENSO | 171 | 0,014 | −0,095 | 0,129 | 4/8 | tidak |
| | EBM | ENSO saja | 171 | 0,044 | −0,078 | 0,177 | 5/8 | tidak |
| | EBM | Iklim lokal | 171 | −0,002 | −0,142 | 0,126 | 4/8 | tidak |
| | EBM | Iklim+ENSO | 171 | 0,034 | −0,095 | 0,150 | 6/8 | tidak |

Catatan baca (tabel penuh dengan MAE, RMSE, Skill_vs_Nol ada di file sumber):

- **Padi [BUKTI]:** REF praktis setara Nol (Skill_vs_Nol REF 0,0001) karena varians antar-wilayah ≈ 0. Semua model berfitur tidak mengalahkan REF; Iklim+ENSO terburuk. Median per wilayah justru 0,062 (CI bawah 0,005; pembanding, bukan model). **[DUGAAN]** penyebabnya padi 2019 dan ekor berat target, bukan ketiadaan hubungan iklim.
- **Jagung [BUKTI]:** satu-satunya sinyal: EBM Iklim lokal (`keputusan.csv`). Ridge dengan fitur sama tidak lolos (CI bawah −0,016). ENSO saja dan Iklim+ENSO negatif di kedua model. **[DUGAAN]** sinyal bersifat nonlinier lewat iklim lokal, bukan ENSO langsung; perlu diuji dengan lebih banyak tahun.
- **Cabai [BUKTI]:** tidak ada sinyal. Skill vs REF kecil positif tetapi CI melintasi nol. REF lebih buruk daripada Nol (Skill_vs_REF Nol = +0,032), artinya rata-rata per wilayah sendiri tidak membantu.
- **Kestabilan [BUKTI]:** `metrik_per_tahun_utama.csv`, `tahun_enso_prediksi.csv`. Hanya 1 tahun El Niño per komoditas, jadi tidak ada klaim tentang El Niño.
- **CI [belum terverifikasi]:** `ringkasan_metrik_utama.csv` (02:36) lebih tua dari edit terakhir `w2_core.py` (02:45). CI di tabel kemungkinan memakai RNG lama (berurutan antar model). Titik skill tidak terpengaruh.

## 6. Pengaruh filter (perbandingan_filter.csv)

| Komoditas | Baris uji sebelum→sesudah | Baris fold sebelum→sesudah | Pergeseran maks \|ΔSkill_vs_REF\| | Perubahan Ada_sinyal |
|---|---|---|---|---|
| Padi | 189→189 | 1323→1323 | 0,000 | tidak ada |
| Jagung | 150→144 | 1397→1328 | 0,134 | 2 baris True→False |
| Cabai | 176→171 | 1418→1382 | 0,028 | tidak ada |

Dua baris jagung yang berubah **[BUKTI: `perbandingan_filter.csv`]**:

| Model | Fitur | Skill sebelum→sesudah | CI bawah sebelum→sesudah | Menang |
|---|---|---|---|---|
| Ridge | Iklim lokal | 0,106→0,083 | +0,040→−0,016 | 8→6 |
| EBM | Iklim+ENSO | 0,060→0,020 | +0,006→−0,127 | 7→4 |

Tidak ada baris False→True. Namun EBM Iklim lokal jagung (True di kedua kondisi) naik dari 0,078 ke 0,160.

**Tafsir [DUGAAN]:** sinyal jagung melemah untuk Ridge dan EBM Iklim+ENSO setelah baris tak layak keluar, jadi sebagian sinyal lama mungkin berasal dari baris bermasalah. EBM Iklim lokal bertahan, tetapi satu tahun El Niño, 9 tahun uji, dan CI lebar membuat ini hipotesis, bukan temuan. Catatan: `Pasangan_WT_unik_sesudah` jagung 150 dan cabai 179 (dari 181 layak): 2 baris cabai gugur oleh syarat lain (tren/target/fitur).

Caveat metodologis **[DUGAAN]**: target fold (`yield_anomaly_fold_*`) dibuat oleh notebook audit dan tren Expected-nya bisa dihitung dengan baris yang sekarang disaring, sehingga target belum dihitung ulang dari data terfilter.

## 7. Eksperimen sintetis

**Desain [BUKTI: `generator_dummy.py`, notebook dummy].** X = fitur iklim/ENSO riil 1992–2025 (34 tahun); Y sintetis. Versi: V0 replika, V1 tahun lengkap 2015–2025, V2a/b/c (15/25/34 tahun), V3 bersih (tahun ril), V4 spasial, V5 34 tahun bersih, V6 ideal (34 tahun + bersih + fitur lokal sintetik). Pangsa sinyal iklim 0/0,05/0,10/0,20/0,40. Seed sapuan 0–2 (3 seed). Model tetap untuk gap: Bayes FE, Iklim+ENSO (sel 20 notebook dummy), bukan Ridge.

**Hasil yang ada [BUKTI: `tabel_penguraian_faktor.csv`, `tabel_gap.csv`, `tabel_mde.csv`, pangsa 0,20, 3 seed]:**

| Faktor | Padi dSkill | Jagung dSkill | Cabai dSkill |
|---|---|---|---|
| Volume tahun (V0→V2c) | +1,139 | +0,002 | +0,117 |
| Kualitas, tahun ril (V0→V3) | −1,842 | −0,132 | −0,026 |
| Kualitas, 34 tahun (V2c→V5) | +0,078 | +0,002 | +0,017 |
| Spasial, tahun ril (V3→V4) | +2,361 | +0,270 | +0,170 |
| Spasial, 34 tahun (V5→V6) | +0,157 | +0,152 | +0,185 |
| Semua (V0→V6) | +1,374 | +0,157 | +0,319 |

- Skill V6 (pangsa 0,20): padi 0,232, jagung 0,264, cabai 0,281; daya 1,0 di ketiganya. Plafon oracle V6: 0,365 / 0,373 / 0,389.
- MDE (pangsa terkecil dengan daya ≥ 0,8 pada grid): cabai V2b 0,4, V2c 0,2, V5 0,2; jagung V2a 0,4, V5 0,4; padi dan versi lain kosong (tidak tercapai di grid ≤ 0,4). Tabel mini; definisi sel kosong dan kolom `FP_semua` **belum terverifikasi**.
- Pembersihan target (V0→V3) menurunkan skill, bukan menaikkan. Diagnosis padi (H1–H5, `03_diagnosis`) dibuat untuk menjelaskan ini. Hasil rinci belum dirangkum di catatan ini.

**Temuan urutan pengaruh [DUGAAN, bergantung asumsi generator]:** perusak terbesar = guncangan antar-tahun yang tak dijelaskan; lalu outlier/patahan; lalu fitur kasar dan deret pendek; kovariat statis kecil; model fleksibel (RF) paling rugi pada data buruk; plafon skill ±0,07 saat guncangan tahun dominan. Hanya urutan yang dipercaya, bukan besaran. Plafon ±0,07 **belum terverifikasi** (angka plafon di `tabel_gap` berbeda: −0,16 sampai 0,39 tergantung versi).

**Keterbatasan:**
- Hanya 3 seed (target ≥ 20); E1 (laju positif palsu) dan E2 (daya/MDE) belum penuh.
- EBM belum dijalankan di sintetis.
- Sapuan dummy untuk data riil belum memakai filter `Layak_Model`.
- Hanya V0 dan V6 tersimpan sebagai paket; versi lain dibangkitkan ulang oleh generator (belum diuji).

## 8. Ringkasan label temuan

| Temuan | Label | Sumber |
|---|---|---|
| Padi: tak ada model berfitur yang mengalahkan REF | BUKTI | `ringkasan_metrik_utama.csv` |
| Jagung: hanya EBM Iklim lokal ber-sinyal | BUKTI | `keputusan.csv` |
| Cabai: tak ada sinyal; REF lebih buruk dari Nol | BUKTI | `ringkasan_metrik_utama.csv` |
| ENSO saja tidak membantu di ketiga komoditas | BUKTI | `ringkasan_metrik_utama.csv` |
| Filter mengubah 2 baris Ada_sinyal jagung, padi tak berubah | BUKTI | `perbandingan_filter.csv` |
| Sinyal jagung berasal dari iklim lokal nonlinier | DUGAAN | belum diuji |
| Sinyal jagung lama sebagian artefak baris bermasalah | DUGAAN | belum diuji |
| Kegagalan padi karena 2019 dan ekor berat | DUGAAN | audit mendukung, belum diuji langsung |
| Volume tahun dan kualitas target menentukan daya | BUKTI (sintetis) | `tabel_penguraian_faktor.csv` |
| Urutan pengaruh faktor | DUGAAN | bergantung generator |

## 9. Keterbatasan dan yang tidak boleh diklaim

- Pangsa sintetis 20% **bukan** estimasi dampak nyata El Niño; ia hanya skala uji.
- Tidak ada klaim kausal. Hanya ada 1 tahun El Niño per komoditas.
- Skill di atas nol tanpa CI>0 dan mayoritas tahun menang bukan sinyal.
- Skor sapuan sintetis memakai Bayes FE dan 3 seed; belum bisa dijadikan MDE final.
- Hasil jagung EBM adalah satu dari 18 kombinasi (komoditas × model × fitur) tanpa koreksi uji berganda.
- Angka CI di filterfix kemungkinan memakai seed lama (lihat bagian 5).
- Data BPS 2025/2024 dan nilai nol belum dikonfirmasi ke sumber.

## 10. Status 17 butir dan pekerjaan tersisa

Skor audit 19 Des: **3 SUDAH, 10 SEBAGIAN, 4 BELUM**. Sejak audit: butir 1 maju (Ridge/EBM/REF ditetapkan di config), butir 12 maju (filter fold + Layak_Model + cek Kota Bandung), butir 3 maju (filterfix). Belum dihitung ulang resmi.

| No | Butir | Status audit | Perkembangan |
|---|---|---|---|
| 1 | Model utama/pendamping/baseline di kode | SEBAGIAN | kode selesai, tinggal dokumentasi |
| 2 | Metrik final | SUDAH | |
| 3 | Hasil 3 komoditas + CI | SEBAGIAN | filterfix ada; CI perlu dijalankan ulang |
| 4 | Per tahun, kestabilan | SUDAH | |
| 5 | Versi sintetis dibangkitkan ulang | SEBAGIAN | belum diuji |
| 6 | Jumlah seed | SEBAGIAN | masih 3 |
| 7 | Isolasi satu faktor | SEBAGIAN | V5→V6 sudah di tabel faktor |
| 8 | E1/E2 penuh | SEBAGIAN | tabel mini |
| 9 | EBM di sintetis | SEBAGIAN | belum |
| 10 | Kelengkapan per wilayah | SUDAH | |
| 11 | Profil temporal/spasial fitur | BELUM | `profil_data_asli.py` belum ada |
| 12 | Diagnosis target + filter konsisten | SEBAGIAN | filter diimplementasi; hasil filterfix ada |
| 13 | Temuan data ↔ simulasi | SEBAGIAN | |
| 14 | Kelayakan data riil | BELUM | bahan ada (bagian 5–6) |
| 15 | Faktor pembatas | SEBAGIAN | |
| 16 | Rekomendasi data | BELUM | |
| 17 | Dashboard | BELUM | folder kosong |

Pekerjaan berurutan (usaha: K kecil ≤½ hari, S sedang ≤2 hari, B besar >2 hari):
1. Jalankan ulang filterfix dengan seed per kombinasi, lalu bekukan config. (K)
2. Profil temporal vs spasial fitur riil (`profil_data_asli.py`) untuk menutup butir 11 dan memverifikasi 94–98%. (S)
3. Sapuan sintetis: seed ≥ 20, Ridge sebagai model tetap, E1/E2 penuh, MDE penuh. (B)
4. EBM pada skenario sintetis terpilih; terapkan filter `Layak_Model` pada jalur riil di dummy. (S)
5. Terapkan dan laporkan ambang efek minimum 0,02. (K)
6. Rumuskan kelayakan, faktor pembatas, rekomendasi data (butir 14–16). (S)
7. Konfirmasi BPS (padi 2019, nol dan nilai rendah, 2025/2024). (S, tergantung pihak luar)
8. Ekstraksi ulang LST/NDVI lalu windowing ulang. (B)
9. Dashboard minimal. (B)
10. Draf bab. (B)

## 11. Urutan menjalankan ulang (reproduksi)

1. Siapkan lingkungan (`09_documentation/lingkungan.txt`; scikit-learn ≥1.5, scipy, pandas, interpret; pygam opsional).
2. `02_audit/Audit_Preprocessing_Produktivitas_v5.ipynb` → `output_audit_produktivitas/`.
3. `02_audit/Windowing_Iklim_Yield_Anomaly_v3.ipynb` → salin `dataset_model_*`, `yield_anomaly_*` ke `01_data/processed/`.
4. (Opsional) `03_diagnosis/Diagnosis_V3_Padi_Ridge.ipynb`.
5. `04_generator/Generator_Data_Dummy_v1.ipynb` untuk paket dummy.
6. `05_experiments/Perbandingan_Model_v2.ipynb`: jalankan dari folder yang memuat `01_data`. Keluaran ke `model_v2_filterfix/` (dengan `FILTER_LAYAK_MODEL=True`).
7. Uji identik: `FILTER_LAYAK_MODEL=False`, keluaran ke folder lain, lalu `python cek_identik.py model_v2/ringkasan_metrik_utama.csv <folder_uji>/ringkasan_metrik_utama.csv`. CI akan berbeda karena seed per kombinasi (disengaja); abaikan kolom CI.
8. `05_experiments/Perbandingan_Model_Dummy_v1.ipynb` untuk sapuan sintetis (lama; hasil bertahap di `hasil_sapuan.csv`).
9. Bandingkan `model_v2` dengan `model_v2_filterfix` untuk bagian 6.

## 12. Pertanyaan terbuka untuk pembimbing

1. Apakah perubahan fokus (kecukupan data, bukan prediksi) dan judul disetujui?
2. Apakah 1 tahun El Niño per komoditas cukup untuk klaim apa pun, atau hanya untuk evaluasi kecukupan?
3. Tahun BPS 2025 (padi) dan 2024 (jagung) dipertahankan atau dikeluarkan karena metodologi berbeda?
4. Apakah filter `Layak_Model` boleh dijadikan hasil utama, dan bagaimana menangani target fold yang belum dihitung ulang?
5. Berapa seed dan grid pangsa yang dianggap cukup untuk MDE?
6. Perlu koreksi uji berganda untuk hasil jagung EBM?
7. Apakah ekstraksi ulang LST/NDVI wajib, atau cukup dicatat sebagai keterbatasan?
8. Cakupan dashboard yang diharapkan (halaman apa)?
