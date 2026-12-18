"""NanoSize - Analisis Ukuran Partikel (tampilan Streamlit).

Jalankan dengan:  streamlit run app.py
"""
import io
from pathlib import Path

import pandas as pd
import streamlit as st

import fungsi as f

st.set_page_config(page_title="NanoSize", page_icon="🔬", layout="wide")

st.title("NanoSize")
st.caption("Analisis ukuran partikel untuk nanoteknologi pangan: "
           "rata-rata, SD, PDI, D10/D50/D90, dan histogram distribusi.")

# ---------------------------------------------------------------- Sidebar
with st.sidebar:
    st.header("Input data")
    sumber = st.radio("Sumber data",
                      ["Data contoh", "Upload file", "Tempel angka"])
    satuan = st.selectbox("Satuan data", list(f.FAKTOR_KE_NM.keys()))

    st.header("Pengaturan")
    batas_nm = st.number_input(
        "Batas skala nano (nm)", min_value=1.0, value=100.0, step=10.0,
        help="Default 100 nm. Untuk sistem penghantar pangan "
             "(mis. nanoemulsi) bisa dinaikkan ke 200-300 nm.")
    bins = st.slider("Jumlah bin histogram", 5, 50, 15)
    skala_log = st.checkbox("Sumbu X skala log",
                            help="Berguna untuk distribusi yang sangat lebar.")

# ---------------------------------------------------------------- Ambil data
nama_sampel = "Sampel"
data_mentah = []

if sumber == "Data contoh":
    path = Path(__file__).parent / "data_contoh.csv"
    df = pd.read_csv(path)
    kolom = st.selectbox("Pilih kolom sampel", df.columns)
    data_mentah = df[kolom].dropna().tolist()
    nama_sampel = kolom

elif sumber == "Upload file":
    berkas = st.file_uploader("Upload CSV atau Excel (.xlsx)",
                              type=["csv", "xlsx"])
    if berkas is None:
        st.info("Upload file berisi kolom ukuran partikel, "
                "atau pilih sumber data lain di sidebar.")
        st.stop()
    df = (pd.read_csv(berkas) if berkas.name.endswith(".csv")
          else pd.read_excel(berkas))
    kolom_num = df.select_dtypes("number").columns.tolist()
    if not kolom_num:
        st.error("Tidak ada kolom angka di file ini.")
        st.stop()
    kolom = st.selectbox("Pilih kolom ukuran partikel", kolom_num)
    data_mentah = df[kolom].dropna().tolist()
    nama_sampel = kolom

else:  # Tempel angka
    nama_sampel = st.text_input("Nama sampel", "Sampel 1")
    teks = st.text_area(
        "Tempel ukuran partikel (pisahkan dengan spasi, baris baru, atau "
        "titik koma; koma dianggap desimal)",
        height=150, placeholder="85,3  92,1  78,6  101,4 ...")
    if not teks.strip():
        st.info("Tempel angka dulu, atau pilih sumber data lain di sidebar.")
        st.stop()
    data_mentah, gagal = f.parse_teks(teks)
    if gagal:
        st.warning(f"Token ini diabaikan karena bukan angka: {', '.join(gagal)}")

# ---------------------------------------------------------------- Validasi
data_nm = [v * f.FAKTOR_KE_NM[satuan] for v in data_mentah]
ok, pesan = f.validasi_data(data_nm)
if not ok:
    st.error(pesan)
    st.stop()

# ---------------------------------------------------------------- Hitung
stat = f.hitung_statistik(data_nm, batas_nm)

# ---------------------------------------------------------------- Output
teks_kesimpulan, tingkat = f.buat_kesimpulan(nama_sampel, stat, batas_nm)
{"sukses": st.success, "peringatan": st.warning, "galat": st.error}[tingkat](
    teks_kesimpulan)

k1, k2, k3, k4 = st.columns(4)
k1.metric("Jumlah data (n)", stat["n"])
k2.metric("Rata-rata", f"{stat['rata2']:.1f} nm")
k3.metric("Standar deviasi", f"{stat['sd']:.1f} nm")
k4.metric("PDI", f"{stat['pdi']:.3f}")

k5, k6, k7, k8 = st.columns(4)
k5.metric("D10", f"{stat['d10']:.1f} nm")
k6.metric("D50 (median)", f"{stat['d50']:.1f} nm")
k7.metric("D90", f"{stat['d90']:.1f} nm")
k8.metric(f"% partikel < {batas_nm:g} nm", f"{stat['persen_nano']:.1f}%")

fig = f.buat_histogram(data_nm, bins, batas_nm, skala_log, nama_sampel)
st.pyplot(fig)

# Tabel ringkasan
tabel = pd.DataFrame({
    "Parameter": ["n", "Rata-rata (nm)", "SD (nm)", "PDI", "Median (nm)",
                  "D10 (nm)", "D50 (nm)", "D90 (nm)", "Span",
                  "Minimum (nm)", "Maksimum (nm)",
                  f"% < {batas_nm:g} nm", "Kategori skala nano",
                  "Kategori PDI"],
    "Nilai": [stat["n"], round(stat["rata2"], 2), round(stat["sd"], 2),
              round(stat["pdi"], 4), round(stat["median"], 2),
              round(stat["d10"], 2), round(stat["d50"], 2),
              round(stat["d90"], 2), round(stat["span"], 3),
              round(stat["min"], 2), round(stat["max"], 2),
              round(stat["persen_nano"], 1),
              f.klasifikasi_nano(stat["persen_nano"]),
              f.klasifikasi_pdi(stat["pdi"])],
})
tabel["Nilai"] = tabel["Nilai"].astype(str)
st.subheader("Ringkasan statistik")
st.dataframe(tabel, hide_index=True, width="stretch")

# Unduh hasil
st.subheader("Unduh hasil")
d1, d2 = st.columns(2)
d1.download_button("Unduh tabel (CSV)",
                   tabel.to_csv(index=False).encode("utf-8"),
                   file_name=f"nanosize_{nama_sampel}.csv", mime="text/csv")
buf = io.BytesIO()
fig.savefig(buf, format="png", dpi=200)
d2.download_button("Unduh histogram (PNG)", buf.getvalue(),
                   file_name=f"histogram_{nama_sampel}.png", mime="image/png")
