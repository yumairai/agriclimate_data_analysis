import plotly.express as px
import streamlit as st
from utils.data import muat, gambar, REAL
from utils.style import tampil, insight, header, KOMODITAS_WARNA

header("Memahami Hubungan di Balik Hasil Model",
       "Pola hubungan variabel iklim dan produktivitas dari hasil interpretasi model.",
       "Riset › Interpretasi")
st.info("Model **dilatih ulang pada seluruh baris layak** dengan **target loglinear statis**; "
        "ini **bukan** hasil LOYO. PDP dibuat untuk set Iklim+ENSO (EBM) meskipun set itu tanpa sinyal. "
        "Koefisien berasal dari Bayes FE, bukan Ridge.")

nama = {"Padi": "padi", "Jagung": "jagung", "Cabai Rawit": "cabai_rawit"}
kom = st.selectbox("Komoditas", list(nama))
st.markdown("## Bagaimana variabel memengaruhi keluaran model? (PDP EBM)")
gambar(f"{REAL}/fig_pdp_ebm_{nama[kom]}.png")
with st.expander("Cara membaca PDP"):
    st.markdown("Kurva menunjukkan perubahan rata-rata keluaran model saat satu variabel berubah dan lainnya dijaga tetap. "
                "Ini pola hubungan menurut model, bukan bukti sebab-akibat.")

st.markdown("## Seberapa besar tiap koefisien? (Bayes FE terstandar)")
k = muat(f"{REAL}/koefisien_bayes_fe_{nama[kom]}.csv")
if k is not None:
    fig = px.bar(k, x="Fitur", y="Koef_terstandar", error_y="SD_posterior",
                 color_discrete_sequence=[KOMODITAS_WARNA[kom]])
    tampil(fig)
    with st.expander("Tabel koefisien"):
        st.dataframe(k, hide_index=True, use_container_width=True)

insight("batas", "Grafik dan koefisien ini menggambarkan kecocokan pada data yang sama dengan pelatihan, "
                 "bukan kemampuan prediksi. Feature importance EBM dan koefisien Ridge belum tersedia.")
insight("metode", "Tidak ada klaim kausal: hubungan yang tampak adalah asosiasi statistik pada sampel yang kecil.")
