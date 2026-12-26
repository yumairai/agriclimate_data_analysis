"""Bandingkan dua ringkasan_metrik_utama.csv: semua kolom numerik harus berselisih <= TOL.

Pemakaian:
    python cek_identik.py A.csv B.csv [--ketat]

Baris dicocokkan lewat kunci (Komoditas, Model, FiturSet [, Skenario]); hanya irisan kunci yang
dibandingkan. Dengan --ketat, kunci yang hanya ada di salah satu berkas juga membuat hasil GAGAL.
Kolom bool/teks (mis. Ada_sinyal) harus sama persis. Keluar dengan kode 0 (LOLOS) atau 1 (GAGAL).
"""
import sys

import numpy as np
import pandas as pd

TOL = 1e-9
KUNCI_KANDIDAT = ["Komoditas", "Skenario", "Model", "FiturSet"]


def main(a, b, ketat=False):
    A, B = pd.read_csv(a), pd.read_csv(b)
    kunci = [k for k in KUNCI_KANDIDAT if k in A.columns and k in B.columns]
    assert {"Komoditas", "Model", "FiturSet"} <= set(kunci), f"kolom kunci tidak lengkap: {kunci}"
    for nama, T in (("A", A), ("B", B)):
        assert not T.duplicated(kunci).any(), f"{nama}: kunci {kunci} tidak unik"
    m = A.merge(B, on=kunci, how="outer", suffixes=("_A", "_B"), indicator=True)
    hanya_a, hanya_b = int((m["_merge"] == "left_only").sum()), int((m["_merge"] == "right_only").sum())
    ada = m[m["_merge"] == "both"]
    kolom = [c for c in A.columns if c in B.columns and c not in kunci]
    gagal, maks = [], 0.0
    for c in kolom:
        x, y = ada[c + "_A"], ada[c + "_B"]
        if pd.api.types.is_numeric_dtype(x) and pd.api.types.is_numeric_dtype(y) and not pd.api.types.is_bool_dtype(x):
            x, y = x.to_numpy(float), y.to_numpy(float)
            beda_nan = int((np.isnan(x) != np.isnan(y)).sum())
            d = np.nanmax(np.abs(x - y)) if np.isfinite(x - y).any() else 0.0
            maks = max(maks, d)
            if beda_nan or d > TOL:
                gagal.append(f"{c}: selisih maks {d:.3e}, beda NaN {beda_nan}")
        else:
            n = int((x.astype(str).to_numpy() != y.astype(str).to_numpy()).sum())
            if n:
                gagal.append(f"{c}: {n} nilai berbeda (non-numerik)")
    print(f"kunci: {kunci} | dibandingkan: {len(ada)} baris, {len(kolom)} kolom | hanya di A: {hanya_a}, hanya di B: {hanya_b}")
    print(f"selisih numerik maks: {maks:.3e} (batas {TOL:.0e})")
    for g in gagal:
        print("  BEDA ->", g)
    if len(ada) == 0:
        gagal.append("tidak ada baris yang cocok")
    if ketat and (hanya_a or hanya_b):
        gagal.append("kunci tidak sama di kedua berkas (--ketat)")
    print("HASIL:", "GAGAL" if gagal else "LOLOS")
    return 1 if gagal else 0


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 2:
        sys.exit(__doc__)
    sys.exit(main(args[0], args[1], "--ketat" in sys.argv))
