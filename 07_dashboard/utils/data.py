"""Pemuat data read-only dari snapshot 08_results_final_20261221."""
from pathlib import Path
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[2] / "08_results_final_20261221"
REAL = "real_evaluation/model_v2_filterfix"
REAL_R2 = "real_evaluation/model_v2_filterfix_r2ebm"
SAP = "analysis/sapuan_final"
PROFIL = "analysis/profil_data_asli"
KOMODITAS_URUT = ["Padi", "Jagung", "Cabai Rawit"]


@st.cache_data(show_spinner=False)
def _baca(rel: str, str_cols: tuple = ()):
    p = ROOT / rel
    if not p.is_file():
        return None
    return pd.read_csv(p, dtype={c: str for c in str_cols})


def muat(rel: str, str_cols: tuple = ()):
    """Muat CSV; bila tidak ada tampilkan pesan dan kembalikan None."""
    df = _baca(rel, str_cols)
    if df is None:
        st.error(f"Berkas tidak ditemukan: `{rel}` (dicari di `{ROOT}`).")
    return df


def gambar(rel: str):
    """Tampilkan PNG bila ada; jika tidak, pesan jelas."""
    p = ROOT / rel
    if p.is_file():
        st.image(str(p), use_container_width=True)
    else:
        st.error(f"Gambar tidak ditemukan: `{rel}`.")


def tambah_komoditas_per_tahun(df):
    """metrik_per_tahun_utama.csv tidak punya kolom Komoditas; disimpulkan dari
    urutan blok (tahun menurun = blok komoditas baru) per Model+FiturSet."""
    df = df.copy()
    blok = (df.groupby(["Model", "FiturSet"])["Tahun"].diff() < 0).groupby(
        [df["Model"], df["FiturSet"]]).cumsum()
    if blok.max() != 2:
        return None
    df["Komoditas"] = blok.map(dict(enumerate(KOMODITAS_URUT)))
    return df
