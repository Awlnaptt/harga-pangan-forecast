"""Dashboard Streamlit: tren harga pangan + forecast Holt-Winters.

Data PIHPS bersifat bulanan -> musiman tahunan (seasonal_periods=12).
"""
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from statsmodels.tsa.holtwinters import ExponentialSmoothing

PROCESSED = Path(__file__).resolve().parent.parent / "data" / "processed"
MIN_HISTORY_PERIODS = 24

st.set_page_config(page_title="Prediksi Harga Pangan", layout="wide")
st.title("🌾 Prediksi Harga Pangan Indonesia (PIHPS)")


@st.cache_data
def load_data():
    path = PROCESSED / "panel_harga.csv"
    if not path.exists():
        return None
    return pd.read_csv(path, parse_dates=["tanggal"])


@st.cache_data
def load_evaluasi():
    path = PROCESSED / "evaluasi_forecast.csv"
    if not path.exists():
        return None
    return pd.read_csv(path)


def get_series(df: pd.DataFrame, komoditas: str, provinsi: str) -> pd.Series:
    # dropna: buang baris kosong di ujung awal/akhir data (PIHPS pakai "-"
    # untuk bulan yang belum tercatat) supaya tidak ikut dianggap histori.
    return (
        df[(df["komoditas"] == komoditas) & (df["provinsi"] == provinsi)]
        .set_index("tanggal")["harga"]
        .asfreq("MS")
        .interpolate()
        .dropna()
    )


df = load_data()
if df is None:
    st.error(
        "Panel data belum ada. Download CSV komoditas ke `data/raw/` (lihat "
        "README), lalu jalankan `python src/data_prep.py`."
    )
    st.stop()

tab_tren, tab_banding = st.tabs(["📈 Tren & Prediksi", "⚖️ Perbandingan Komoditas"])

with tab_tren:
    col1, col2, col3 = st.columns(3)
    with col1:
        komoditas = st.selectbox("Komoditas", sorted(df["komoditas"].unique()))
    with col2:
        provinsi_opsi = sorted(df.loc[df["komoditas"] == komoditas, "provinsi"].unique())
        provinsi = st.selectbox("Wilayah", provinsi_opsi)
    with col3:
        horizon = st.slider("Prediksi berapa bulan ke depan", 1, 12, 6)

    series = get_series(df, komoditas, provinsi)

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=series.index, y=series.values, name="Harga historis"))

    if len(series) >= MIN_HISTORY_PERIODS:
        model = ExponentialSmoothing(
            series, trend="add", seasonal="add", seasonal_periods=12
        ).fit()
        forecast = model.forecast(horizon)
        fig.add_trace(
            go.Scatter(
                x=forecast.index, y=forecast.values, name="Prediksi",
                line=dict(dash="dash"),
            )
        )
    else:
        st.warning(
            f"Histori hanya {len(series)} bulan — minimal {MIN_HISTORY_PERIODS} bulan "
            "supaya forecast musiman tahunan masuk akal. Grafik di bawah hanya histori."
        )

    fig.update_layout(
        title=f"{komoditas} — {provinsi}", xaxis_title="Bulan", yaxis_title="Harga (Rp)",
    )
    st.plotly_chart(fig, use_container_width=True)

    evaluasi = load_evaluasi()
    if evaluasi is not None:
        baris = evaluasi[
            (evaluasi["komoditas"] == komoditas) & (evaluasi["provinsi"] == provinsi)
        ]
        if not baris.empty:
            r = baris.iloc[0]
            c1, c2, c3 = st.columns(3)
            c1.metric("MAE baseline (naive)", f"Rp {r['naive_mae']:,.0f}")
            c2.metric("MAE Holt-Winters", f"Rp {r['holt_winters_mae']:,.0f}")
            c3.metric("MAPE Holt-Winters", f"{r['holt_winters_mape_pct']:.1f}%")

    st.caption(
        "Data bulanan dari PIHPS. Model Holt-Winters hanya memakai pola harga "
        "historis, tanpa variabel eksternal (cuaca, kebijakan, hari besar) — "
        "lihat README untuk batasannya."
    )

with tab_banding:
    st.subheader("Kenaikan harga & volatilitas per komoditas")

    rows = []
    for (kom, prov), _ in df.groupby(["komoditas", "provinsi"]):
        s = get_series(df, kom, prov)
        if len(s) < 2:
            continue
        pct_change = (s.iloc[-1] - s.iloc[0]) / s.iloc[0] * 100
        volatilitas = s.pct_change().std() * 100
        rows.append(
            {
                "komoditas": kom,
                "wilayah": prov,
                "harga_terakhir": s.iloc[-1],
                "perubahan_total_pct": pct_change,
                "volatilitas_bulanan_pct": volatilitas,
            }
        )
    ringkasan = pd.DataFrame(rows).sort_values("perubahan_total_pct", ascending=False)

    st.plotly_chart(
        px.bar(
            ringkasan, x="komoditas", y="perubahan_total_pct", color="wilayah",
            title="Perubahan harga sejak awal data (%)",
            labels={"perubahan_total_pct": "Perubahan (%)"},
        ),
        use_container_width=True,
    )
    st.plotly_chart(
        px.bar(
            ringkasan.sort_values("volatilitas_bulanan_pct", ascending=False),
            x="komoditas", y="volatilitas_bulanan_pct", color="wilayah",
            title="Volatilitas bulanan (std. perubahan %) — makin tinggi makin fluktuatif",
            labels={"volatilitas_bulanan_pct": "Volatilitas (%)"},
        ),
        use_container_width=True,
    )
    st.dataframe(ringkasan.reset_index(drop=True), use_container_width=True)

    evaluasi = load_evaluasi()
    if evaluasi is not None:
        st.subheader("Akurasi model per komoditas (Holt-Winters vs baseline)")
        st.dataframe(
            evaluasi.sort_values("holt_winters_mape_pct").reset_index(drop=True),
            use_container_width=True,
        )
    else:
        st.info("Jalankan `python src/forecast.py` dulu untuk mengisi tabel akurasi model.")
