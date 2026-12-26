# Evaluasi Kecukupan Data untuk Analisis Dampak ENSO terhadap Anomali Produktivitas (Jawa Barat)

## Tujuan
[1-2 kalimat: mengevaluasi apakah data produktivitas dan iklim yang ada memadai
untuk mendeteksi hubungan ENSO dengan anomali produktivitas padi, jagung, cabai rawit.]

## Struktur folder
- 00_references   arsip versi lama (jangan dijalankan dari sini)
- 01_data         real (mentah, jangan diubah), processed (olahan), synthetic (dummy), metadata
- 02_audit        audit produktivitas dan windowing iklim
- 03_diagnosis    diagnosis pipeline (Ridge V3 Padi)
- 04_generator    generator data semi-sintetis
- 05_experiments  eksperimen model (data ril dan dummy)
- 06_analysis     analisis hasil (daya deteksi, MDE, plafon)
- 07_dashboard    dashboard
- 08_results      semua keluaran, dipisah per jenis, dengan tanggal
- 09_documentation  dokumen ini, log keputusan, lingkungan

## Urutan menjalankan
1. 02_audit/Audit_Preprocessing_Produktivitas_v5.ipynb
2. 02_audit/Windowing_Iklim_Yield_Anomaly_v3.ipynb  -> salin keluaran ke 01_data/processed
3. 03_diagnosis/[notebook diagnosis]
4. 04_generator/Generator_Data_Dummy_v1.ipynb
5. 05_experiments/[notebook perbandingan]
6. 06_analysis/[notebook analisis]

## Lingkungan
Python [3.12.x]. Daftar paket: lingkungan.txt. Seed: [42 untuk model; seed generator per skenario].

## Data
Lihat 01_data/metadata (manifest_data.csv, sumber_data.md, kamus_fitur.csv).

## Versi
generator_dummy.py: [v1, hash di manifest_kode.csv]
Hasil eksplorasi awal: 08_results/analysis/sapuan_awal_v1

## Status
[yang sudah selesai / sedang dikerjakan]