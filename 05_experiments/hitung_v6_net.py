"""Skill "net" (pangsa 0.20 dikurangi pangsa 0) untuk V6_ideal dan V5_34thn_bersih.

Pemakaian (dari folder mana pun):
    python 05_experiments/hitung_v6_net.py [hasil_sapuan.csv] [v6_net.csv]
Default: 08_results/analysis/sapuan_final/hasil_sapuan.csv -> .../sapuan_final/v6_net.csv

Model Ridge, per (komoditas, versi, set fitur). Skill = Skill_vs_REF. Net dihitung berpasangan per seed
(hanya seed yang ada di kedua pangsa); SE = simpangan baku antar seed / akar(n seed).
Di V6, skill pada pangsa 0 berasal dari fitur lokal sintetis, jadi net = tambahan akibat sinyal iklim.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DEF_DIR = ROOT / "08_results" / "analysis" / "sapuan_final"
MODEL = "Ridge"
VERSI = ["V5_34thn_bersih", "V6_ideal"]
P0, P1 = 0.0, 0.20
FITUR_UTAMA = "Iklim+ENSO"   # set fitur yang dipakai untuk tabel MDE sapuan


def se(x):
    return float(np.std(x, ddof=1) / np.sqrt(len(x))) if len(x) > 1 else np.nan


def main(masukan, keluaran):
    assert masukan.resolve() != keluaran.resolve(), "keluaran tidak boleh menimpa masukan"
    h = pd.read_csv(masukan)
    perlu = {"Model", "FiturSet", "Komoditas", "Versi", "Pangsa", "Seed", "Skill_vs_REF"}
    assert perlu <= set(h.columns), f"kolom hilang: {perlu - set(h.columns)}"
    h = h[(h["Model"] == MODEL) & h["Versi"].isin(VERSI)].copy()
    h["Pangsa"] = h["Pangsa"].round(4)
    baris = []
    for (kom, versi, fs), g in h.groupby(["Komoditas", "Versi", "FiturSet"]):
        w = g[g["Pangsa"].isin([P0, P1])].pivot(index="Seed", columns="Pangsa", values="Skill_vs_REF")
        if P0 not in w or P1 not in w:
            print(f"[lewati] {kom} {versi} {fs}: pangsa {P0} atau {P1} tidak ada")
            continue
        w = w.dropna(subset=[P0, P1])
        net = w[P1] - w[P0]
        baris.append({"Komoditas": kom, "Versi": versi, "Model": MODEL, "FiturSet": fs,
                      "Utama": fs == FITUR_UTAMA, "n_seed": len(w),
                      "Skill_p0": w[P0].mean(), "SE_p0": se(w[P0]),
                      "Skill_p0.20": w[P1].mean(), "SE_p0.20": se(w[P1]),
                      "Net": net.mean(), "SE_net": se(net)})
    out = pd.DataFrame(baris)
    assert len(out), "tidak ada baris yang bisa dihitung"
    keluaran.parent.mkdir(parents=True, exist_ok=True)
    out.round(4).to_csv(keluaran, index=False)
    print(out.round(3).to_string(index=False))
    print(f"[tulis] {keluaran}")


if __name__ == "__main__":
    a = sys.argv[1:]
    main(Path(a[0]) if a else DEF_DIR / "hasil_sapuan.csv", Path(a[1]) if len(a) > 1 else DEF_DIR / "v6_net.csv")
