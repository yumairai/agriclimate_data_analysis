import pandas as pd
import plotly.express as px
import streamlit as st
from utils.data import muat, tambah_komoditas_per_tahun, REAL, REAL_R2
from utils.style import tampil, kpi, insight, garis_nol, header, MODEL_WARNA

header("Apakah Model Berhasil Menangkap Sinyal?",
       "Membandingkan kemampuan model terhadap baseline REF pada data riil (validasi LOYO).",
       "Riset › Evaluasi Data Riil")
utama = muat(f"{REAL}/ringkasan_metrik_utama.csv")
if utama is None:
    st.stop()

# KPI: 18 kombinasi = 3 komoditas x {Ridge, EBM} x 3 set fitur (baseline tidak dihitung)
k18 = utama[utama.Model.isin(["Ridge", "EBM sederhana"])]
n = len(k18)
sin = k18[k18.Ada_sinyal]
neg = k18[k18.Skill_vs_REF < 0]
hati = k18[(k18.Skill_vs_REF >= 0) & ~k18.Ada_sinyal]
c1, c2, c3, c4 = st.columns(4)
with c1:
    kpi("Ada_sinyal", f"{len(sin)} dari {n}", "; ".join(f"{r.Komoditas} · {r.Model} · {r.FiturSet}"
                                                       for r in sin.itertuples()) or "tidak ada", "hijau")
with c2:
    kpi("Perlu hati-hati", f"{len(hati)} dari {n}", "skill ≥ 0 tetapi belum memenuhi kriteria sinyal", "kuning")
with c3:
    kpi("Skill negatif", f"{len(neg)} dari {n}", "lebih buruk dari baseline REF", "merah")
with c4:
    kpi("Tahun uji", f"{k18.n_tahun.min()}–{k18.n_tahun.max()}", "per komoditas (LOYO)", "biru")

# ---- filter dalam satu baris + reset ----
OPS = {"f_kom": sorted(utama["Komoditas"].unique()), "f_mod": sorted(utama["Model"].unique()),
       "f_fs": sorted(utama["FiturSet"].unique())}
for k_, v_ in OPS.items():
    st.session_state.setdefault(k_, v_)


def _reset():
    for k_, v_ in OPS.items():
        st.session_state[k_] = v_


st.markdown("## Filter")
f1, f2, f3, f4 = st.columns([3, 3, 3, 1])
kom = f1.multiselect("Komoditas", OPS["f_kom"], key="f_kom")
mod = f2.multiselect("Model", OPS["f_mod"], key="f_mod")
fs = f3.multiselect("Set fitur", OPS["f_fs"], key="f_fs")
f4.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
f4.button("Reset", on_click=_reset)


def saring(d):
    return d[d.Komoditas.isin(kom) & d.Model.isin(mod) & d.FiturSet.isin(fs)].copy()


def plot_skill(d, warna):
    d = d.copy()
    d["Label"] = d["Model"] + " | " + d["FiturSet"]
    d["Menang"] = d["Tahun_menang_vs_REF"].astype(str) + "/" + d["n_tahun"].astype(str)
    d["Ada_sinyal"] = d["Ada_sinyal"].astype(str)
    kw = dict(color_discrete_map=MODEL_WARNA) if warna == "Model" else {}
    fig = px.scatter(d, x="Label", y="Skill_vs_REF", color=warna, symbol="Ada_sinyal",
                     symbol_map={"True": "star", "False": "circle"}, facet_row="Komoditas",
                     error_y=d["CI_REF_atas"] - d["Skill_vs_REF"],
                     error_y_minus=d["Skill_vs_REF"] - d["CI_REF_bawah"],
                     hover_data=["Menang", "CI_REF_bawah", "CI_REF_atas", "p_tanda", "Ada_sinyal"],
                     labels={"Skill_vs_REF": "Skill vs REF (CI 90%)"},
                     height=260 * max(1, d.Komoditas.nunique()), **kw)
    fig.update_traces(marker_size=11)
    fig.update_yaxes(matches=None)
    return garis_nol(fig)


with st.expander("Cara membaca grafik"):
    st.markdown("- **Skill > 0:** model lebih baik dari baseline REF pada data uji; **< 0:** lebih buruk.\n"
                "- **Batang:** CI 90% hasil bootstrap per tahun uji. Bila CI melewati 0, selisih dari baseline belum pasti.\n"
                "- **Bintang:** memenuhi kriteria Ada_sinyal (skill > 0, batas bawah CI > 0, menang di > 50% tahun uji). "
                "Skill positif saja belum berarti ada sinyal.")

t1, t2, t3 = st.tabs(["Hasil utama", "Sensitivitas", "Error per tahun"])

with t1:
    d = saring(utama)
    fig = plot_skill(d, "Model")
    fig.update_layout(title="Seberapa baik model dibandingkan baseline?")
    tampil(fig)
    st.caption("Bintang = Ada_sinyal. Batang = CI 90% bootstrap per tahun uji (B=2000).")
    insight("temuan", "Jagung · EBM · Iklim lokal adalah satu-satunya kombinasi berstatus Ada_sinyal dari 18 "
                      "kombinasi (skill vs REF 0,160; CI 90% 0,064–0,237; menang 7 dari 9 tahun).")
    insight("batas", "Tanpa koreksi uji berganda dan dengan hanya 7–9 tahun uji per komoditas, temuan ini "
                     "indikatif, bukan bukti kausal.")
    with st.expander("Detail metrik dan hasil evaluasi"):
        st.dataframe(d[["Komoditas", "Model", "FiturSet", "n_baris", "n_tahun", "Skill_vs_REF",
                        "CI_REF_bawah", "CI_REF_atas", "Tahun_menang_vs_REF", "p_tanda", "Ada_sinyal",
                        "MAE", "RMSE"]], hide_index=True, use_container_width=True)

with t2:
    s1 = muat(f"{REAL}/ringkasan_sensitivitas.csv")
    s2 = muat(f"{REAL_R2}/ringkasan_sensitivitas.csv")
    if s1 is not None:
        s1["Sumber"] = "filterfix"
        if s2 is not None:
            s2 = s2[s2.Model.str.startswith("EBM")].copy()
            s2["Sumber"] = "filterfix_r2ebm (Jagung EBM)"
            s1 = pd.concat([s1, s2], ignore_index=True)
        d = saring(s1)
        skn = st.multiselect("Skenario", sorted(d.Skenario.unique()), default=sorted(d.Skenario.unique()))
        d = d[d.Skenario.isin(skn)]
        d = d[d.Model != "Nol"]
        fig = plot_skill(d, "Skenario")
        fig.update_layout(title="Apakah hasil bertahan di skenario sensitivitas?")
        tampil(fig)
        insight("batas", "Sensitivitas Ridge/Panel FE/Bayes FE hanya untuk Iklim+ENSO; EBM hanya pada Jagung "
                         "· Iklim lokal. Skenario tanpa_leverage_tinggi mengurangi jumlah tahun uji.")
        with st.expander("Tabel sensitivitas"):
            st.dataframe(d, hide_index=True, use_container_width=True)

with t3:
    pt = muat(f"{REAL}/metrik_per_tahun_utama.csv")
    if pt is not None:
        pt2 = tambah_komoditas_per_tahun(pt)
        if pt2 is None:
            st.error("Kolom `Komoditas` tidak ada di metrik_per_tahun_utama.csv dan blok komoditas "
                     "tidak dapat disimpulkan dengan aman.")
        else:
            met = st.radio("Metrik", ["RMSE", "MAE"], horizontal=True)
            d = saring(pt2)
            fig = px.line(d, x="Tahun", y=met, color="Model", line_dash="FiturSet", markers=True,
                          color_discrete_map=MODEL_WARNA, facet_row="Komoditas",
                          height=260 * max(1, d.Komoditas.nunique()),
                          title="Tahun mana yang paling sulit diprediksi?")
            tampil(fig)
            st.caption("Komoditas disimpulkan dari urutan blok berkas (Padi, Jagung, Cabai Rawit).")
            insight("batas", "Error per tahun dipakai untuk melihat tahun yang mendominasi kesalahan "
                             "(mis. padi 2019), bukan untuk menilai model per tahun.")
