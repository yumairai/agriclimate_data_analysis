import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from utils import data as D
from utils.style import (hero, C, KOMODITAS_WARNA, STATUS_WARNA, header, kpi, kartu, insight, kosong, tampil, garis_nol)

# ASUMSI: D.REAL / D.SAP adalah subfolder relatif terhadap ROOT yang dipakai D.muat. Ubah di sini bila berbeda.
REAL = getattr(D, "REAL", "real_evaluation/model_v2_filterfix")


def kol(df, *cands):
    low = {c.lower(): c for c in df.columns}
    for c in cands:
        if c.lower() in low:
            return low[c.lower()]
    return None


def benar(s):
    return s.astype(str).str.strip().str.lower().isin(["true", "1", "ya", "yes"])


hero("Climate research / West Java", "Apakah Data Kita Sudah Cukup?",
     "Memahami kecukupan data untuk mengevaluasi hubungan iklim dan produktivitas pangan di Jawa Barat.",
     "Eksplorasi penelitian", "#alur-penelitian")

utama = D.muat(f"{REAL}/ringkasan_metrik_utama.csv")

# ---- KPI dari file hasil (tidak ada angka statis) ----
k = st.columns(4)
if utama is None or utama.empty:
    with k[0]:
        kosong("ringkasan_metrik_utama.csv tidak ditemukan.")
else:
    cK, cM, cA = kol(utama, "Komoditas"), kol(utama, "Model"), kol(utama, "Ada_sinyal")
    if cM:  # 18 kombinasi = Ridge/EBM sederhana (baris pembanding/baseline tidak dihitung), sama dengan halaman Evaluasi
        utama = utama[utama[cM].isin(["Ridge", "EBM sederhana", "EBM"])].copy()
    n_kom = utama[cK].nunique() if cK else "–"
    n_mod = utama[cM].nunique() if cM else "–"
    n_komb = len(utama)
    n_sinyal = int(benar(utama[cA]).sum()) if cA else None
    with k[0]: kpi("Komoditas", n_kom, "padi, jagung, cabai rawit", "biru", "leaf")
    with k[1]: kpi("Model dievaluasi", n_mod, "Ridge dan EBM terhadap baseline REF", "biru", "chart-no-axes-combined")
    with k[2]: kpi("Kombinasi dievaluasi", n_komb, "komoditas × model × set fitur", "abu", "database")
    with k[3]:
        if n_sinyal is None:
            kpi("Berstatus Ada_sinyal", "–", "kolom tidak ditemukan", "abu")
        else:
            kpi("Berstatus Ada_sinyal", f"{n_sinyal} dari {n_komb}", "tanpa koreksi uji berganda", "kuning" if n_sinyal else "abu", "target")

st.markdown("## Alur penelitian")
alur = [("1_Kecukupan_Data", "Kecukupan Data", "Seberapa baik data yang tersedia?", ":material/fact_check:", "clipboard-check"),
        ("2_Evaluasi_Data_Riil", "Evaluasi Data Riil", "Apakah model mengungguli baseline?", ":material/analytics:", "chart-no-axes-combined"),
        ("3_Eksperimen_Sintetis", "Eksperimen Sintetis", "Bagaimana jika data lebih baik?", ":material/science:", "flask-conical"),
        ("4_Interpretasi", "Interpretasi", "Pola apa di balik hasil model?", ":material/insights:", "lightbulb")]
cols = st.columns(4)
for c, (f, nama, desk, ik, lu) in zip(cols, alur):
    with c:
        kartu(nama, desk, ikon_nama=lu)
        st.page_link(f"pages/{f}.py", label="Buka halaman", icon=ik)

st.markdown("## Gambaran hasil")
kiri, kanan = st.columns(2)
with kiri:
    if utama is None or utama.empty:
        kosong("ringkasan_metrik_utama.csv tidak ditemukan.")
    else:
        try:
            cN = kol(utama, "n_tahun")
            g = utama.groupby(cK)[cN].max().reset_index(); g.columns = ["Komoditas", "Tahun uji"]
            fig = go.Figure(go.Bar(x=g["Tahun uji"], y=g["Komoditas"], orientation="h",
                                   marker_color=[KOMODITAS_WARNA.get(x, "#91D5F5") for x in g["Komoditas"]],
                                   text=g["Tahun uji"], textposition="outside"))
            fig.update_layout(title="Berapa tahun uji yang tersedia per komoditas?", xaxis_title="Jumlah tahun uji LOYO", height=340)
            tampil(fig, key="r_tahun")
        except Exception:
            kosong("Jumlah tahun uji tidak dapat dihitung dari file yang tersedia.")
with kanan:
    if utama is None or utama.empty:
        kosong("Data ringkasan tidak tersedia.")
    else:
        cS, cF = kol(utama, "Skill_vs_REF"), kol(utama, "Fitur_set", "Set_Fitur", "Fitur", "FiturSet", "Fiturset")
        lo, hi = kol(utama, "CI_REF_bawah", "CI_bawah", "CI_low"), kol(utama, "CI_REF_atas", "CI_atas", "CI_high")
        if not (cS and cK and cM):
            kosong("Kolom Skill_vs_REF/Komoditas/Model tidak ditemukan.")
        else:
            d = utama.copy()
            d["Kombinasi"] = d[cK].astype(str) + " · " + d[cM].astype(str) + ((" · " + d[cF].astype(str)) if cF else "")
            d["Status"] = benar(d[cA]).map({True: "Ada sinyal", False: "Tidak ada sinyal"}) if cA else "Tidak ada sinyal"
            d = d.sort_values(cS)
            fig = go.Figure()
            for st_, warna in STATUS_WARNA.items():
                s = d[d["Status"] == st_]
                if s.empty:
                    continue
                err = None
                if lo and hi:
                    err = dict(type="data", symmetric=False, array=(s[hi] - s[cS]), arrayminus=(s[cS] - s[lo]),
                               color=C["teks2"], thickness=1)
                fig.add_trace(go.Bar(x=s[cS], y=s["Kombinasi"], orientation="h", name=st_, marker_color=warna, error_x=err))
            garis_nol(fig, label="")
            fig.update_layout(title="Seberapa baik model dibanding baseline?", xaxis_title="Skill vs REF (CI 90%)",
                              height=max(300, 18 * len(d) + 120), legend=dict(orientation="h", y=-0.2))
            tampil(fig, key="r_skill")

st.markdown("## Temuan menurut pertanyaan penelitian")
a, b, c = st.columns(3)
with a:
    if utama is not None and not utama.empty and kol(utama, "Ada_sinyal") is not None:
        ada = utama[benar(utama[kol(utama, "Ada_sinyal")])]
        nama = "; ".join(sorted(set(ada[cK].astype(str) + ", " + ada[cM].astype(str) + (", " + ada[cF].astype(str) if cF else "")))) or "tidak ada"
        kartu("PP1 · Adakah sinyal di atas baseline?",
              f"{len(ada)} dari {len(utama)} kombinasi memenuhi kriteria penelitian: {nama}. Baca sebagai hipotesis, bukan bukti.",
              f"{len(ada)}/{len(utama)} kombinasi")
    else:
        kartu("PP1 · Adakah sinyal di atas baseline?", "Data ringkasan tidak tersedia.")
    st.page_link("pages/2_Evaluasi_Data_Riil.py", label="Lihat evaluasi lengkap", icon=":material/analytics:")
with b:
    # Teks dari hasil final 21 Des (tabel_penguraian_faktor.csv); cek ulang bila CSV berubah.
    kartu("PP2 · Apa yang membatasi deteksi?",
          "Pada simulasi, jumlah tahun paling mengubah daya deteksi; kualitas target berpengaruh pada padi. Kontras spasial belum terpisah murni.",
          "lihat Eksperimen Sintetis")
    st.page_link("pages/3_Eksperimen_Sintetis.py", label="Lihat penguraian faktor", icon=":material/science:")
with c:
    # Kalimat ini ditulis dari hasil V0 final 21 Des (padi, jagung, cabai: MDE >0,40). Cek ulang bila tabel_mde.csv berubah.
    mde = D.muat(f"{getattr(D, 'SAP', 'analysis/sapuan_final')}/tabel_mde.csv")
    teks = "Dengan struktur data riil (V0), MDE tidak tercapai pada grid yang diuji (>0,40) untuk ketiga komoditas." \
        if mde is not None else "tabel_mde.csv tidak ditemukan."
    kartu("PP3 · Data seperti apa yang cukup?", teks, "MDE: daya ≥ 0,8 dan FP ≤ 0,1")
    st.page_link("pages/3_Eksperimen_Sintetis.py", label="Lihat tabel MDE", icon=":material/science:")

insight("batas", "Satu tahun berlabel El Niño per komoditas dan data tahunan yang pendek membuat hasil nol sulit ditafsirkan: "
                 "bisa berarti tidak ada hubungan, atau data belum cukup untuk mendeteksinya.")
