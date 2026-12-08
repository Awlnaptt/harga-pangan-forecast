# Prediksi Harga Pangan Indonesia (PIHPS)

Proyek time series: menganalisis dan **memprediksi harga pangan strategis**
(beras, cabai, bawang, dll.) per provinsi, dari data resmi Bank Indonesia.

## Pertanyaan utama

Bagaimana pola musiman harga pangan strategis di Indonesia, dan seberapa
akurat harga 1–12 bulan ke depan bisa diprediksi dari data historis saja
(tanpa variabel eksternal seperti cuaca/kebijakan)?

## Data

Sumber: **PIHPS Nasional** (Pusat Informasi Harga Pangan Strategis, Bank
Indonesia) — https://www.bi.go.id/hargapangan

1. Buka https://www.bi.go.id/hargapangan/TabelHarga/PasarTradisionalDaerah
2. Pilih komoditas (misal "Beras Kualitas Medium I"), rentang tanggal
   (disarankan minimal 2 tahun agar pola musiman kelihatan), dan
   provinsi/kota yang diinginkan
3. Export/download sebagai Excel atau copy tabelnya, simpan sebagai
   `data/raw/<nama_komoditas>.csv` dengan kolom minimal: `tanggal`, `provinsi`,
   `harga`
4. Ulangi untuk beberapa komoditas berbeda (misal beras, cabai rawit, bawang
   merah) supaya ada perbandingan antar komoditas

> Situs PIHPS kadang perlu diakses manual (ada captcha/interaksi), jadi
> dataset tidak bisa diambil otomatis lewat skrip — download manual sekali,
> lalu seluruh analisis berikutnya otomatis dari skrip di sini.

## Struktur

```
harga-pangan-forecast/
├── data/raw/          # CSV per komoditas, download manual dari PIHPS
├── data/processed/    # panel_harga.csv hasil src/data_prep.py
├── src/
│   ├── data_prep.py       # gabungkan semua CSV komoditas jadi satu panel long-format
│   └── forecast.py        # baseline naive + Holt-Winters, evaluasi MAPE/MAE
├── dashboard/
│   └── app.py             # (lama) versi Streamlit — masih bisa dipakai untuk eksplorasi cepat
├── site/                  # situs statis (HTML/CSS/JS) — tampilan utama untuk portofolio
│   ├── index.html
│   ├── style.css
│   ├── app.js
│   └── data/              # series.json, ringkasan.json, evaluasi.json hasil src/export_json.py
└── requirements.txt
```

## Menjalankan

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

python src/data_prep.py
python src/forecast.py        # cetak metrik evaluasi ke terminal
python src/export_json.py     # precompute data+forecast jadi JSON untuk site/
```

Lalu buka situsnya (harus lewat server lokal, bukan double-click `index.html`,
karena browser memblokir `fetch()` ke file JSON dari `file://`):

```bash
cd site
python -m http.server
# buka http://localhost:8000
```

Situs ini murni HTML/CSS/JS statis — bisa langsung di-deploy ke GitHub Pages
(folder `site/` jadi root-nya) untuk dapat link publik, tanpa perlu Streamlit
Cloud. Versi Streamlit lama (`dashboard/app.py`) tetap ada kalau mau eksplorasi
interaktif cepat tanpa precompute.

## Apa yang TIDAK diklaim

- Model time series di sini (Holt-Winters) tidak memakai variabel eksternal
  (cuaca, kebijakan subsidi, hari besar) — hanya pola historis harga itu
  sendiri, jadi lonjakan mendadak akibat kejadian luar biasa tidak akan
  terprediksi.
- Akurasi forecast akan berbeda jauh antar komoditas (barang dengan harga
  stabil lebih mudah diprediksi daripada yang volatil seperti cabai).
- "Jawa Tengah" di dashboard adalah rata-rata dari 11 kab/kota yang dipilih
  saat export dari PIHPS (Banyumas, Boyolali, Cilacap, Surakarta, Tegal,
  Wonogiri, Kudus, Semarang, Sragen, Sukoharjo, Karanganyar, Klaten) — bukan
  rata-rata seluruh 35 kab/kota di provinsi ini.

## Status

🚧 Kerangka proyek dibuat. Langkah berikut: download beberapa CSV komoditas
dari PIHPS, jalankan `data_prep.py` dan `forecast.py`, lalu isi
`docs/temuan.md` dengan hasilnya.
