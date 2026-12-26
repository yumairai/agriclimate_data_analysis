"""Tema, CSS, tema Plotly, dan komponen UI. Hanya presentasi: tidak menyentuh data/perhitungan."""
from string import Template
import streamlit as st
import plotly.graph_objects as go
import plotly.io as pio

# ---- Design tokens (ubah warna di sini) ----
C = dict(bg="#0B1120", side="#101827", card="#151F32", hover="#1E293B", border="#2B374D",
         aksen="#3459D1", teks="#F1F5F9", teks2="#94A3B8", muted="#64748B")
PALET = ["#91D5F5", "#B5E5A2", "#F3A9BD", "#B5B4F5", "#F6D58A", "#79D5CC"]
KOMODITAS_WARNA = {"Padi": "#91D5F5", "Jagung": "#F6D58A", "Cabai Rawit": "#F3A9BD",
                   "padi": "#91D5F5", "jagung": "#F6D58A", "cabai_rawit": "#F3A9BD", "cabai": "#F3A9BD"}
MODEL_WARNA = {"Ridge": "#B5B4F5", "EBM": "#79D5CC", "EBM sederhana": "#79D5CC",
               "Panel FE": "#F6D58A", "Bayes FE": "#F3A9BD", "Nol": "#64748B", "REF": "#64748B"}
STATUS_WARNA = {"Ada sinyal": "#B5E5A2", "Tidak ada sinyal": "#64748B"}

_CSS = Template("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Plus+Jakarta+Sans:wght@600;700&display=swap');
html, body, .stApp { font-family: 'Inter', system-ui, -apple-system, 'Segoe UI', sans-serif; font-variant-numeric: tabular-nums; }
.block-container { padding: 2rem 2.5rem 3rem; max-width: 1400px; }
[data-testid="stSidebar"] { background: $side; border-right: 1px solid $border; }
h1, h2, h3 { font-family: 'Plus Jakarta Sans', 'Inter', sans-serif; }
h1 { font-size: 28px !important; font-weight: 700 !important; letter-spacing: -0.01em; }
h2 { font-size: 19px !important; font-weight: 600 !important; }
h3 { font-size: 15px !important; font-weight: 500 !important; color: $teks2; }
[data-testid="stMetric"] { background: $card; border: 1px solid $border; border-radius: 14px; padding: 16px 20px; }
[data-testid="stMetricValue"] { font-size: 30px; font-weight: 600; }
[data-testid="stMetricLabel"] { color: $teks2; }
[data-testid="stDataFrame"] { border: 1px solid $border; border-radius: 12px; overflow: hidden; }
[data-testid="stPlotlyChart"] { background: $card; border: 1px solid $border; border-radius: 14px; padding: 8px; }
[data-testid="stAlert"] { background: $card; border: 1px solid $border; border-radius: 12px; }
[data-testid="stExpander"] { background: $card; border: 1px solid $border; border-radius: 12px; }
button[data-baseweb="tab"] { font-size: 13px; font-weight: 500; }
.crumb { color: $muted; font-size: 12px; margin-bottom: 4px; }
.pdesc { color: $teks2; font-size: 14px; margin: -6px 0 18px; max-width: 820px; }
.hero { background: linear-gradient(135deg, #151F32 0%, #101827 100%); border: 1px solid $border; border-radius: 16px;
        padding: 28px 32px; margin-bottom: 18px;
        background-image: linear-gradient(135deg, #151F32 0%, #101827 100%),
          linear-gradient(rgba(145,213,245,.05) 1px, transparent 1px), linear-gradient(90deg, rgba(145,213,245,.05) 1px, transparent 1px);
        background-size: auto, 28px 28px, 28px 28px; }
.hero h1 { margin: 0 0 6px; } .hero p { color: $teks2; margin: 0; max-width: 700px; }
.hero .tag { color: #91D5F5; font-size: 12px; letter-spacing: .06em; text-transform: uppercase; margin-bottom: 8px; }
.kpi { background: $card; border: 1px solid $border; border-radius: 14px; padding: 18px 20px; transition: background .15s; animation: kfade .2s ease-out; }
.kpi:hover { background: $hover; }
.kpi-l { color: $teks2; font-size: 12px; } .kpi-v { font-size: 30px; font-weight: 600; margin: 4px 0; } .kpi-s { color: $muted; font-size: 11.5px; }
.kpi.biru { border-left: 3px solid #91D5F5; } .kpi.hijau { border-left: 3px solid #B5E5A2; }
.kpi.kuning { border-left: 3px solid #F6D58A; } .kpi.merah { border-left: 3px solid #F3A9BD; } .kpi.abu { border-left: 3px solid #64748B; }
.ins { background: rgba(21,31,50,.6); border: 1px solid $border; border-radius: 12px; padding: 14px 18px; margin: 10px 0; }
.ins b { font-size: 12px; letter-spacing: .02em; } .ins p { margin: 6px 0 0; color: $teks2; font-size: 13.5px; }
.card { background: $card; border: 1px solid $border; border-radius: 14px; padding: 18px 20px; height: 100%; transition: background .15s; }
.card:hover { background: $hover; } .card h4 { margin: 0 0 6px; font-size: 15px; } .card p { color: $teks2; font-size: 13px; margin: 0 0 6px; }
.card .st { font-size: 12px; color: #91D5F5; }
.empty { border: 1px dashed $border; border-radius: 12px; padding: 18px; color: $muted; text-align: center; font-size: 13px; }
.istilah { border-bottom: 1px dotted $muted; cursor: help; }
#MainMenu, footer { visibility: hidden; }
@keyframes kfade { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: none; } }
@media (prefers-reduced-motion: reduce) { .kpi { animation: none; transition: none; } .card { transition: none; } }
</style>""")


def pasang():
    """Panggil sekali di app.py setelah set_page_config. Berlaku juga untuk semua halaman lama."""
    st.markdown(_CSS.substitute(**C), unsafe_allow_html=True)
    pio.templates["skripsi"] = go.layout.Template(layout=dict(
        colorway=PALET, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, system-ui, sans-serif", color=C["teks2"], size=12),
        xaxis=dict(showgrid=False, linecolor=C["border"], zeroline=False),
        yaxis=dict(gridcolor=C["border"], zeroline=False),
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(size=11)),
        hoverlabel=dict(bgcolor=C["hover"], bordercolor=C["border"], font_color=C["teks"]),
        margin=dict(l=48, r=24, t=56, b=44), title=dict(font=dict(size=15, color=C["teks"]))))
    pio.templates.default = "skripsi"
    # Halaman lama memanggil st.plotly_chart(...) tanpa theme=None; paksa agar template di atas tidak ditimpa Streamlit.
    if not getattr(st.plotly_chart, "_skripsi", False):
        _asli = st.plotly_chart
        def _pc(fig, *a, **k):
            k.setdefault("theme", None)
            return _asli(fig, *a, **k)
        _pc._skripsi = True
        st.plotly_chart = _pc


def tampil(fig, key=None):
    try:
        st.plotly_chart(fig, width="stretch", theme=None, key=key)
    except TypeError:  # Streamlit lama
        st.plotly_chart(fig, use_container_width=True, theme=None, key=key)


def garis_nol(fig, y=0, label="Baseline (REF)"):
    fig.add_hline(y=y, line_dash="dash", line_color=C["muted"], annotation_text=label,
                  annotation_font_color=C["muted"])
    return fig


def header(judul, deskripsi="", crumb=""):
    if crumb:
        st.markdown(f'<div class="crumb">{crumb}</div>', unsafe_allow_html=True)
    st.title(judul)
    if deskripsi:
        st.markdown(f'<div class="pdesc">{deskripsi}</div>', unsafe_allow_html=True)


def kpi(label, nilai, ket="", nada="biru"):
    st.markdown(f'<div class="kpi {nada}"><div class="kpi-l">{label}</div>'
                f'<div class="kpi-v">{nilai}</div><div class="kpi-s">{ket}</div></div>', unsafe_allow_html=True)


_INS = {"temuan": ("◆", "Temuan utama"), "tafsir": ("◇", "Interpretasi"),
        "batas": ("▲", "Keterbatasan data"), "metode": ("●", "Catatan metode")}


def insight(jenis, teks):
    ikon, judul = _INS[jenis]
    st.markdown(f'<div class="ins"><b>{ikon} {judul}</b><p>{teks}</p></div>', unsafe_allow_html=True)


def kartu(judul, teks, status=""):
    st.markdown(f'<div class="card"><h4>{judul}</h4><p>{teks}</p><div class="st">{status}</div></div>',
                unsafe_allow_html=True)


def kosong(pesan="Data belum tersedia untuk bagian ini."):
    st.markdown(f'<div class="empty">{pesan}</div>', unsafe_allow_html=True)


ISTILAH = {
    "Skill Score": "1 − SSE_model/SSE_REF. Positif berarti lebih baik dari baseline.",
    "REF": "Baseline: rata-rata anomali per wilayah dari data latih.",
    "LOYO": "Leave-One-Year-Out: satu tahun ditahan sebagai data uji pada tiap iterasi.",
    "CI": "Interval kepercayaan 90% dari bootstrap per tahun.",
    "MDE": "Minimum Detectable Effect: pangsa sinyal terkecil dengan daya ≥ 0,8 dan FP ≤ 0,1.",
    "ONI": "Oceanic Niño Index: rata-rata 3 bulan anomali SST Niño 3.4.",
}


def istilah(k):
    return f'<span class="istilah" title="{ISTILAH[k]}">{k}</span>'


def catatan_metodologi():
    """Satu baris selalu tampak + rincian di expander. Substansi peringatan (a)-(d) dipertahankan + temuan audit."""
    st.caption("Evaluasi kecukupan data, bukan prediksi maupun klaim kausal.")
    with st.expander("Catatan metodologi — baca sebelum menafsirkan hasil"):
        st.markdown(
            "- **Tujuan:** menilai apakah data cukup untuk mendeteksi sinyal, bukan memprediksi atau membuktikan sebab-akibat.\n"
            "- **Label El Niño:** `Nino_JJASON_t` = rata-rata ONI Jun–Nov tahun t, berlabel El Niño bila ≥ +0,5. "
            "Ini bukan definisi episode CPC; beberapa tahun sampel (2016, 2018, 2019, 2020, 2024) bertumpang tindih dengan episode CPC tetapi berlabel Netral/La Niña.\n"
            "- **Data sintetis:** efek yang ditanam adalah stres iklim lokal, bukan ENSO. V6 hanya batas atas (FP tidak bermakna). "
            "Replikasi V0 terhadap data riil lemah. Bootstrap sintetis B=500; data riil B=2000.\n"
            "- **Hasil riil:** hanya 1 dari 18 kombinasi (Jagung, EBM, Iklim lokal) berstatus Ada_sinyal, tanpa koreksi uji berganda "
            "dan dengan satu tahun berlabel El Niño per komoditas; baca sebagai hipotesis.\n"
            "- **Interpretasi:** PDP dan koefisien Bayes FE berasal dari model yang dilatih ulang pada seluruh baris layak, bukan dari LOYO."
        )
