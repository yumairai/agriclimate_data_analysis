import plotly.express as px
import streamlit as st
from utils.data import muat, SAP
from utils.style import tampil, kpi, insight, garis_nol, header

header("Bagaimana Jika Kita Memiliki Data yang Lebih Baik?",
       "Simulasi data sintetis (Ridge, Iklim+ENSO; 20 seed, B=500) untuk melihat kondisi yang memengaruhi kemampuan deteksi sinyal.",
       "Riset › Eksperimen Sintetis")
mde = muat(f"{SAP}/tabel_mde.csv", str_cols=("MDE",))
if mde is None:
    st.stop()

with st.expander("Data riil vs data sintetis"):
    st.markdown("- **Data riil:** hasil panen BPS/Distanhor dan iklim sebenarnya; jumlah tahun dan kualitasnya terbatas.\n"
                "- **Data sintetis (semi-sintetis):** fitur iklim dari data riil, tetapi hasil panen dibuat dengan efek yang ditanam. "
                "Karena kebenarannya diketahui, kita bisa mengukur kapan sinyal terdeteksi.\n"
                "- Hasil sintetis **bukan** bukti empiris tentang El Niño: efek yang ditanam adalah stres iklim lokal.")

kom = st.selectbox("Komoditas", sorted(mde["Komoditas"].unique()))
d = mde[mde.Komoditas == kom]

cols = st.columns(3)
for c, v in zip(cols, ["V0_replika", "V2c_34thn", "V5_34thn_bersih"]):
    r = d[d.Versi == v]
    if r.empty:
        continue
    r = r.iloc[0]
    tercapai = not str(r["MDE"]).startswith(">")
    with c:
        kpi(f"MDE · {v}", str(r["MDE"]), f"FP = {r['FP']:.2f}; " + ("tercapai" if tercapai else "tidak tercapai di grid"),
            "hijau" if tercapai else "kuning")

kol = {"Daya_p0.00": 0.0, "Daya_p0.05": 0.05, "Daya_p0.10": 0.10, "Daya_p0.20": 0.20, "Daya_p0.40": 0.40}
long = d.melt(id_vars=["Versi", "FP"], value_vars=list(kol), var_name="k", value_name="Daya")
long["Pangsa"] = long["k"].map(kol)


def kurva(dd, judul):
    fig = px.line(dd, x="Pangsa", y="Daya", color="Versi", markers=True, title=judul,
                  range_y=[0, 1.02], labels={"Pangsa": "Pangsa varians efek iklim"})
    fig.add_hline(y=0.8, line_dash="dash", annotation_text="ambang daya 0,8")
    fig.add_hline(y=0.1, line_dash="dot", annotation_text="ambang FP 0,1")
    return fig


c1, c2 = st.columns(2)
with c1:
    tampil(kurva(long[long.Versi != "V6_ideal"], "Berapa kuat sinyal agar terdeteksi? (pangsa 0 = FP)"))
with c2:
    tampil(kurva(long[long.Versi == "V6_ideal"], "V6: batas atas, FP tidak bermakna"))
    st.caption("V6 memuat fitur lokal sintetik yang membawa sinyal, sehingga FP = 1,0 tidak "
               "menggambarkan laju positif palsu.")

insight("temuan", "Untuk jagung dan cabai rawit, MDE 0,20 baru tercapai pada V2c dan V5 (34 tahun); "
                  "padi V5 mencapai 0,40; V0 (jumlah tahun riil) tidak mencapai daya 0,8 sampai pangsa 0,40.")
insight("batas", "V6 hanya batas atas (FP tidak bermakna). Efek yang ditanam adalah stres iklim lokal, bukan ENSO. "
                 "Sapuan memakai B=500 dan ambang skill ≥ 0,02 pada definisi deteksi.")

st.markdown("## Skill dan plafon")
hs = muat(f"{SAP}/hasil_sapuan.csv")
if hs is not None:
    h = hs[(hs.Komoditas == kom) & (hs.Model == "Ridge")]
    opsi = sorted(h.FiturSet.unique())
    fs = st.selectbox("Set fitur", opsi, index=opsi.index("Iklim+ENSO") if "Iklim+ENSO" in opsi else 0)
    g = h[h.FiturSet == fs].groupby(["Versi", "Pangsa"], as_index=False)[["Skill_vs_REF", "Plafon_vs_REF"]].median()
    a, b = st.columns(2)
    with a:
        tampil(garis_nol(px.line(g, x="Pangsa", y="Skill_vs_REF", color="Versi", markers=True,
                                 title="Seberapa baik model? (median atas seed)")))
    with b:
        tampil(garis_nol(px.line(g, x="Pangsa", y="Plafon_vs_REF", color="Versi", markers=True,
                                 title="Plafon oracle (bukan batas matematis mutlak)")))

st.markdown("## Apa yang membatasi deteksi?")
pf = muat(f"{SAP}/tabel_penguraian_faktor.csv")
if pf is not None:
    p = pf[pf.Komoditas == kom]
    tampil(garis_nol(px.bar(p, x="Faktor", y="dSkill", color="Faktor",
                            title="Perubahan skill akibat tiap faktor"), label="tanpa perubahan"))
    with st.expander("Tabel penguraian faktor"):
        st.dataframe(p, hide_index=True, use_container_width=True)

with st.expander("MDE (apa adanya)"):
    st.dataframe(mde, hide_index=True, use_container_width=True)
    st.caption("Deteksi = Ada_sinyal dan skill ≥ 0,02 (sesuai notebook sapuan). MDE = pangsa grid terkecil "
               "dengan daya ≥ 0,8 dan FP ≤ 0,1, tanpa interpolasi.")
eb = muat(f"{SAP}/ebm_ringkas.csv")
if eb is not None:
    with st.expander("Ringkasan EBM sintetis (10 seed; V0 & V5; Iklim lokal; pangsa 0 dan 0,20)"):
        st.dataframe(eb, hide_index=True, use_container_width=True)
