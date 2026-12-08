"""Baca file Excel PIHPS ("Tabel Harga Berdasarkan Daerah") dan gabungkan
jadi satu panel long-format.

Setiap file .xlsx di data/raw/ mewakili SATU wilayah/kota yang dipilih saat
export dari situs PIHPS. Format aslinya pivot: baris = komoditas, kolom =
tanggal. Nama wilayah diambil dari NAMA FILE — beri nama file sesuai kota,
mis. `data/raw/semarang.xlsx`.
"""
import re
from pathlib import Path

import pandas as pd

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"
PROCESSED = Path(__file__).resolve().parent.parent / "data" / "processed"
PROCESSED.mkdir(parents=True, exist_ok=True)


def _parse_date_header(col: str) -> pd.Timestamp | None:
    """'30/ 11/ 2026' -> Timestamp. None kalau bukan kolom tanggal."""
    cleaned = re.sub(r"\s+", "", str(col))
    try:
        return pd.to_datetime(cleaned, format="%d/%m/%Y")
    except ValueError:
        return None


def load_one(path: Path) -> pd.DataFrame:
    raw = pd.read_excel(path, header=0)
    raw.columns = [str(c) for c in raw.columns]

    date_cols = {c: d for c in raw.columns if (d := _parse_date_header(c)) is not None}
    if not date_cols:
        raise ValueError(f"{path.name}: tidak ada kolom tanggal yang dikenali.")

    komoditas_col = raw.columns[1]  # kolom ke-2 = nama komoditas
    long_df = raw.melt(
        id_vars=[komoditas_col], value_vars=list(date_cols), var_name="tanggal_raw",
        value_name="harga",
    )
    long_df["tanggal"] = long_df["tanggal_raw"].map(date_cols)
    long_df["harga"] = pd.to_numeric(
        long_df["harga"].astype(str).str.replace(r"[^\d.]", "", regex=True),
        errors="coerce",
    )
    long_df["komoditas"] = long_df[komoditas_col].astype(str).str.strip()
    long_df["provinsi"] = path.stem  # nama file = nama wilayah

    return long_df.dropna(subset=["tanggal", "harga"])[
        ["tanggal", "provinsi", "komoditas", "harga"]
    ]


def main() -> None:
    files = sorted(RAW.glob("*.xlsx")) + sorted(RAW.glob("*.csv"))
    if not files:
        raise FileNotFoundError(
            f"Tidak ada file .xlsx/.csv di {RAW}. Download dulu dari PIHPS (lihat README)."
        )

    panel = pd.concat([load_one(f) for f in files], ignore_index=True)
    panel = panel.sort_values(["komoditas", "provinsi", "tanggal"])

    out_path = PROCESSED / "panel_harga.csv"
    panel.to_csv(out_path, index=False)

    n_hari = (panel["tanggal"].max() - panel["tanggal"].min()).days + 1
    print(f"Komoditas     : {panel['komoditas'].nunique()}")
    print(f"Wilayah       : {panel['provinsi'].nunique()}")
    print(f"Rentang tanggal: {n_hari} hari ({panel['tanggal'].min().date()} - {panel['tanggal'].max().date()})")
    if n_hari < 90:
        print(
            "PERINGATAN: rentang tanggal < 90 hari — forecast.py akan skip "
            "semua seri karena histori terlalu pendek. Download ulang dengan "
            "rentang tanggal lebih panjang (disarankan 1-2 tahun)."
        )
    print(f"Disimpan ke   : {out_path}")


if __name__ == "__main__":
    main()
