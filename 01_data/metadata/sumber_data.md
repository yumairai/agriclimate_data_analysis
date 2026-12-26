# Sumber Data

## Produktivitas (target)
| Komoditas | Sumber dan periode |
|---|---|
| Padi | Distanhor 2015-2020; BPS 2025 |
| Jagung | Distanhor 2015-2022; BPS 2024 |
| Cabai rawit | Distanhor 2018-2025 |

Catatan:
- Padi tidak memiliki data 2021-2024, dan jagung tidak memiliki 2023.
- Tahun dari BPS (padi 2025, jagung 2024) berasal dari sumber dan metodologi
  yang berbeda dari Distanhor. Ditandai di audit sebagai TAHUN_SUMBER_BERBEDA.
- Nama lengkap instansi, tanggal perolehan, dan satuan: [isi]
- File: Produktivitas {Padi, Jagung, Cabai Rawit} Lengkap.csv

## Iklim bulanan per kabupaten/kota (fitur)
Diekstraksi dengan Google Earth Engine (skrip: ekstraksi_iklim_gee_v2.js),
27 kabupaten/kota Jawa Barat, 1991-2025, dalam tiga potongan
(1991-2000, 2001-2012, 2013-2025). Tanggal ekstraksi: [isi].

| Variabel | Sumber |
|---|---|
| Curah hujan, hari hujan (>= 1 mm), hujan harian maksimum | CHIRPS harian (UCSB-CHG/CHIRPS/DAILY) |
| Suhu 2 m, kelembapan tanah (lapisan 1), PET | ERA5-Land bulanan (ECMWF/ERA5_LAND/MONTHLY_AGGR) |
| LST siang, NDVI | MODIS MOD11A2 dan MOD13A2 (kolom kosong pada file hasil ekspor, tidak dipakai) |

Pengolahan:
- Batas wilayah: FAO GAUL 2025 level 2 (filter GAUL1_NAME = Jawa Barat).
- Rata-rata hanya pada area lahan pertanian (ESA WorldCover v200, kelas Cropland,
  sel dengan fraksi cropland >= 0,10) pada skala 500 m. Bila suatu wilayah tidak
  punya sel pertanian, dipakai rata-rata seluruh wilayah (kolom Pakai_Mask = 0).
- PET dari ERA5-Land bertanda negatif, diubah menjadi mm positif.
- File: Iklim_Jabar_Bulanan_v2_{1991_2000, 2001_2012, 2013_2025}.csv

## ENSO
- Niño 3.4 anomali bulanan, NOAA PSL (https://psl.noaa.gov/data/timeseries/month/).
- Kode nilai hilang: -99.99.
- File: nino34.long.anom.csv. Tanggal unduh: 01/10/2026
- Catatan: ini indeks bulanan dari PSL, bukan ONI resmi NOAA CPC
  (rata-rata bergulir 3 bulan). Rinciannya (HadISST atau ERSSTv5) perlu diverifikasi
  pada halaman sumber sebelum ditulis di Bab III.