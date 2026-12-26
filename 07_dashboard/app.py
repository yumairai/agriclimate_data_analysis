import streamlit as st

st.set_page_config(page_title="AgriClimate Analytics", page_icon=":material/eco:", layout="wide")

from utils.style import pasang, catatan_metodologi
pasang()
try:
    st.logo("assets/images/logo.svg", size="large")
except Exception:
    pass

pg = st.navigation({
    "Umum": [st.Page("pages/0_Ringkasan.py", title="Ringkasan", icon=":material/dashboard:", default=True)],
    "Riset": [
        st.Page("pages/1_Kecukupan_Data.py", title="Kecukupan Data", icon=":material/fact_check:"),
        st.Page("pages/2_Evaluasi_Data_Riil.py", title="Evaluasi Data Riil", icon=":material/analytics:"),
        st.Page("pages/3_Eksperimen_Sintetis.py", title="Eksperimen Sintetis", icon=":material/science:"),
        st.Page("pages/4_Interpretasi.py", title="Interpretasi", icon=":material/insights:"),
    ],
})
with st.sidebar:
    st.caption("Research Dashboard · Skripsi Teknik Informatika, FMIPA Unpad")
catatan_metodologi()
pg.run()
