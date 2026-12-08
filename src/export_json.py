"""Precompute panel harga + forecast + ringkasan perbandingan jadi JSON statis
untuk situs web (site/). Dijalankan sekali setelah data_prep.py, sebelum buka
situsnya — supaya situsnya cukup HTML/CSS/JS biasa (tanpa server Python).
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing

from forecast import MIN_HISTORY_PERIODS, _series_for

PROCESSED = Path(__file__).resolve().parent.parent / "data" / "processed"
SITE_DATA = Path(__file__).resolve().parent.parent / "docs" / "data"
FORECAST_HORIZON = 12


def main() -> None:
    panel = pd.read_csv(PROCESSED / "panel_harga.csv", parse_dates=["tanggal"])
    evaluasi_path = PROCESSED / "evaluasi_forecast.csv"
    evaluasi = pd.read_csv(evaluasi_path) if evaluasi_path.exists() else pd.DataFrame()

    series_out, ringkasan = {}, []

    for (komoditas, provinsi), _ in panel.groupby(["komoditas", "provinsi"]):
        s = _series_for(panel, komoditas, provinsi)
        if len(s) < 2:
            continue
        key = f"{komoditas}||{provinsi}"

        forecast_dates, forecast_vals = [], []
        if len(s) >= MIN_HISTORY_PERIODS:
            model = ExponentialSmoothing(
                s, trend="add", seasonal="add", seasonal_periods=12
            ).fit()
            fc = model.forecast(FORECAST_HORIZON)
            forecast_dates = [d.strftime("%Y-%m-%d") for d in fc.index]
            forecast_vals = [round(v, 2) for v in fc.values]

        series_out[key] = {
            "komoditas": komoditas,
            "provinsi": provinsi,
            "dates": [d.strftime("%Y-%m-%d") for d in s.index],
            "harga": [round(v, 2) for v in s.values],
            "forecast_dates": forecast_dates,
            "forecast_harga": forecast_vals,
        }

        pct_change = (s.iloc[-1] - s.iloc[0]) / s.iloc[0] * 100
        volatilitas = s.pct_change().std() * 100
        ringkasan.append(
            {
                "komoditas": komoditas,
                "wilayah": provinsi,
                "harga_terakhir": round(s.iloc[-1], 2),
                "perubahan_total_pct": round(pct_change, 2),
                "volatilitas_bulanan_pct": round(volatilitas, 2) if not np.isnan(volatilitas) else None,
            }
        )

    SITE_DATA.mkdir(parents=True, exist_ok=True)
    (SITE_DATA / "series.json").write_text(json.dumps(series_out, ensure_ascii=False))
    (SITE_DATA / "ringkasan.json").write_text(json.dumps(ringkasan, ensure_ascii=False))
    (SITE_DATA / "evaluasi.json").write_text(
        evaluasi.to_json(orient="records") if not evaluasi.empty else "[]"
    )

    print(f"Disimpan ke {SITE_DATA}/ (series.json, ringkasan.json, evaluasi.json)")
    print("Jalankan 'python -m http.server' di folder site/ lalu buka http://localhost:8000")


if __name__ == "__main__":
    main()
