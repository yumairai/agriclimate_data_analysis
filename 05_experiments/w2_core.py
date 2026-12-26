"""w2_core: fungsi inti pembanding, model, mesin evaluasi LOYO, dan ringkasan metrik.

Dipindahkan apa adanya dari 05_experiments/Perbandingan_Model_v2.ipynb (sel 4, 5, 6); logika tidak diubah.
Dipakai oleh Perbandingan_Model_v2.ipynb dan Perbandingan_Model_Dummy_v1.ipynb.

CARA PAKAI (di notebook, setelah sel konfigurasi dan sel import):
    import importlib, w2_core
    importlib.reload(w2_core)
    w2_core.pasang(globals())

Mengapa `pasang`: fungsi di sini membaca konfigurasi global (TARGET, REF, BOOTSTRAP_B, FOLDTAB, ...)
dari namespace notebook, persis seperti ketika kodenya disalin ke sel. Notebook dummy juga mengubah
`BOOTSTRAP_B` di tengah sapuan; karena fungsi dipasang ke namespace notebook, perubahan itu tetap terbaca.
Modul ini sendiri tidak punya konfigurasi dan tidak bisa dipanggil tanpa `pasang`.
"""
import time
import types
import zlib

import numpy as np
import pandas as pd
from scipy.stats import binomtest
from sklearn.model_selection import GroupKFold, GridSearchCV
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge, BayesianRidge
from sklearn.ensemble import RandomForestRegressor

try:
    from interpret.glassbox import ExplainableBoostingRegressor
except Exception:
    ExplainableBoostingRegressor = None
try:
    from pygam import LinearGAM, s as gam_s
except Exception:
    LinearGAM = gam_s = None

# Nama global yang HARUS ada di namespace notebook sebelum pasang(); diperiksa di pasang().
GLOBAL_WAJIB = [
    # kolom/label
    "TARGET", "LATIH", "UJI", "NOL", "GLOBAL", "WIL", "WIL_MED", "REF", "PEMBANDING",
    # hiperparameter
    "RIDGE_ALPHAS", "RF_BASE", "RF_GRID", "EBM_PARAMS", "FE_LAMBDA", "GAM_N_SPLINES", "GAM_LAMS", "INNER_SPLITS",
    # evaluasi
    "MIN_TAHUN_LATIH", "CLIP", "SKENARIO", "BOOTSTRAP_B", "KONFIDENSI", "SEED",
    # ketersediaan paket (dari sel import notebook); ExplainableBoostingRegressor/LinearGAM/gam_s
    # hanya perlu ada bila ADA_EBM/ADA_GAM True
    "ADA_EBM", "ADA_GAM",
    # alat dari sel import notebook
    "np", "pd", "time", "binomtest", "GridSearchCV", "GroupKFold", "Pipeline", "make_pipeline", "StandardScaler",
    "Ridge", "BayesianRidge", "RandomForestRegressor",
]
# Dibutuhkan saat jalankan() dipanggil (boleh dibuat setelah pasang(), mis. oleh pemuat data):
GLOBAL_SAAT_JALAN = ["FOLDTAB", "FITURSET"]
# Penampung agar `def ringkas(oof, seed=SEED)` bisa dibaca saat modul diimpor; nilai sebenarnya
# diambil dari SEED notebook oleh pasang() (lihat DEFAULT_DARI_GLOBAL). Jangan dipakai langsung.
SEED = None
# Argumen default yang di fungsi asli dievaluasi dari global saat `def`:
DEFAULT_DARI_GLOBAL = {"ringkas": ("SEED",)}


# ======================================================================
# PEMBANDING DAN MODEL  (sel 4 v2)
# ======================================================================
def _cv(tr):
    return GroupKFold(n_splits=max(2, min(INNER_SPLITS, tr["Tahun"].nunique())))


# ---------------- pembanding ----------------
def fit_nol(tr, F):
    return lambda te: np.zeros(len(te))


def fit_global(tr, F):
    m = float(tr[TARGET].mean())
    return lambda te: np.full(len(te), m)


def fit_wil(tr, F):
    m, g = tr.groupby("W")[TARGET].mean(), float(tr[TARGET].mean())
    return lambda te: te["W"].map(m).fillna(g).to_numpy(dtype=float)


def fit_wil_med(tr, F):
    m, g = tr.groupby("W")[TARGET].median(), float(tr[TARGET].median())
    return lambda te: te["W"].map(m).fillna(g).to_numpy(dtype=float)


# ---------------- model ----------------
def fit_ridge(tr, F):
    gs = GridSearchCV(Pipeline([("sc", StandardScaler()), ("m", Ridge())]), {"m__alpha": RIDGE_ALPHAS},
                      cv=_cv(tr), scoring="neg_mean_squared_error")
    gs.fit(tr[F], tr[TARGET], groups=tr["Tahun"])
    return lambda te: gs.predict(te[F])


def fit_bayes_ridge(tr, F):
    m = make_pipeline(StandardScaler(), BayesianRidge()).fit(tr[F], tr[TARGET])
    return lambda te: m.predict(te[F])


def _within(tr, F):
    # transformasi within: buang rata-rata wilayah dari fitur dan target
    mxw, myw = tr.groupby("W")[F].mean(), tr.groupby("W")[TARGET].mean()
    gx, gy = tr[F].mean().to_numpy(), float(tr[TARGET].mean())
    Xd = tr[F].to_numpy(float) - mxw.loc[tr["W"]].to_numpy(float)
    yd = tr[TARGET].to_numpy(float) - myw.loc[tr["W"]].to_numpy(float)
    sd = Xd.std(0)
    sd[sd < 1e-9] = 1.0

    def pusat(te):
        mx, my = mxw.reindex(te["W"]).to_numpy(float), myw.reindex(te["W"]).to_numpy(float)
        mx = np.where(np.isnan(mx), gx[None, :], mx)
        my = np.where(np.isnan(my), gy, my)
        return my, (te[F].to_numpy(float) - mx) / sd

    return Xd / sd, yd, pusat


def fit_panel_fe(tr, F):
    Xs, yd, pusat = _within(tr, F)
    k = Xs.shape[1]
    b = np.linalg.solve(Xs.T @ Xs + FE_LAMBDA * np.eye(k), Xs.T @ yd)

    def pred(te):
        my, Xc = pusat(te)
        return my + Xc @ b
    pred.coef, pred.coef_sd, pred.fitur = b, np.full(k, np.nan), F
    return pred


def fit_bayes_fe(tr, F):
    Xs, yd, pusat = _within(tr, F)
    br = BayesianRidge(fit_intercept=False).fit(Xs, yd)

    def pred(te):
        my, Xc = pusat(te)
        return my + Xc @ br.coef_
    pred.coef, pred.coef_sd, pred.fitur = br.coef_.copy(), np.sqrt(np.diag(br.sigma_)), F
    return pred


def fit_rf(tr, F):
    gs = GridSearchCV(RandomForestRegressor(**RF_BASE), RF_GRID, cv=_cv(tr), scoring="neg_mean_squared_error", n_jobs=1)
    gs.fit(tr[F], tr[TARGET], groups=tr["Tahun"])
    return lambda te: gs.predict(te[F])


def fit_ebm(tr, F):
    m = ExplainableBoostingRegressor(**EBM_PARAMS).fit(tr[F], tr[TARGET])
    return lambda te: m.predict(te[F])


def fit_gam(tr, F):
    Xa, ya = tr[F].to_numpy(float), tr[TARGET].to_numpy(float)
    lo, hi = Xa.min(0), Xa.max(0)
    def terms():
        t = gam_s(0, n_splines=GAM_N_SPLINES)
        for j in range(1, len(F)):
            t = t + gam_s(j, n_splines=GAM_N_SPLINES)
        return t
    terbaik = None
    for lam in GAM_LAMS:
        try:
            g = LinearGAM(terms(), lam=float(lam), max_iter=200).fit(Xa, ya)
            sc = g.statistics_["GCV"]
        except Exception:
            continue
        if np.isfinite(sc) and (terbaik is None or sc < terbaik[0]):
            terbaik = (sc, g)
    if terbaik is None:
        raise RuntimeError("GAM gagal dipasang")
    gbest = terbaik[1]
    return lambda te: np.asarray(gbest.predict(np.clip(te[F].to_numpy(float), lo, hi)), float)


# ======================================================================
# MESIN EVALUASI LOYO  (sel 5 v2)
# ======================================================================
def terapkan_skenario(d, sk, kom):
    d = d.copy()
    if sk.get("tanpa_kota"):
        d = d[~d["Kota"]]
    if sk.get("tanpa_leverage_tinggi"):
        d = d[~d["Leverage_Tinggi_Fold"]]
    if sk.get("clip"):
        lo, hi = CLIP[kom]
        d[TARGET] = d[TARGET].clip(lo, hi)
    return d


def jalankan(kom, nama_skenario, model_names, fitur_names, tampil=True):
    d = terapkan_skenario(FOLDTAB[kom], SKENARIO[nama_skenario], kom)
    FS = FITURSET[kom]
    tugas = [(m, "-", None) for m in PEMBANDING]
    for m in model_names:
        for fs in fitur_names:
            if FS[fs]:
                tugas.append((m, fs, FS[fs]))
    out = []
    t0 = time.time()
    for T0, g in d.groupby("Fold_Tahun_Uji"):
        tr, te = g[g["Peran"] == LATIH], g[g["Peran"] == UJI]
        if len(te) == 0 or tr["Tahun"].nunique() < MIN_TAHUN_LATIH:
            continue
        for m, fs, F in tugas:
            fitter = FIT_PEMBANDING.get(m) or FIT_MODEL[m]
            p = np.asarray(fitter(tr, F)(te), float)
            out.append(pd.DataFrame({"Komoditas": kom, "Skenario": nama_skenario, "Model": m, "FiturSet": fs,
                                     "Tahun": te["Tahun"].to_numpy(), "W": te["W"].to_numpy(),
                                     "Fase": te["Fase_ENSO"].to_numpy(), "y": te[TARGET].to_numpy(float), "pred": p}))
    oof = pd.concat(out, ignore_index=True)
    if tampil:
        print(f"{kom} | {nama_skenario}: {oof['Tahun'].nunique()} tahun uji, {oof.groupby(['Model','FiturSet']).ngroups} kombinasi, {time.time() - t0:.0f} dtk")
    return oof


def cek_oof(oof):
    # semua kombinasi harus dievaluasi pada baris uji yang persis sama
    ref = set(map(tuple, oof[(oof["Model"] == REF)][["W", "Tahun"]].to_numpy()))
    for (m, fs), g in oof.groupby(["Model", "FiturSet"]):
        s = set(map(tuple, g[["W", "Tahun"]].to_numpy()))
        assert s == ref, f"{m}|{fs}: baris uji berbeda dari acuan"
        assert len(g) == len(s), f"{m}|{fs}: baris uji ganda"
        assert np.isfinite(g["pred"]).all(), f"{m}|{fs}: prediksi tidak finite"


# ======================================================================
# RINGKASAN METRIK  (sel 6 v2)
# ======================================================================
def ringkas(oof, seed=SEED):
    kunci = ["W", "Tahun"]
    acuan = oof[oof["Model"] == REF].set_index(kunci)["pred"]
    rows = []
    for (m, fs), g in oof.groupby(["Model", "FiturSet"], sort=False):
        g = g.copy()
        p_ref = acuan.reindex(pd.MultiIndex.from_frame(g[kunci])).to_numpy()
        e, e_ref = g["y"].to_numpy() - g["pred"].to_numpy(), g["y"].to_numpy() - p_ref
        g["se"], g["se_ref"], g["se_nol"] = e ** 2, e_ref ** 2, g["y"].to_numpy() ** 2
        t = g.groupby("Tahun")[["se", "se_ref", "se_nol"]].sum()
        ny = len(t)
        skill_ref = 1 - t["se"].sum() / t["se_ref"].sum() if t["se_ref"].sum() > 0 else np.nan
        skill_nol = 1 - t["se"].sum() / t["se_nol"].sum() if t["se_nol"].sum() > 0 else np.nan
        menang = int((t["se"] < t["se_ref"]).sum())
        # rng sendiri per kombinasi: CI tidak bergeser bila model/skenario lain ikut dijalankan
        kom_, sk_ = str(g["Komoditas"].iloc[0]), str(g["Skenario"].iloc[0])
        rng = np.random.default_rng((seed + zlib.crc32(f"{kom_}|{m}|{fs}|{sk_}".encode())) % 2**32)
        idx = rng.integers(0, ny, size=(BOOTSTRAP_B, ny))
        num, den = t["se"].to_numpy()[idx].sum(1), t["se_ref"].to_numpy()[idx].sum(1)
        sk_b = 1 - num / np.where(den > 0, den, np.nan)
        lo, hi = np.nanpercentile(sk_b, KONFIDENSI)
        try:
            p_tanda = float(binomtest(menang, ny, 0.5, alternative="greater").pvalue)
        except Exception:
            p_tanda = np.nan
        rows.append({"Model": m, "FiturSet": fs, "n_baris": len(g), "n_tahun": ny,
                     "MAE": float(np.mean(np.abs(e))), "RMSE": float(np.sqrt(np.mean(e ** 2))), "MedAE": float(np.median(np.abs(e))),
                     "Skill_vs_Nol": skill_nol, "Skill_vs_REF": skill_ref, "CI_REF_bawah": lo, "CI_REF_atas": hi,
                     "Tahun_menang_vs_REF": menang, "p_tanda": p_tanda,
                     "Ada_sinyal": bool(m not in PEMBANDING and skill_ref > 0 and lo > 0 and menang > ny / 2)})
    return pd.DataFrame(rows)


def per_tahun(oof):
    g = oof.assign(se=(oof["y"] - oof["pred"]) ** 2, ae=(oof["y"] - oof["pred"]).abs())
    t = g.groupby(["Model", "FiturSet", "Tahun"]).agg(se=("se", "mean"), MAE=("ae", "mean"), n=("y", "size")).reset_index()
    t["RMSE"] = np.sqrt(t["se"])
    return t[["Model", "FiturSet", "Tahun", "n", "RMSE", "MAE"]]


# ======================================================================
# PEMASANGAN
# ======================================================================
_FUNGSI = ["_cv", "fit_nol", "fit_global", "fit_wil", "fit_wil_med", "fit_ridge", "fit_bayes_ridge", "_within",
           "fit_panel_fe", "fit_bayes_fe", "fit_rf", "fit_ebm", "fit_gam",
           "terapkan_skenario", "jalankan", "cek_oof", "ringkas", "per_tahun"]


def pasang(g):
    """Pasang semua fungsi ke namespace `g` (globals() notebook) dan bangun FIT_PEMBANDING dan FIT_MODEL di sana."""
    kurang = [n for n in GLOBAL_WAJIB if n not in g]
    if kurang:
        raise NameError(f"w2_core.pasang: nama berikut belum ada di notebook (jalankan sel config/import dulu): {kurang}")
    g.setdefault("zlib", zlib)      # dipakai ringkas() untuk seed per kombinasi
    for n in _FUNGSI:
        f = globals()[n]
        dflt = f.__defaults__
        if n in DEFAULT_DARI_GLOBAL:
            dflt = tuple(g[k] for k in DEFAULT_DARI_GLOBAL[n])
        g[n] = types.FunctionType(f.__code__, g, n, dflt, f.__closure__)   # kode sama, globals = notebook
    g["FIT_PEMBANDING"] = {g["NOL"]: g["fit_nol"], g["GLOBAL"]: g["fit_global"], g["WIL"]: g["fit_wil"],
                           g["WIL_MED"]: g["fit_wil_med"]}
    fm = {"Ridge": g["fit_ridge"], "Panel FE": g["fit_panel_fe"], "Bayes Ridge": g["fit_bayes_ridge"],
          "Bayes FE": g["fit_bayes_fe"], "Random Forest": g["fit_rf"]}
    if g["ADA_EBM"]:
        fm["EBM sederhana"] = g["fit_ebm"]
    if g["ADA_GAM"]:
        fm["GAM"] = g["fit_gam"]
    g["FIT_MODEL"] = fm
    return sorted(set(GLOBAL_SAAT_JALAN) - set(g))     # nama yang masih harus dibuat sebelum jalankan()
