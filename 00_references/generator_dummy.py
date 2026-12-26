# -*- coding: utf-8 -*-
"""
generator_dummy.py
==================
Generator data dummy SEMI-SINTETIK untuk skripsi:
"Dampak El Nino terhadap anomali produktivitas padi, jagung, cabai rawit di Jawa Barat".

Prinsip
-------
* X (fitur iklim dan ENSO) = NYATA. Dihitung ulang dari file iklim bulanan dan Nino 3.4 milikmu,
  dengan windowing yang sama seperti notebook Windowing v3 (z-score terhadap klimatologi 1991-2020).
  Tahun yang tersedia untuk target: 1992-2025 (butuh Okt-Des t-1 dan Nino t-1), yaitu 34 tahun.
* Y (anomali produktivitas) = SINTETIK, dengan komponen yang diketahui:
      anomali = EFEK_IKLIM + guncangan_tahun + efek_wilayah(AR1) + komponen_spasial + derau
  Besar efek iklim diatur lewat `pangsa` (0 = tanpa sinyal).
* Yield mentah dibangkitkan dari tren linear per wilayah x (1 + anomali). Lalu file fold dihitung
  dengan metode Expected yang sama seperti pipeline-mu (tren linear OLS tanpa tahun uji), sehingga
  Jumlah_Data_Tren, Leverage, dan Expected_Tidak_Wajar ikut realistis.
* Hasil: dataset_model_<nm>.csv, yield_anomaly_fold_<nm>.csv (siap masuk notebook v2) dan
  kunci_jawaban_<nm>.csv (komponen sebenarnya, TIDAK untuk model).

Definisi `pangsa`
-----------------
Porsi varians komponen iklim terhadap varians gabungan (iklim + non-iklim bebas artefak) pada
populasi 34 tahun x 27 wilayah. Koefisien efek tetap untuk semua versi, jadi versi dengan
sedikit tahun/El Nino akan "melihat" efek yang lebih kecil, seperti pada data sungguhan.

Catatan jujur
-------------
Efek iklim DITANAM. Hasil simulasi menjawab "data seperti apa yang cukup untuk mendeteksi efek
sebesar itu", bukan "apakah El Nino benar-benar berpengaruh".
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

# ----------------------------------------------------------------------------
# KONSTANTA
# ----------------------------------------------------------------------------
BASE_KLIM = (1991, 2020)
AMBANG_ENSO = 0.5
Z_BASAH, Z_KERING = 1.0, -1.0
TAHUN_PANEL = list(range(1992, 2026))          # tahun target yang windownya lengkap

KODE_WILAYAH = {
    "BOGOR": 3201, "SUKABUMI": 3202, "CIANJUR": 3203, "BANDUNG": 3204, "GARUT": 3205,
    "TASIKMALAYA": 3206, "CIAMIS": 3207, "KUNINGAN": 3208, "CIREBON": 3209, "MAJALENGKA": 3210,
    "SUMEDANG": 3211, "INDRAMAYU": 3212, "SUBANG": 3213, "PURWAKARTA": 3214, "KARAWANG": 3215,
    "BEKASI": 3216, "BANDUNG BARAT": 3217, "PANGANDARAN": 3218, "KOTA BOGOR": 3271,
    "KOTA SUKABUMI": 3272, "KOTA BANDUNG": 3273, "KOTA CIREBON": 3274, "KOTA BEKASI": 3275,
    "KOTA DEPOK": 3276, "KOTA CIMAHI": 3277, "KOTA TASIKMALAYA": 3278, "KOTA BANJAR": 3279,
}
WILAYAH = sorted(KODE_WILAYAH, key=lambda w: KODE_WILAYAH[w])

KOMODITAS = ["Padi", "Jagung", "Cabai Rawit"]
NAMA = {"Padi": "padi", "Jagung": "jagung", "Cabai Rawit": "cabai_rawit"}

FITUR_RIL = {
    "Padi": ["Hujan_B0", "Hujan_B1", "SM_B3", "PET_B3", "Nino_JJASON_t", "Nino_JJASON_tm1"],
    "Jagung": ["Hujan_B1", "Hujan_B3", "SM_B3", "PET_B3", "Nino_JJASON_t", "Nino_JJASON_tm1"],
    "Cabai Rawit": ["BulanBasah_Tahun", "BulanKering_Tahun", "HujanZ_Max_Tahun", "SM_Min_Tahun",
                    "Nino_JJASON_t", "Nino_JJASON_tm1"],
}
# Fitur SINTETIK untuk versi "spasial": dua pengukuran berderau dari satu pemicu lokal yang
# benar-benar berbeda antar wilayah (menggantikan iklim beresolusi lebih tinggi).
FITUR_SPASIAL = ["HujanLokal_Sintetik", "KelembabanLokal_Sintetik"]

TAHUN_RIL = {
    "Padi": [2015, 2016, 2017, 2018, 2019, 2020, 2025],
    "Jagung": [2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2024],
    "Cabai Rawit": [2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025],
}

# Parameter kalibrasi kasar terhadap data ril (lihat PROFIL_RIL). Satuan: persen anomali.
#  sd_tahun   : guncangan tahun bersama non-iklim (diluar patahan)
#  sd_wilayah : efek wilayah persisten AR(1) (phi = ar)
#  sd_resid   : derau wilayah x tahun (termasuk komponen spasial s_frac)
#  df_ekor    : derajat bebas t-student untuk derau (kecil = ekor berat)
PROFIL = {
    "Padi": dict(sd_tahun=3.5, sd_wilayah=0.0, ar=0.6, sd_resid=5.4, df_ekor=40, p_outlier=0.0,
                 het_luas=0.0, patahan={2019: 0.17}, p_hilang_kota=0.0, p_hilang_kab=0.0,
                 imputasi={}, level=(50.0, 70.0), tren=(0.003, 0.010), s_frac=0.30),
    "Jagung": dict(sd_tahun=5.0, sd_wilayah=2.0, ar=0.6, sd_resid=11.8, df_ekor=5, p_outlier=0.0,
                   het_luas=0.15, patahan={}, p_hilang_kota=0.75, p_hilang_kab=0.03,
                   imputasi={2022: 0.30, 2024: 0.30}, level=(45.0, 75.0), tren=(0.003, 0.012), s_frac=0.30),
    "Cabai Rawit": dict(sd_tahun=3.5, sd_wilayah=8.0, ar=0.5, sd_resid=33.0, df_ekor=3.5, p_outlier=0.03,
                        het_luas=0.80, patahan={}, p_hilang_kota=0.35, p_hilang_kab=0.02,
                        imputasi={}, level=(40.0, 90.0), tren=(0.000, 0.015), s_frac=0.30),
}
HETEROGEN_RESPONS = 0.25     # CV koefisien respons iklim antar wilayah (semua komoditas)
DERAU_UKUR_LOKAL = 0.5       # SD derau pengukuran fitur spasial sintetik

# Profil data ril (dihitung dari tiga dataset_model ril, baris Layak_Model) untuk kalibrasi
PROFIL_RIL = {
    "Padi": dict(n_layak=189, sd=8.63, antar_tahun=73.5, antar_wilayah=0.0, kurtosis=1.0),
    "Jagung": dict(n_layak=150, sd=10.58, antar_tahun=29.4, antar_wilayah=0.2, kurtosis=1.7),
    "Cabai Rawit": dict(n_layak=181, sd=29.20, antar_tahun=4.2, antar_wilayah=20.9, kurtosis=5.7),
}

# Versi data: nama -> (fungsi tahun(kom), kualitas, spasial)
_SEMUA = list(range(1992, 2026))
VERSI = {
    "V0_replika":       (lambda k: TAHUN_RIL[k], "ril", False),
    "V1_tahun_lengkap": (lambda k: list(range(2015, 2026)), "ril", False),
    "V2a_15thn":        (lambda k: list(range(2011, 2026)), "ril", False),
    "V2b_25thn":        (lambda k: list(range(2001, 2026)), "ril", False),
    "V2c_34thn":        (lambda k: _SEMUA, "ril", False),
    "V3_bersih":        (lambda k: TAHUN_RIL[k], "bersih", False),
    "V4_spasial":       (lambda k: TAHUN_RIL[k], "ril", True),
    "V5_34thn_bersih":  (lambda k: _SEMUA, "bersih", False),
    "V6_ideal":         (lambda k: _SEMUA, "bersih", True),
}
KETERANGAN_VERSI = {
    "V0_replika": "tahun, kualitas, dan fitur seperti data ril",
    "V1_tahun_lengkap": "rentang 2015-2025 lengkap (tanpa celah tahun)",
    "V2a_15thn": "15 tahun (2011-2025)",
    "V2b_25thn": "25 tahun (2001-2025)",
    "V2c_34thn": "34 tahun (1992-2025)",
    "V3_bersih": "tahun ril, target bersih (tanpa patahan, hilang, imputasi, ekor berat)",
    "V4_spasial": "tahun ril + 2 fitur lokal sintetik yang membedakan wilayah",
    "V5_34thn_bersih": "34 tahun + target bersih",
    "V6_ideal": "34 tahun + target bersih + fitur lokal sintetik",
}


# ----------------------------------------------------------------------------
# BAGIAN 1: FITUR IKLIM NYATA (meniru notebook Windowing v3)
# ----------------------------------------------------------------------------
def _baca_csv(path, **kw):
    with open(path, encoding="utf-8-sig") as f:
        header = f.readline()
    sep = max([";", "\t", ",", "|"], key=header.count)
    return pd.read_csv(path, sep=sep, encoding="utf-8-sig", **kw)


def _norm(nama):
    nama = re.sub(r"\s+", " ", str(nama)).strip().upper()
    return re.sub(r"^KABUPATEN\s+", "", nama)


def _cari(folders, pola):
    ketemu = []
    for fo in folders:
        fo = Path(fo)
        if fo.exists():
            ketemu += sorted(fo.glob(pola))
    unik = []
    for p in ketemu:
        if p.resolve() not in [u.resolve() for u in unik]:
            unik.append(p)
    return unik


def _baca_nino(path):
    mentah = pd.read_csv(path, sep=";", dtype=str, encoding="utf-8-sig").iloc[:, :2].copy()
    mentah.columns = ["t", "v"]
    teks = mentah["t"].astype(str).str.strip()
    tgl = pd.to_datetime(teks, format="%Y-%m-%d", errors="coerce")
    tgl = tgl.fillna(pd.to_datetime(teks, format="%d/%m/%Y", errors="coerce"))
    vt = mentah["v"].astype(str).str.strip()
    nilai = pd.to_numeric(vt, errors="coerce")
    nilai[vt.str.count(r"\.") > 1] = np.nan          # mis. -9.999.000
    nilai[nilai <= -90] = np.nan                      # mis. -99.99
    s = pd.DataFrame({"tgl": tgl, "v": nilai}).dropna(subset=["tgl"])
    s["Idx"] = s["tgl"].dt.year * 12 + s["tgl"].dt.month - 1
    return s.drop_duplicates("Idx").set_index("Idx")["v"].sort_index()


def hitung_panel_fitur(folder_cari, pola_iklim="Iklim_Jabar_Bulanan_v2_*.csv", pola_nino="nino34*.csv"):
    """Mengembalikan (X, crop_frac). X: index (W, Tahun) berisi semua fitur ril + Fase_ENSO."""
    f_iklim = _cari(folder_cari, pola_iklim)
    f_nino = _cari(folder_cari, pola_nino)
    if not f_iklim:
        raise FileNotFoundError(f"File iklim '{pola_iklim}' tidak ditemukan di {[str(x) for x in folder_cari]}")
    if len(f_nino) != 1:
        raise FileNotFoundError(f"Pola '{pola_nino}' harus cocok dengan tepat 1 file; ketemu {len(f_nino)}")
    d = pd.concat([_baca_csv(f) for f in f_iklim], ignore_index=True)
    d["W"] = d["Kabupaten_Kota"].map(_norm)
    d["Tahun"], d["Bulan"] = pd.to_numeric(d["Tahun"]).astype(int), pd.to_numeric(d["Bulan"]).astype(int)
    d = d.drop_duplicates(["W", "Tahun", "Bulan"])
    tdk = sorted(set(d["W"]) - set(KODE_WILAYAH))
    if tdk:
        raise ValueError(f"Wilayah iklim tak dikenal: {tdk}")
    d["Idx"] = d["Tahun"] * 12 + d["Bulan"] - 1
    crop = d.groupby("W")["Crop_Frac"].mean().reindex(WILAYAH) if "Crop_Frac" in d.columns else \
        pd.Series(0.15, index=WILAYAH)

    kolom = {"Hujan": "Curah_Hujan_mm", "SM": "Soil_Moisture", "PET": "PET_mm"}
    Z = {}
    for var, c in kolom.items():
        a, b = BASE_KLIM
        k = d[d["Tahun"].between(a, b)].groupby(["W", "Bulan"])[c].agg(Rata2="mean", Std="std", N="count").reset_index()
        k.loc[(k["N"] < 15) | (k["Std"] < 1e-9), ["Rata2", "Std"]] = np.nan
        m = d[["W", "Bulan", "Idx", c]].merge(k[["W", "Bulan", "Rata2", "Std"]], on=["W", "Bulan"], how="left")
        m["z"] = (m[c] - m["Rata2"]) / m["Std"]
        Z[var] = m.pivot(index="W", columns="Idx", values="z").reindex(WILAYAH)

    def idx(t, seg):
        return [(t + off) * 12 + (mm - 1) for off, m1, m2 in seg for mm in range(m1, m2 + 1)]

    def agg(sub, how):
        ok = sub.notna().all(axis=1)
        if how == "mean": r = sub.mean(axis=1)
        elif how == "min": r = sub.min(axis=1)
        elif how == "max": r = sub.max(axis=1)
        elif how == "n_basah": r = (sub > Z_BASAH).sum(axis=1).astype(float)
        elif how == "n_kering": r = (sub < Z_KERING).sum(axis=1).astype(float)
        return r.where(ok)

    blok = {"B0": [(-1, 10, 12)], "B1": [(0, 1, 3)], "B3": [(0, 7, 10)], "TAHUN": [(0, 1, 12)]}
    spek = [("Hujan_B0", "Hujan", "B0", "mean"), ("Hujan_B1", "Hujan", "B1", "mean"),
            ("Hujan_B3", "Hujan", "B3", "mean"), ("SM_B3", "SM", "B3", "mean"), ("PET_B3", "PET", "B3", "mean"),
            ("BulanBasah_Tahun", "Hujan", "TAHUN", "n_basah"), ("BulanKering_Tahun", "Hujan", "TAHUN", "n_kering"),
            ("HujanZ_Max_Tahun", "Hujan", "TAHUN", "max"), ("SM_Min_Tahun", "SM", "TAHUN", "min")]
    nino = _baca_nino(f_nino[0])
    rows = []
    for t in TAHUN_PANEL:
        f = pd.DataFrame(index=WILAYAH)
        for nama, var, bl, how in spek:
            f[nama] = agg(Z[var].reindex(columns=idx(t, blok[bl])), how)
        for nama, seg in {"Nino_JJASON_t": [(0, 6, 11)], "Nino_JJASON_tm1": [(-1, 6, 11)]}.items():
            v = nino.reindex(idx(t, seg))
            f[nama] = float(v.mean()) if v.notna().all() else np.nan
        f.insert(0, "Tahun", t)
        f.index.name = "W"
        rows.append(f.reset_index())
    X = pd.concat(rows, ignore_index=True)
    X["Fase_ENSO"] = np.where(X["Nino_JJASON_t"] >= AMBANG_ENSO, "El Nino",
                              np.where(X["Nino_JJASON_t"] <= -AMBANG_ENSO, "La Nina", "Netral"))
    if X.drop(columns=["Fase_ENSO"]).isna().any().any():
        kosong = X.columns[X.isna().any()].tolist()
        raise ValueError(f"Fitur ril kosong pada tahun panel 1992-2025: {kosong}")
    return X.set_index(["W", "Tahun"]), crop


# ----------------------------------------------------------------------------
# BAGIAN 2: FUNGSI STRES IKLIM (mekanisme yang DITANAM)
# ----------------------------------------------------------------------------
def _relu(x):
    return np.maximum(x, 0.0)


def stres_iklim(kom, Fz):
    """Nilai negatif = kerugian. Fz: dict fitur -> array terstandar (wilayah x tahun)."""
    if kom == "Padi":      # kekeringan awal tanam (B0) dan kemarau (SM_B3); sedikit untung bila basah
        D = -(0.5 * Fz["Hujan_B0"] + 0.5 * Fz["SM_B3"])
        return -_relu(D - 0.25) + 0.25 * _relu(-D - 0.5)
    if kom == "Jagung":    # kemarau (B3) + hujan awal (B1) rendah
        D = -(0.6 * Fz["Hujan_B3"] + 0.4 * Fz["SM_B3"])
        return -_relu(D - 0.25) - 0.4 * _relu(-Fz["Hujan_B1"] - 0.5)
    # Cabai: stres kering dan stres basah (penyakit), tanah sangat kering
    return (-0.6 * _relu(Fz["BulanKering_Tahun"] - 0.3) - 0.4 * _relu(Fz["BulanBasah_Tahun"] - 0.8)
            - 0.3 * _relu(-Fz["SM_Min_Tahun"] - 0.5))


# ----------------------------------------------------------------------------
# BAGIAN 3: UTILITAS TREN (Expected) DAN PROFIL
# ----------------------------------------------------------------------------
def _ols(xv, yv, xq):
    """Tren linear OLS pada titik valid; mengembalikan (expected, leverage) di titik xq."""
    n = len(xv)
    if n < 2:
        return np.full(len(xq), np.nan), np.full(len(xq), np.nan)
    xb, yb = xv.mean(), yv.mean()
    sxx = float(((xv - xb) ** 2).sum())
    slope = float(((xv - xb) * (yv - yb)).sum() / sxx) if sxx > 0 else 0.0
    exp = yb + slope * (xq - xb)
    lev = 1.0 / n + (xq - xb) ** 2 / sxx if (n >= 3 and sxx > 0) else np.full(len(xq), np.nan)
    return exp, lev


def _tidak_wajar(exp, n, yv):
    med = float(np.median(yv)) if len(yv) else np.nan
    bad = ~np.isfinite(exp) | (exp <= 0) | (n < 3)
    if np.isfinite(med) and med > 0:
        bad = bad | (exp < 0.4 * med) | (exp > 2.5 * med)
    return bad


def profil_target(dataset_model):
    """Statistik target untuk dibandingkan dengan PROFIL_RIL (baris Layak_Model)."""
    d = dataset_model[dataset_model["Layak_Model"].astype(str).str.lower() == "true"]
    d = d[d["Yield_Anomaly"].notna()]
    y = d["Yield_Anomaly"]
    ym = d.groupby("Tahun")["Yield_Anomaly"].transform("mean")
    rm = d.groupby("Kabupaten_Kota")["Yield_Anomaly"].transform("mean")
    return dict(n_layak=int(len(d)), sd=float(y.std()), antar_tahun=float(100 * ym.var() / y.var()),
                antar_wilayah=float(100 * rm.var() / y.var()), kurtosis=float(y.kurt()))


# ----------------------------------------------------------------------------
# BAGIAN 4: GENERATOR
# ----------------------------------------------------------------------------
class GeneratorDummy:
    def __init__(self, folder_cari=(".",), pola_iklim="Iklim_Jabar_Bulanan_v2_*.csv", pola_nino="nino34*.csv"):
        self.X, self.crop = hitung_panel_fitur([Path(f) for f in folder_cari], pola_iklim, pola_nino)
        self.tahun_panel = TAHUN_PANEL
        self.nw, self.nt = len(WILAYAH), len(TAHUN_PANEL)
        self._cache = {}
        feats = [c for c in self.X.columns if c != "Fase_ENSO"]
        self.F = {f: self.X[f].unstack("Tahun").reindex(WILAYAH)[TAHUN_PANEL].to_numpy(float) for f in feats}
        self.Fz = {f: (v - v.mean()) / v.std() for f, v in self.F.items()}
        self.fase = self.X["Fase_ENSO"].unstack("Tahun").reindex(WILAYAH)[TAHUN_PANEL]

    # ---- sumber acak tetap per (komoditas, seed): dipakai bersama semua versi dan pangsa ----
    def _undian(self, kom, seed):
        kunci = (kom, seed)
        if kunci in self._cache:
            return self._cache[kunci]
        P = PROFIL[kom]
        rng = np.random.default_rng(10_000 * (KOMODITAS.index(kom) + 1) + seed)
        nw, nt = self.nw, self.nt
        z_t = rng.standard_normal(nt)
        U = (z_t - z_t.mean()) / z_t.std()                              # guncangan tahun (SD 1)
        phi = P["ar"]
        R = np.zeros((nw, nt))
        R[:, 0] = rng.standard_normal(nw)
        for t in range(1, nt):
            R[:, t] = phi * R[:, t - 1] + np.sqrt(1 - phi ** 2) * rng.standard_normal(nw)
        L = rng.standard_normal((nw, nt))                               # pemicu lokal (SD 1)
        Zn = rng.standard_normal((nw, nt))
        W = rng.chisquare(P["df_ekor"], (nw, nt))
        df = P["df_ekor"]
        T = Zn / np.sqrt(W / df) * np.sqrt((df - 2) / df)               # t-student ber-varians 1
        kej = rng.random((nw, nt)) < P["p_outlier"]
        out = kej * rng.choice([-1.0, 1.0], (nw, nt)) * rng.uniform(70, 130, (nw, nt))
        u_hilang = rng.random((nw, nt))
        beta = np.clip(1 + HETEROGEN_RESPONS * rng.standard_normal(nw), 0.3, 1.8)
        level = rng.uniform(*P["level"], nw)
        g = rng.uniform(*P["tren"], nw)
        n1, n2 = rng.standard_normal((nw, nt)), rng.standard_normal((nw, nt))
        crop = self.crop.to_numpy(float)
        sk = np.clip((crop / np.nanmedian(crop)) ** (-P["het_luas"]), 0.6, 2.5)
        sk = sk / np.sqrt(np.mean(sk ** 2))
        E_raw = beta[:, None] * stres_iklim(kom, self.Fz)
        E_std = (E_raw - E_raw.mean()) / E_raw.std()
        d = dict(U=U, R=R, L=L, Zn=Zn, T=T, out=out, u_hilang=u_hilang, beta=beta, level=level, g=g,
                 n1=n1, n2=n2, skala=sk, E_std=E_std)
        self._cache[kunci] = d
        return d

    def spesifikasi(self, kom, versi):
        if versi not in VERSI:
            raise KeyError(f"Versi '{versi}' tidak dikenal. Pilihan: {list(VERSI)}")
        f, kualitas, spasial = VERSI[versi]
        return list(f(kom)), kualitas, spasial

    # ---- komponen sebenarnya pada seluruh panel 1992-2025 ----
    def komponen(self, kom, seed, pangsa, kualitas):
        P, d = PROFIL[kom], self._undian(kom, seed)
        if not 0 <= pangsa < 1:
            raise ValueError("pangsa harus dalam [0, 1)")
        var_nc = P["sd_tahun"] ** 2 + P["sd_wilayah"] ** 2 + P["sd_resid"] ** 2
        sd_E = np.sqrt(pangsa / (1 - pangsa) * var_nc)
        E = sd_E * d["E_std"]
        U = P["sd_tahun"] * np.broadcast_to(d["U"][None, :], (self.nw, self.nt))
        R = P["sd_wilayah"] * d["R"]
        sd_S = P["sd_resid"] * np.sqrt(P["s_frac"])
        S = sd_S * d["L"]
        sd_e = P["sd_resid"] * np.sqrt(1 - P["s_frac"])
        bentuk = d["Zn"] if kualitas == "bersih" else d["T"]
        eps = sd_e * d["skala"][:, None] * bentuk
        if kualitas == "ril":
            eps = eps + d["out"]
        A = np.clip(E + U + R + S + eps, -90.0, 400.0)
        return dict(A=A, E=E, U=U, R=R, S=S, eps=eps)

    def _yield_mentah(self, kom, seed, A, kualitas):
        P, d = PROFIL[kom], self._undian(kom, seed)
        yrs = np.array(self.tahun_panel, float)
        exp_true = d["level"][:, None] * (1 + d["g"][:, None] * (yrs[None, :] - 2008))
        Y = exp_true * (1 + A / 100.0)
        penanda = np.full(Y.shape, "", dtype=object)
        if kualitas == "ril":
            for th, delta in P["patahan"].items():
                if th in self.tahun_panel:
                    Y[:, self.tahun_panel.index(th)] *= (1 + delta)
            kota = np.array([w.startswith("KOTA") for w in WILAYAH])
            p = np.where(kota, P["p_hilang_kota"], P["p_hilang_kab"])[:, None] * np.ones((1, self.nt))
            p_imp = np.zeros((1, self.nt))
            for th, pr in P["imputasi"].items():
                if th in self.tahun_panel:
                    p_imp[0, self.tahun_panel.index(th)] = pr
            hilang = d["u_hilang"] < np.clip(p + p_imp, 0, 1)
            penanda[hilang & (p_imp > 0)] = "nilai_sama_antar_wilayah"
            penanda[hilang & (penanda == "")] = "nol_perlu_konfirmasi"
            Y = np.where(hilang, np.nan, Y)
        return Y, exp_true, penanda

    # ---- pembangun tabel ----
    def bangun(self, kom, versi, pangsa, seed):
        """Mengembalikan (dataset_model, fold, kunci) sebagai DataFrame."""
        tahun, kualitas, spasial = self.spesifikasi(kom, versi)
        comp = self.komponen(kom, seed, pangsa, kualitas)
        Y, exp_true, penanda = self._yield_mentah(kom, seed, comp["A"], kualitas)
        d = self._undian(kom, seed)
        ix = [self.tahun_panel.index(t) for t in tahun]
        fitur = list(FITUR_RIL[kom])
        sint = {}
        if spasial:
            sk = np.sqrt(1 + DERAU_UKUR_LOKAL ** 2)
            sint = {FITUR_SPASIAL[0]: (d["L"] + DERAU_UKUR_LOKAL * d["n1"]) / sk,
                    FITUR_SPASIAL[1]: (d["L"] + DERAU_UKUR_LOKAL * d["n2"]) / sk}
            fitur = fitur + FITUR_SPASIAL

        xs = np.array(tahun, float)
        stat_rows, fold_rows, kunci_rows = [], [], []
        for iw, w in enumerate(WILAYAH):
            yv_all = Y[iw, ix]
            ok = np.isfinite(yv_all)
            xv, yv = xs[ok], yv_all[ok]
            exp_s, lev_s = _ols(xv, yv, xs)
            n_s = int(ok.sum())
            tw_s = _tidak_wajar(exp_s, n_s, yv)
            anom_s = np.where(ok, (yv_all - exp_s) / exp_s * 100.0, np.nan)
            for k, t in enumerate(tahun):
                stat_rows.append((KODE_WILAYAH[w], w, t, anom_s[k], n_s, lev_s[k], bool(tw_s[k]),
                                  penanda[iw, ix[k]] if not ok[k] else ""))
                kunci_rows.append((KODE_WILAYAH[w], w, t, yv_all[k], exp_true[iw, ix[k]], comp["A"][iw, ix[k]],
                                   comp["E"][iw, ix[k]], comp["U"][iw, ix[k]], comp["R"][iw, ix[k]],
                                   comp["S"][iw, ix[k]], comp["eps"][iw, ix[k]]))
            # fold: hanya baris dengan yield valid
            for T0 in tahun:
                tr = ok & (xs != T0)
                n_tr = int(tr.sum())
                exp_f, lev_f = _ols(xs[tr], yv_all[tr], xs[ok])
                tw_f = _tidak_wajar(exp_f, n_tr, yv_all[tr])
                yy = yv_all[ok]
                an = (yy - exp_f) / exp_f * 100.0
                for xq, yq, e_, l_, a_, b_ in zip(xs[ok], yy, exp_f, lev_f, an, tw_f):
                    fold_rows.append((KODE_WILAYAH[w], w, int(xq), T0, "uji" if xq == T0 else "latih",
                                      yq, e_, a_, n_tr, bool(b_), l_))

        sm = pd.DataFrame(stat_rows, columns=["Kode_Kabupaten_Kota", "Kabupaten_Kota", "Tahun", "Yield_Anomaly",
                                              "Jumlah_Data_Tren", "Leverage", "Tdk_Wajar", "Catatan_Audit"])
        sm["Komoditas"] = kom
        sm["Layak_Model"] = sm["Yield_Anomaly"].notna() & (sm["Jumlah_Data_Tren"] >= 5) & ~sm["Tdk_Wajar"]
        sm["Leverage_Tinggi"] = sm["Leverage"] > 0.5
        v = sm["Yield_Anomaly"].dropna()
        if len(v) > 8:
            q1, q3 = v.quantile([0.25, 0.75])
            iqr = q3 - q1
            med = v.median()
            mad = (v - med).abs().median()
            def tandai(r):
                tag = [r["Catatan_Audit"]] if r["Catatan_Audit"] else []
                a = r["Yield_Anomaly"]
                if pd.notna(a):
                    if mad > 0 and abs(a - med) / mad * 0.6745 > 3.5: tag.append("ekstrem_mad")
                    if a < q1 - 1.5 * iqr or a > q3 + 1.5 * iqr: tag.append("ekstrem_iqr")
                return ", ".join(tag)
            sm["Catatan_Audit"] = sm.apply(tandai, axis=1)
        fase = {t: self.fase.iloc[0, self.tahun_panel.index(t)] for t in tahun}
        sm["Fase_ENSO"] = sm["Tahun"].map(fase)
        for f in FITUR_RIL[kom]:
            sm[f] = [self.F[f][WILAYAH.index(w), self.tahun_panel.index(t)] for w, t in zip(sm["Kabupaten_Kota"], sm["Tahun"])]
        for f, arr in sint.items():
            sm[f] = [arr[WILAYAH.index(w), self.tahun_panel.index(t)] for w, t in zip(sm["Kabupaten_Kota"], sm["Tahun"])]
        kolom = ["Kode_Kabupaten_Kota", "Kabupaten_Kota", "Tahun", "Komoditas", "Yield_Anomaly", "Layak_Model",
                 "Leverage_Tinggi", "Jumlah_Data_Tren", "Leverage", "Catatan_Audit", "Fase_ENSO"] + fitur
        sm = sm[kolom].sort_values(["Kode_Kabupaten_Kota", "Tahun"]).reset_index(drop=True)

        fo = pd.DataFrame(fold_rows, columns=["Kode_Kabupaten_Kota", "Kabupaten_Kota", "Tahun", "Fold_Tahun_Uji", "Peran",
                                              "Yield", "Expected_Yield", "Yield_Anomaly", "Jumlah_Data_Tren",
                                              "Expected_Tidak_Wajar", "Leverage"])
        fo.insert(3, "Komoditas", kom)
        ku = pd.DataFrame(kunci_rows, columns=["Kode_Kabupaten_Kota", "Kabupaten_Kota", "Tahun", "Yield",
                                               "Expected_Benar", "Anomali_Benar", "E_Iklim_Benar", "U_Tahun_Benar",
                                               "R_Wilayah_Benar", "S_Spasial_Benar", "Derau_Benar"])
        ku.insert(3, "Komoditas", kom)
        return sm, fo, ku

    def tulis_paket(self, versi, pangsa, seed, folder, komoditas=KOMODITAS):
        """Menulis tiga komoditas ke satu folder: siap dipakai notebook v2 (FOLDER_CARI)."""
        out = Path(folder) / versi / f"p{int(round(pangsa * 100)):02d}_s{seed}"
        out.mkdir(parents=True, exist_ok=True)
        for kom in komoditas:
            sm, fo, ku = self.bangun(kom, versi, pangsa, seed)
            nm = NAMA[kom]
            sm.to_csv(out / f"dataset_model_{nm}.csv", index=False)
            fo.to_csv(out / f"yield_anomaly_fold_{nm}.csv", index=False)
            ku.to_csv(out / f"kunci_jawaban_{nm}.csv", index=False)
        return out
