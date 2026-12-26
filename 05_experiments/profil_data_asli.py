"""Profil data riil per komoditas (baris Layak_Model) untuk evaluasi kecukupan data.

Masukan : 01_data/processed/dataset_model_{padi,jagung,cabai_rawit}.csv dan yield_anomaly_fold_*.csv
Keluaran: 08_results/analysis/profil_data_asli/*.csv

Pemakaian (dari folder mana pun):
    python 05_experiments/profil_data_asli.py [ROOT]
ROOT = folder `final` (default: induk folder skrip ini).

Berkas keluaran:
  profil_target.csv      varians target (Yield_Anomaly statis) antar-tahun, antar-wilayah, sisa
  profil_fitur.csv       per fitur: persen variasi antar-tahun, nilai unik, korelasi dalam-tahun dengan target
  profil_enso_sampel.csv jumlah dan daftar tahun El Nino di sampel yield; nilai unik fitur ENSO
  profil_sse_teratas.csv porsi SSE (galat kuadrat acuan Nol) yang dipikul baris uji teratas
Catatan metode ada di docstring tiap fungsi.
"""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

KOMODITAS = {"Padi": "padi", "Jagung": "jagung", "Cabai Rawit": "cabai_rawit"}
TARGET = "Yield_Anomaly"
MIN_TITIK_TREN = 5     # sama dengan notebook eksperimen
KOLOM_META = {"Kode_Kabupaten_Kota", "Kabupaten_Kota", "Tahun", "Komoditas", "Yield_Anomaly", "Layak_Model",
              "Leverage_Tinggi", "Jumlah_Data_Tren", "Leverage", "Catatan_Audit", "Fase_ENSO", "W"}


def norm(n):
    return re.sub(r"^KABUPATEN\s+", "", re.sub(r"\s+", " ", str(n)).strip().upper())


def jadi_bool(s):
    return s.map(lambda v: str(v).strip().lower() == "true")


def baca(path):
    return pd.read_csv(path, encoding="utf-8-sig")


def porsi_ss(y, grup):
    """Jumlah kuadrat antar-grup / jumlah kuadrat total (rata-rata grup berbobot ukuran grup)."""
    y = np.asarray(y, float)
    tot = ((y - y.mean()) ** 2).sum()
    if tot <= 0:
        return np.nan
    gm = pd.Series(y).groupby(np.asarray(grup)).transform("mean").to_numpy()
    return float(((gm - y.mean()) ** 2).sum() / tot)


def dekomposisi_target(d):
    """Antar-tahun (marginal), antar-wilayah (marginal), dan penguraian berurutan tahun -> wilayah -> sisa.
    Pada panel tak seimbang, marginal tahun + marginal wilayah tidak harus berjumlah <= 100%; kolom berurutan berjumlah 100%."""
    y = d[TARGET].to_numpy(float)
    tahun, wil = d["Tahun"].to_numpy(), d["W"].to_numpy()
    p_tahun, p_wil = porsi_ss(y, tahun), porsi_ss(y, wil)
    sisa_tahun = y - pd.Series(y).groupby(tahun).transform("mean").to_numpy()      # buang efek tahun dulu
    tot = ((y - y.mean()) ** 2).sum()
    gm = pd.Series(sisa_tahun).groupby(wil).transform("mean").to_numpy()
    p_wil_seq = float((gm ** 2).sum() / tot)
    return {"Pct_antar_tahun_marginal": 100 * p_tahun, "Pct_antar_wilayah_marginal": 100 * p_wil,
            "Pct_tahun_berurutan": 100 * p_tahun, "Pct_wilayah_setelah_tahun": 100 * p_wil_seq,
            "Pct_sisa_berurutan": 100 * (1 - p_tahun - p_wil_seq)}


def korelasi_dalam_tahun(d, f):
    """Pearson antara fitur dan target setelah keduanya dikurangi rata-rata tahun (variasi antar-wilayah saja).
    NaN jika fitur tidak bervariasi dalam tahun (mis. fitur ENSO: satu nilai per tahun)."""
    x = d[f] - d.groupby("Tahun")[f].transform("mean")
    y = d[TARGET] - d.groupby("Tahun")[TARGET].transform("mean")
    if x.std() < 1e-12 or y.std() < 1e-12:
        return np.nan
    return float(np.corrcoef(x, y)[0, 1])


def porsi_sse_teratas(proc, kom, nm, layak_kunci):
    """Pada baris UJI fold yang dipakai eksperimen (target ada, tren >= 5, Expected wajar, Layak_Model),
    porsi jumlah y^2 (galat kuadrat acuan Nol) yang dipikul baris teratas dan tahun teratas."""
    f = baca(proc / f"yield_anomaly_fold_{nm}.csv")
    f["W"] = f["Kabupaten_Kota"].map(norm)
    f["Peran"] = f["Peran"].astype(str).str.strip().str.lower()
    f["Expected_Tidak_Wajar"] = jadi_bool(f["Expected_Tidak_Wajar"])
    for c in ("Tahun", TARGET, "Jumlah_Data_Tren"):
        f[c] = pd.to_numeric(f[c], errors="coerce")
    u = f[(f["Peran"] == "uji") & f[TARGET].notna() & (f["Jumlah_Data_Tren"] >= MIN_TITIK_TREN)
          & ~f["Expected_Tidak_Wajar"]]
    u = u[[(w, t) in layak_kunci for w, t in zip(u["W"], u["Tahun"].astype("Int64"))]]
    se = (u[TARGET] ** 2).to_numpy(float)
    urut = np.sort(se)[::-1]
    tot = urut.sum()
    n = len(urut)
    per_tahun = u.assign(se=se).groupby("Tahun")["se"].sum().sort_values(ascending=False)
    return {"Komoditas": kom, "n_baris_uji": n, "n_tahun_uji": int(u["Tahun"].nunique()),
            "Porsi_top1_baris": float(urut[:1].sum() / tot), "Porsi_top5_baris": float(urut[:5].sum() / tot),
            "Porsi_top5pct_baris": float(urut[:max(1, int(np.ceil(0.05 * n)))].sum() / tot),
            "Porsi_top10pct_baris": float(urut[:max(1, int(np.ceil(0.10 * n)))].sum() / tot),
            "Tahun_terbesar": int(per_tahun.index[0]), "Porsi_tahun_terbesar": float(per_tahun.iloc[0] / tot)}


def main(root):
    proc = root / "01_data" / "processed"
    out = root / "08_results" / "analysis" / "profil_data_asli"
    out.mkdir(parents=True, exist_ok=True)
    t_rows, f_rows, e_rows, s_rows = [], [], [], []
    for kom, nm in KOMODITAS.items():
        mod = baca(proc / f"dataset_model_{nm}.csv")
        mod["W"] = mod["Kabupaten_Kota"].map(norm)
        fitur = [c for c in mod.columns if c not in KOLOM_META]
        for c in fitur + [TARGET]:
            mod[c] = pd.to_numeric(mod[c], errors="coerce")
        d = mod[jadi_bool(mod["Layak_Model"]) & mod[TARGET].notna() & mod[fitur].notna().all(axis=1)].copy()
        d["Tahun"] = d["Tahun"].astype(int)
        layak_kunci = set(zip(d["W"], d["Tahun"]))

        t_rows.append({"Komoditas": kom, "n_baris": len(d), "n_tahun": d["Tahun"].nunique(), "n_wilayah": d["W"].nunique(),
                       "SD_target": float(d[TARGET].std()), **dekomposisi_target(d)})

        enso = [f for f in fitur if f.startswith("Nino_")]
        for f in fitur:
            f_rows.append({"Komoditas": kom, "Fitur": f, "Jenis": "ENSO" if f in enso else "iklim_lokal",
                           "Pct_variasi_antar_tahun": 100 * porsi_ss(d[f], d["Tahun"]),
                           "n_nilai_unik": int(d[f].round(10).nunique()),
                           "n_nilai_unik_per_tahun_maks": int(d.groupby("Tahun")[f].nunique().max()),
                           "Korelasi_dalam_tahun_dgn_target": korelasi_dalam_tahun(d, f)})

        fase = d.groupby("Tahun")["Fase_ENSO"].first()
        tahun_en = sorted(int(t) for t, v in fase.items() if str(v).strip().lower().replace("ñ", "n") == "el nino")
        e_rows.append({"Komoditas": kom, "n_tahun_sampel": len(fase), "Tahun_sampel": " ".join(map(str, sorted(fase.index))),
                       "n_tahun_El_Nino": len(tahun_en), "Tahun_El_Nino": " ".join(map(str, tahun_en)),
                       "n_tahun_La_Nina": int((fase.astype(str).str.lower().str.replace("ñ", "n") == "la nina").sum()),
                       "Nilai_unik_fitur_ENSO": " ".join(f"{f}={int(d[f].round(10).nunique())}" for f in enso)})
        s_rows.append(porsi_sse_teratas(proc, kom, nm, layak_kunci))

    for nama, rows in (("profil_target", t_rows), ("profil_fitur", f_rows), ("profil_enso_sampel", e_rows),
                       ("profil_sse_teratas", s_rows)):
        df = pd.DataFrame(rows)
        num = df.select_dtypes("number").columns
        df[num] = df[num].round(4)
        df.to_csv(out / f"{nama}.csv", index=False)
        print(f"[tulis] {out / (nama + '.csv')} ({len(df)} baris)")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[1])
