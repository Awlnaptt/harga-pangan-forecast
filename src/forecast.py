"""Forecast harga pangan: baseline naive vs Holt-Winters (exponential smoothing).

Data PIHPS yang diekspor bersifat BULANAN (1 titik per bulan), jadi
musimannya tahunan (seasonal_periods=12), bukan mingguan.

Evaluasi: MAE dan MAPE pada 6 bulan terakhir sebagai holdout, per
kombinasi komoditas x wilayah yang punya histori cukup (>=24 bulan).
"""
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing

PROCESSED = Path(__file__).resolve().parent.parent / "data" / "processed"
HOLDOUT_PERIODS = 6
MIN_HISTORY_PERIODS = 24


def _series_for(df: pd.DataFrame, komoditas: str, provinsi: str) -> pd.Series:
    sub = df[(df["komoditas"] == komoditas) & (df["provinsi"] == provinsi)]
    # dropna: buang baris kosong di ujung awal/akhir data (PIHPS pakai "-"
    # untuk bulan yang belum tercatat) supaya tidak ikut dianggap histori.
    s = sub.set_index("tanggal")["harga"].asfreq("MS").interpolate().dropna()
    return s


def evaluate_one(series: pd.Series) -> dict | None:
    if len(series) < MIN_HISTORY_PERIODS:
        return None

    train, test = series.iloc[: -HOLDOUT_PERIODS], series.iloc[-HOLDOUT_PERIODS:]

    naive_pred = np.full(len(test), train.iloc[-1])
    naive_mae = np.mean(np.abs(test.values - naive_pred))

    model = ExponentialSmoothing(
        train, trend="add", seasonal="add", seasonal_periods=12
    ).fit()
    hw_pred = model.forecast(len(test))
    hw_mae = np.mean(np.abs(test.values - hw_pred.values))
    hw_mape = np.mean(np.abs((test.values - hw_pred.values) / test.values)) * 100

    return {
        "naive_mae": naive_mae,
        "holt_winters_mae": hw_mae,
        "holt_winters_mape_pct": hw_mape,
        "n_bulan": len(series),
    }


def main() -> None:
    panel = pd.read_csv(PROCESSED / "panel_harga.csv", parse_dates=["tanggal"])
    results = []

    for (komoditas, provinsi), _ in panel.groupby(["komoditas", "provinsi"]):
        series = _series_for(panel, komoditas, provinsi)
        metrics = evaluate_one(series)
        if metrics:
            results.append({"komoditas": komoditas, "provinsi": provinsi, **metrics})

    if not results:
        print(
            f"Tidak ada kombinasi komoditas x wilayah dengan histori "
            f">= {MIN_HISTORY_PERIODS} bulan. Tambah rentang tanggal saat download data."
        )
        return

    out = pd.DataFrame(results).sort_values("holt_winters_mape_pct")
    out_path = PROCESSED / "evaluasi_forecast.csv"
    out.to_csv(out_path, index=False)
    print(out.to_string(index=False))
    print(f"\nDisimpan ke: {out_path}")


if __name__ == "__main__":
    main()
