import pandas as pd
d = "08_results/real_evaluation/"
a = pd.read_csv(d+"model_v2_nofilter/ringkasan_metrik_utama.csv")
b = pd.read_csv(d+"model_v2_filterfix/ringkasan_metrik_utama.csv")
k = ["Komoditas","Model","FiturSet"]
m = a.merge(b, on=k, suffixes=("_tanpa","_filter"))

for c in ["n_baris","Skill_vs_Nol","Skill_vs_REF","CI_REF_bawah","Tahun_menang_vs_REF"]:
    m["d_"+c] = m[c+"_filter"] - m[c+"_tanpa"]

# 1) Ringkasan per komoditas
print(m.groupby("Komoditas")[["d_n_baris","d_Skill_vs_REF","d_Skill_vs_Nol"]]
        .agg(lambda s: s.abs().max()).round(4))

# 2) Baris yang Ada_sinyal-nya berubah
flip = m[m.Ada_sinyal_tanpa != m.Ada_sinyal_filter]
print(flip[k+["Skill_vs_REF_tanpa","Skill_vs_REF_filter",
              "CI_REF_bawah_tanpa","CI_REF_bawah_filter",
              "Tahun_menang_vs_REF_tanpa","Tahun_menang_vs_REF_filter",
              "Ada_sinyal_tanpa","Ada_sinyal_filter"]].to_string())

# 3) Simpan tabel lengkap untuk lampiran
m.to_csv(d+"perbandingan_filter.csv", index=False)