"""Tema, CSS, tema Plotly, dan komponen UI. Hanya presentasi: tidak menyentuh data/perhitungan."""
import re
from pathlib import Path
from string import Template
import streamlit as st
import plotly.graph_objects as go
import plotly.io as pio

# ---- Design tokens ----
THEME = "botanical"   # "botanical" (midnight navy + emerald + lime) | "atlas" | "navy". Samakan .streamlit/config.toml
_DEF = dict(neg="#F28B82", warn="#F4C76B", emerald="#00804C", mantis="#74C365", blue="#1E488F", navy="#001F3F",
            mono="'IBM Plex Mono'", card2="#06213A")
_TEMA = {
    "botanical": dict(bg="#00182F", side="#001B34", card="#082740", card2="#06213A", hover="#10334D", border="#244158",
                      aksen="#DBE64C", aksen_teks="#DBE64C", teks="#F6F7ED", teks2="#B9CBD7", muted="#8CA6B9",
                      glow1="rgba(30,72,143,.30)", glow2="rgba(0,128,76,.16)",
                      judul="'Manrope'", badan="'Inter'",
                      font_url="family=Manrope:wght@500;600;700&family=Inter:wght@400;500;600&family=IBM+Plex+Mono:wght@500"),
    "navy": dict(bg="#0B1120", side="#101827", card="#151F32", card2="#101827", hover="#1E293B", border="#2B374D",
                 aksen="#3459D1", aksen_teks="#91D5F5", teks="#F1F5F9", teks2="#94A3B8", muted="#64748B",
                 glow1="rgba(52,89,209,.10)", glow2="rgba(121,213,204,.05)",
                 judul="'Plus Jakarta Sans'", badan="'Inter'",
                 font_url="family=Inter:wght@400;500;600&family=Plus+Jakarta+Sans:wght@600;700"),
    "atlas": dict(bg="#101318", side="#0C0F13", card="#1B2028", card2="#191E26", hover="#222833", border="#2C333E",
                  aksen="#F4D44D", aksen_teks="#F4D44D", teks="#F5F5F0", teks2="#A5ABB5", muted="#7B828E",
                  glow1="rgba(244,212,77,.055)", glow2="rgba(184,199,122,.04)",
                  judul="'Space Grotesk'", badan="'DM Sans'",
                  font_url="family=DM+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;700"),
}
C = {**_DEF, **_TEMA[THEME]}
# Warna grafik: lime dipakai selektif; hijau tidak dipakai sebagai "semua berhasil".
PALET = ["#DBE64C", "#74C365", "#5792D5", "#B9D7F5", "#F4C76B", "#F28B82", "#00804C"]
SEQUENTIAL = ["#001F3F", "#1E488F", "#00804C", "#74C365", "#DBE64C"]
DIVERGING = [[0, "#F28B82"], [0.5, "#10334D"], [1, "#74C365"]]   # pusat netral pada 0 (set zmid=0)
KOMODITAS_WARNA = {"Padi": "#B9D7F5", "Jagung": "#F4C76B", "Cabai Rawit": "#F28B82",
                   "padi": "#B9D7F5", "jagung": "#F4C76B", "cabai_rawit": "#F28B82", "cabai": "#F28B82"}
MODEL_WARNA = {"Ridge": "#5792D5", "EBM": "#DBE64C", "EBM sederhana": "#DBE64C",
               "Panel FE": "#B9D7F5", "Bayes FE": "#F28B82", "Nol": "#8CA6B9", "REF": "#8CA6B9"}
STATUS_WARNA = {"Ada sinyal": "#DBE64C", "Tidak ada sinyal": "#5B7388"}
_ICON_DIR = Path(__file__).resolve().parent.parent / "assets" / "icons"


def ikon(nama, ukuran=18, warna=None):
    """Ikon Lucide (SVG inline) dari assets/icons/<nama>.svg. Kosong bila berkas tidak ada."""
    try:
        svg = (_ICON_DIR / f"{nama}.svg").read_text(encoding="utf-8")
    except Exception:
        return ""
    warna = warna or C["aksen_teks"]
    svg = svg.replace('width="24"', f'width="{ukuran}"').replace('height="24"', f'height="{ukuran}"')
    svg = svg.replace('stroke="currentColor"', f'stroke="{warna}"')
    return f'<span style="display:inline-flex;vertical-align:-3px">{svg}</span>'


_CSS = Template("""
<style>
@import url('https://fonts.googleapis.com/css2?$font_url&display=swap');
:root { --bg:$bg; --card:$card; --border:$border; --lime:$aksen; --emerald:$emerald; --mantis:$mantis; --blue:$blue;
        --r-card:16px; --r-btn:10px; --t-fast:170ms; }
html, body, .stApp { font-family: $badan, system-ui, -apple-system, 'Segoe UI', sans-serif; font-variant-numeric: tabular-nums; }
.stApp { background:
  radial-gradient(ellipse at 100% 0%, $glow1, transparent 42%),
  radial-gradient(ellipse at 0% 100%, $glow2, transparent 40%), $bg; }
.block-container { padding: 5rem 2.5rem 3rem; max-width: 1400px; }
h1, h2, h3 { font-family: $judul, $badan, sans-serif; }
h1 { font-size: 30px !important; font-weight: 700 !important; letter-spacing: -0.03em; }
h2 { font-size: 20px !important; font-weight: 600 !important; letter-spacing: -0.02em; }
h3 { font-size: 15px !important; font-weight: 500 !important; color: $teks2; }
p, li, label { font-size: 13.5px; }

/* ---- Sidebar ---- */
[data-testid="stSidebar"] { background: $side; border-right: 1px solid $border; }
[data-testid="stSidebarNavLink"], [data-testid="stSidebarNav"] a { border-radius: 10px; margin: 2px 6px; transition: background var(--t-fast) ease, color var(--t-fast) ease; }
[data-testid="stSidebarNavLink"]:hover, [data-testid="stSidebarNav"] a:hover { background: $hover; }
[data-testid="stSidebarNavLink"][aria-current="page"], [data-testid="stSidebarNav"] a[aria-current="page"] {
  background: rgba(219,230,76,.14); color: $aksen; box-shadow: inset 3px 0 0 $aksen; font-weight: 600; }
[data-testid="stSidebarNavLink"][aria-current="page"] span, [data-testid="stSidebarNav"] a[aria-current="page"] span { color: $aksen; }
[data-testid="stNavSectionHeader"], [data-testid="stSidebarNavSeparator"] { text-transform: uppercase; letter-spacing: .12em; font-size: 10.5px; color: $muted; }

/* ---- Komponen widget ---- */
button[kind="primary"], [data-testid="stBaseButton-primary"] { background: $aksen; color: $navy; border: none; border-radius: var(--r-btn); font-weight: 600; transition: filter var(--t-fast), transform var(--t-fast); }
button[kind="primary"]:hover, [data-testid="stBaseButton-primary"]:hover { filter: brightness(1.08); transform: translateY(-1px); color: $navy; }
button[kind="secondary"], [data-testid="stBaseButton-secondary"] { background: transparent; border: 1px solid $border; color: $teks; border-radius: var(--r-btn); transition: border-color var(--t-fast), background var(--t-fast); }
button[kind="secondary"]:hover, [data-testid="stBaseButton-secondary"]:hover { border-color: $aksen; background: $hover; color: $teks; }
[data-baseweb="select"] > div, [data-baseweb="input"] > div, [data-baseweb="textarea"] { background: $hover !important; border-color: $border !important; border-radius: 10px !important; }
[data-baseweb="select"] > div:focus-within, [data-baseweb="input"] > div:focus-within { border-color: $aksen !important; box-shadow: 0 0 0 2px rgba(219,230,76,.25) !important; }
[data-baseweb="tag"], [data-baseweb="tag"] *, [data-testid="stMultiSelect"] [data-baseweb="tag"] span,
[data-testid="stMultiSelect"] [data-baseweb="tag"] p { color: #00182F !important; font-weight: 600 !important; }
[data-tag], [data-tag] span, [data-tag] button { color: #00182F !important; font-weight: 600 !important; }
[data-tag] svg path { stroke: #00182F !important; }
[data-baseweb="tag"] svg, [data-baseweb="tag"] svg * { fill: #00182F !important; color: #00182F !important; }
[data-testid="stMultiSelect"] [data-baseweb="select"] :not(input) { color: #00182F !important; }
[data-testid="stMultiSelect"] [data-baseweb="select"] svg, [data-testid="stMultiSelect"] [data-baseweb="select"] svg * { fill: #00182F !important; }
button[data-baseweb="tab"] { font-size: 13px; font-weight: 500; color: $teks2; }
button[data-baseweb="tab"][aria-selected="true"] { color: $aksen; }
[data-baseweb="tab-highlight"] { background-color: $aksen !important; height: 2px !important; }
[data-baseweb="tab-border"] { background-color: $border !important; }
[data-testid="stPageLink"] { margin-top: 10px; }
[data-testid="stPageLink"] a { border: 1px solid $border; border-radius: 10px; padding: 6px 12px; transition: border-color var(--t-fast), background var(--t-fast); }
[data-testid="stPageLink"] a:hover { border-color: $aksen; background: $hover; }
[data-testid="stMetric"] { background: $card; border: 1px solid $border; border-radius: var(--r-card); padding: 16px 20px; }
[data-testid="stMetricValue"] { font-size: 30px; font-weight: 600; }
[data-testid="stMetricLabel"] { color: $teks2; }
[data-testid="stDataFrame"] { border: 1px solid $border; border-radius: 12px; overflow: hidden; }
[data-testid="stPlotlyChart"] { background: $card; border: 1px solid $border; border-radius: var(--r-card); padding: 8px; }
[data-testid="stAlert"] { background: $card; border: 1px solid $border; border-radius: 12px; }
[data-testid="stExpander"] { background: $card; border: 1px solid $border; border-radius: 12px; }

/* ---- Header halaman ---- */
.crumb { color: $muted; font-size: 11px; letter-spacing: .1em; text-transform: uppercase; margin-bottom: 4px; }
.pdesc { color: $teks2; font-size: 14px; margin: -6px 0 18px; max-width: 820px; }

/* ---- Hero (mesh gradient: terang di sisi dekoratif, gelap di belakang teks) ---- */
.hero { position: relative; overflow: hidden; border: 1px solid $border; border-radius: 18px; padding: 34px 38px; margin-bottom: 20px;
        display: grid; grid-template-columns: 1.1fr .9fr; align-items: center; gap: 20px; min-height: 230px;
        background:
          radial-gradient(ellipse at 90% 100%, rgba(219,230,76,.60) 0%, transparent 45%),
          radial-gradient(ellipse at 75% 70%, rgba(0,128,76,.65) 0%, transparent 60%),
          radial-gradient(ellipse at 100% 0%, rgba(30,72,143,.70) 0%, transparent 55%), $navy;
        background-size: 140% 140%; animation: ambient 24s ease-in-out infinite; }
.hero::before { content: ""; position: absolute; inset: 0; pointer-events: none; background: linear-gradient(90deg, rgba(0,24,47,.92) 0%, rgba(0,24,47,.55) 45%, transparent 75%); }
.hero > * { position: relative; z-index: 1; }
.hero .tag { color: $aksen; font-size: 11.5px; letter-spacing: .16em; text-transform: uppercase; font-weight: 600; margin-bottom: 10px; }
.hero h1 { font-size: 38px !important; line-height: 1.1; margin: 0 0 10px; }
.hero p { color: $teks2; margin: 0 0 18px; max-width: 520px; font-size: 14.5px; }
.hero .cta { display: inline-block; background: $aksen; color: $navy !important; font-weight: 600; font-size: 13px; padding: 9px 18px; border-radius: 10px; text-decoration: none !important; transition: transform var(--t-fast), filter var(--t-fast); }
.hero .cta:hover { transform: translateY(-1px); filter: brightness(1.08); }
.hero .art { justify-self: end; width: 100%; max-width: 340px; opacity: .95; }

/* ---- KPI, kartu, insight ---- */
.kpi { background: linear-gradient(145deg, $card, $card2); border: 1px solid $border; border-radius: var(--r-card); padding: 18px 20px;
       animation: fade-up .4s ease-out both; transition: transform var(--t-fast) ease, border-color var(--t-fast) ease, box-shadow var(--t-fast) ease; }
[data-testid="stColumn"]:nth-child(2) .kpi { animation-delay: .06s; } [data-testid="stColumn"]:nth-child(3) .kpi { animation-delay: .12s; } [data-testid="stColumn"]:nth-child(4) .kpi { animation-delay: .18s; }
.kpi:hover { transform: translateY(-3px); border-color: rgba(219,230,76,.45); box-shadow: 0 12px 28px rgba(0,0,0,.25); }
.kpi-l { color: $teks2; font-size: 11px; letter-spacing: .08em; text-transform: uppercase; }
.kpi-v { font-family: $mono, monospace; font-size: 32px; font-weight: 500; margin: 6px 0 4px; }
.kpi-s { color: $muted; font-size: 11.5px; }
.kpi.biru   { background: linear-gradient(145deg, rgba(30,72,143,.45), $card2); }
.kpi.hijau  { background: linear-gradient(145deg, rgba(0,128,76,.42), $card2); border-left: 3px solid $mantis; }
.kpi.kuning { background: linear-gradient(145deg, rgba(244,199,107,.14), $card2); border-left: 3px solid $warn; }
.kpi.merah  { background: linear-gradient(145deg, rgba(242,139,130,.14), $card2); border-left: 3px solid $neg; }
.kpi.abu    { border-left: 3px solid $muted; }
.kpi.lime   { background: linear-gradient(145deg, rgba(219,230,76,.16), $card2); border-left: 3px solid $aksen; }
.ins { background: rgba(8,39,64,.7); border: 1px solid $border; border-radius: 12px; padding: 14px 18px; margin: 10px 0; }
.ins b { font-size: 11px; letter-spacing: .1em; text-transform: uppercase; color: $aksen; }
.ins p { margin: 6px 0 0; color: $teks2; font-size: 13.5px; }
.card { background: $card; border: 1px solid $border; border-radius: var(--r-card); padding: 18px 20px; height: 100%;
        transition: transform var(--t-fast) ease, border-color var(--t-fast) ease, box-shadow var(--t-fast) ease; }
.card:hover { transform: translateY(-3px); border-color: rgba(219,230,76,.45); box-shadow: 0 12px 28px rgba(0,0,0,.25); }
.card h4 { margin: 0 0 6px; font-size: 15px; font-family: $judul, $badan, sans-serif; } .card p { color: $teks2; font-size: 13px; margin: 0 0 6px; }
.card .st { font-size: 12px; color: $aksen_teks; }
.empty { border: 1px dashed $border; border-radius: 12px; padding: 18px; color: $muted; text-align: center; font-size: 13px; }
.istilah { border-bottom: 1px dotted $muted; cursor: help; }
#MainMenu, footer { visibility: hidden; }

@keyframes fade-up { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: translateY(0); } }
@keyframes ambient { 0%, 100% { background-position: 0% 50%; } 50% { background-position: 100% 50%; } }
@media (prefers-reduced-motion: reduce) { .kpi, .card, .hero { animation: none !important; transition: none !important; } .kpi:hover, .card:hover { transform: none; } }
@media (max-width: 900px) { .hero { grid-template-columns: 1fr; } .hero .art { display: none; } }
</style>""")

_ART = ('<svg class="art" viewBox="0 0 340 190" xmlns="http://www.w3.org/2000/svg" fill="none">'
        '<g stroke="#DBE64C" stroke-opacity=".28"><ellipse cx="250" cy="120" rx="40" ry="22"/><ellipse cx="250" cy="120" rx="75" ry="42"/>'
        '<ellipse cx="250" cy="120" rx="110" ry="62"/><ellipse cx="250" cy="120" rx="145" ry="82"/></g>'
        '<path d="M40 150 L95 118 L140 132 L195 84 L250 98 L305 52" stroke="#F6F7ED" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" stroke-opacity=".9"/>'
        '<g fill="#DBE64C"><circle cx="95" cy="118" r="3.5"/><circle cx="195" cy="84" r="3.5"/><circle cx="305" cy="52" r="4.5"/></g>'
        '<path d="M60 170 q10-22 28-24 q-2 18-28 24z M74 170 q14-16 34-12 q-8 14-34 12z" fill="#74C365" fill-opacity=".85"/></svg>')


def pasang():
    """Panggil sekali di app.py setelah set_page_config. Berlaku juga untuk semua halaman lama."""
    st.markdown(_CSS.substitute(**C), unsafe_allow_html=True)
    pio.templates["skripsi"] = go.layout.Template(layout=dict(
        colorway=PALET, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, system-ui, sans-serif", color=C["teks2"], size=12),
        xaxis=dict(showgrid=False, linecolor=C["border"], zeroline=False, automargin=True),
        yaxis=dict(gridcolor=C["border"], zeroline=False, automargin=True), bargap=0.35,
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(size=11)),
        hoverlabel=dict(bgcolor=C["hover"], bordercolor=C["border"], font_color=C["teks"]),
        colorscale=dict(sequential=[[i / (len(SEQUENTIAL) - 1), c] for i, c in enumerate(SEQUENTIAL)], diverging=DIVERGING),
        margin=dict(l=48, r=24, t=60, b=56), title=dict(x=0.02, xanchor="left", font=dict(size=15, color=C["teks"]))))
    pio.templates.default = "skripsi"
    # Halaman lama memanggil st.plotly_chart(...) tanpa theme=None; paksa agar template di atas tidak ditimpa Streamlit.
    if not getattr(st.plotly_chart, "_skripsi", False):
        _asli = st.plotly_chart
        def _pc(fig, *a, **k):
            k.setdefault("theme", None)
            k.setdefault("config", {"displayModeBar": "hover", "displaylogo": False})
            return _asli(fig, *a, **k)
        _pc._skripsi = True
        st.plotly_chart = _pc


def tampil(fig, key=None):
    try:
        st.plotly_chart(fig, width="stretch", theme=None, key=key)
    except TypeError:  # Streamlit lama
        st.plotly_chart(fig, use_container_width=True, theme=None, key=key)


def garis_nol(fig, y=0, label="Baseline (REF)"):
    fig.add_hline(y=y, line_dash="dash", line_color=C["teks2"], annotation_text=label,
                  annotation_font_color=C["teks2"])
    return fig


def header(judul, deskripsi="", crumb=""):
    if crumb:
        st.markdown(f'<div class="crumb">{crumb}</div>', unsafe_allow_html=True)
    st.title(judul)
    if deskripsi:
        st.markdown(f'<div class="pdesc">{deskripsi}</div>', unsafe_allow_html=True)


def _kecil(v):
    return re.sub(r'(\s+dari\s+\S+(?:\s+tahun)?)', r'<span style="font-size:14px;color:#A5ABB5;font-weight:400">\1</span>', str(v), count=1)


def kpi(label, nilai, ket="", nada="biru", ikon_nama=None):
    ic = (ikon(ikon_nama, 15, C["teks2"]) + " ") if ikon_nama else ""
    st.markdown(f'<div class="kpi {nada}"><div class="kpi-l">{ic}{label}</div>'
                f'<div class="kpi-v">{_kecil(nilai)}</div><div class="kpi-s">{ket}</div></div>', unsafe_allow_html=True)


_INS = {"temuan": ("◆", "Temuan utama"), "tafsir": ("◇", "Interpretasi"),
        "batas": ("▲", "Keterbatasan data"), "metode": ("●", "Catatan metode")}


def insight(jenis, teks):
    ikon, judul = _INS[jenis]
    st.markdown(f'<div class="ins"><b>{ikon} {judul}</b><p>{teks}</p></div>', unsafe_allow_html=True)


def kartu(judul, teks, status="", ikon_nama=None):
    ic = (ikon(ikon_nama, 18) + " ") if ikon_nama else ""
    st.markdown(f'<div class="card"><h4>{ic}{judul}</h4><p>{teks}</p><div class="st">{status}</div></div>',
                unsafe_allow_html=True)


def hero(tag, judul, teks, cta_label="", cta_href="#"):
    cta = f'<a class="cta" href="{cta_href}">{cta_label}</a>' if cta_label else ""
    st.markdown(f'<div class="hero"><div><div class="tag">{tag}</div><h1>{judul}</h1><p>{teks}</p>{cta}</div>{_ART}</div>',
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
