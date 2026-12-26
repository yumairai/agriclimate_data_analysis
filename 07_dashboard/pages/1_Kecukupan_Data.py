import plotly.express as px
import streamlit as st
from utils.data import muat, REAL, PROFIL
from utils.style import tampil, kpi, insight, header, KOMODITAS_WARNA

header("Seberapa Baik Data yang Tersedia?",
       "Memahami ketersediaan, variasi, dan keterbatasan data sebelum evaluasi model.",
       "Riset › Kecukupan Data")

enso = muat(f"{PROFIL}/profil_enso_sampel.csv")
if enso is not None:
    cols = st.columns(len(enso))
    for c, (_, r) in zip(cols, enso.iterrows()):
        with c:
            kpi(f"{r['Komoditas']}: tahun berlabel El Niño", f"{r['n_tahun_El_Nino']} dari {r['n_tahun_sampel']} tahun",
                f"Tahun berlabel El Niño: {r['Tahun_El_Nino']}", "kuning")

kiri, kanan = st.columns(2)
tgt = muat(f"{PROFIL}/profil_target.csv")
with kiri:
    if tgt is not None:
        long = tgt.melt(id_vars="Komoditas",
                        value_vars=["Pct_antar_tahun_marginal", "Pct_antar_wilayah_marginal"],
                        var_name="Sumber", value_name="Persen")
        long["Sumber"] = long["Sumber"].map({"Pct_antar_tahun_marginal": "Antar-tahun",
                                             "Pct_antar_wilayah_marginal": "Antar-wilayah"})
        fig = px.bar(long, x="Persen", y="Komoditas", color="Sumber", barmode="group", orientation="h",
                     labels={"Persen": "% varians target"}, title="Dari mana variasi target berasal?",
                     color_discrete_map={"Antar-tahun": "#91D5F5", "Antar-wilayah": "#F6D58A"})
        tampil(fig)
sse = muat(f"{PROFIL}/profil_sse_teratas.csv")
with kanan:
    if sse is not None:
        fig = px.bar(sse, x="Komoditas", y="Porsi_tahun_terbesar", text="Tahun_terbesar", color="Komoditas",
                     color_discrete_map=KOMODITAS_WARNA, title="Seberapa besar satu tahun mendominasi error?",
                     labels={"Porsi_tahun_terbesar": "Porsi SSE tahun terbesar"})
        fig.update_layout(showlegend=False)
        tampil(fig)

insight("temuan", "Setiap komoditas hanya punya satu tahun berlabel El Niño di sampel (padi dan jagung: 2015; "
                  "cabai rawit: 2023). Pada padi, tahun 2019 saja membawa sekitar 48% dari SSE uji.")
insight("batas", "Dengan satu tahun El Niño per komoditas, pengaruh ENSO tidak dapat dipisahkan dari variasi "
                 "antar-tahun lain. Label El Niño = Nino_JJASON_t ≥ 0,5, bukan episode CPC.")

st.markdown("## Detail")
if tgt is not None:
    with st.expander("Tabel varians target"):
        st.dataframe(tgt, hide_index=True, use_container_width=True)
if enso is not None:
    with st.expander("Tahun sampel dan tahun berlabel El Niño"):
        st.dataframe(enso, hide_index=True, use_container_width=True)
if sse is not None:
    with st.expander("Porsi SSE teratas"):
        st.dataframe(sse, hide_index=True, use_container_width=True)
fit = muat(f"{PROFIL}/profil_fitur.csv")
if fit is not None:
    with st.expander("Profil fitur"):
        st.dataframe(fit, hide_index=True, use_container_width=True)
lap = muat(f"{REAL}/laporan_filter_fold.csv")
if lap is not None:
    with st.expander("Laporan filter fold"):
        st.dataframe(lap, hide_index=True, use_container_width=True)
