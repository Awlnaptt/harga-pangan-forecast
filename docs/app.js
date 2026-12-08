// Ambil JSON yang sudah di-precompute oleh src/export_json.py — tidak ada
// perhitungan statsmodels di browser, murni render.
const PLOT_LAYOUT = {
  paper_bgcolor: "#161c24",
  plot_bgcolor: "#161c24",
  font: { color: "#e7ecf2" },
  margin: { t: 40, r: 20, l: 50, b: 40 },
  legend: { orientation: "h", y: -0.2 },
};

async function loadJSON(path) {
  const res = await fetch(path);
  if (!res.ok) throw new Error(`Gagal memuat ${path}`);
  return res.json();
}

function fmtRp(n) {
  return "Rp " + Math.round(n).toLocaleString("id-ID");
}

(async function init() {
  let series, ringkasan, evaluasi;
  try {
    [series, ringkasan, evaluasi] = await Promise.all([
      loadJSON("data/series.json"),
      loadJSON("data/ringkasan.json"),
      loadJSON("data/evaluasi.json"),
    ]);
  } catch (e) {
    document.querySelector("main").innerHTML =
      `<p style="color:#f2b84b">Data belum ada. Jalankan <code>python src/export_json.py</code> ` +
      `lalu buka halaman ini lewat <code>python -m http.server</code> (bukan langsung double-click file).</p>`;
    return;
  }
  document.getElementById("loadingMsg")?.remove();

  const komoditasList = [...new Set(Object.values(series).map((s) => s.komoditas))].sort();
  const selKomoditas = document.getElementById("selKomoditas");
  const selWilayah = document.getElementById("selWilayah");
  const horizonInput = document.getElementById("horizon");
  const horizonVal = document.getElementById("horizonVal");

  komoditasList.forEach((k) => selKomoditas.add(new Option(k, k)));

  function wilayahFor(komoditas) {
    return [...new Set(
      Object.values(series).filter((s) => s.komoditas === komoditas).map((s) => s.provinsi)
    )].sort();
  }

  function refreshWilayahOptions() {
    selWilayah.innerHTML = "";
    wilayahFor(selKomoditas.value).forEach((w) => selWilayah.add(new Option(w, w)));
  }

  function renderTren() {
    const key = `${selKomoditas.value}||${selWilayah.value}`;
    const s = series[key];
    if (!s) return;
    const horizon = Number(horizonInput.value);
    horizonVal.textContent = horizon;

    const traces = [
      { x: s.dates, y: s.harga, name: "Harga historis", mode: "lines", line: { color: "#4fd1a5" } },
    ];
    if (s.forecast_dates.length) {
      traces.push({
        x: s.forecast_dates.slice(0, horizon),
        y: s.forecast_harga.slice(0, horizon),
        name: "Prediksi",
        mode: "lines",
        line: { color: "#f2b84b", dash: "dash" },
      });
    }
    Plotly.newPlot("chartTren", traces, {
      ...PLOT_LAYOUT,
      title: `${selKomoditas.value} — ${selWilayah.value}`,
      xaxis: { title: "Bulan" },
      yaxis: { title: "Harga (Rp)" },
    }, { responsive: true, displayModeBar: false });

    const metrikEl = document.getElementById("metrikEvaluasi");
    const baris = evaluasi.find(
      (r) => r.komoditas === selKomoditas.value && r.provinsi === selWilayah.value
    );
    metrikEl.innerHTML = baris
      ? `
        <div class="metric-card"><div class="label">MAE baseline (naive)</div><div class="value">${fmtRp(baris.naive_mae)}</div></div>
        <div class="metric-card"><div class="label">MAE Holt-Winters</div><div class="value">${fmtRp(baris.holt_winters_mae)}</div></div>
        <div class="metric-card"><div class="label">MAPE Holt-Winters</div><div class="value">${baris.holt_winters_mape_pct.toFixed(1)}%</div></div>
      `
      : "";
  }

  selKomoditas.addEventListener("change", () => { refreshWilayahOptions(); renderTren(); });
  selWilayah.addEventListener("change", renderTren);
  horizonInput.addEventListener("input", renderTren);

  refreshWilayahOptions();
  renderTren();

  // --- Tab perbandingan ---
  const urutPerubahan = [...ringkasan].sort((a, b) => b.perubahan_total_pct - a.perubahan_total_pct);
  Plotly.newPlot(
    "chartPerubahan",
    [{
      x: urutPerubahan.map((r) => `${r.komoditas} (${r.wilayah})`),
      y: urutPerubahan.map((r) => r.perubahan_total_pct),
      type: "bar",
      marker: { color: "#4fd1a5" },
    }],
    { ...PLOT_LAYOUT, title: "Perubahan harga sejak awal data (%)", yaxis: { title: "Perubahan (%)" } },
    { responsive: true, displayModeBar: false }
  );

  const urutVol = [...ringkasan]
    .filter((r) => r.volatilitas_bulanan_pct !== null)
    .sort((a, b) => b.volatilitas_bulanan_pct - a.volatilitas_bulanan_pct);
  Plotly.newPlot(
    "chartVolatilitas",
    [{
      x: urutVol.map((r) => `${r.komoditas} (${r.wilayah})`),
      y: urutVol.map((r) => r.volatilitas_bulanan_pct),
      type: "bar",
      marker: { color: "#f2b84b" },
    }],
    { ...PLOT_LAYOUT, title: "Volatilitas bulanan (%) — makin tinggi makin fluktuatif", yaxis: { title: "Volatilitas (%)" } },
    { responsive: true, displayModeBar: false }
  );

  document.getElementById("tabelRingkasan").innerHTML = tableHTML(
    ["komoditas", "wilayah", "harga_terakhir", "perubahan_total_pct", "volatilitas_bulanan_pct"],
    urutPerubahan
  );
  document.getElementById("tabelEvaluasi").innerHTML = tableHTML(
    ["komoditas", "provinsi", "naive_mae", "holt_winters_mae", "holt_winters_mape_pct", "n_bulan"],
    [...evaluasi].sort((a, b) => a.holt_winters_mape_pct - b.holt_winters_mape_pct)
  );
})();

function tableHTML(cols, rows) {
  const head = cols.map((c) => `<th>${c}</th>`).join("");
  const body = rows
    .map((r) => `<tr>${cols.map((c) => `<td>${r[c] ?? ""}</td>`).join("")}</tr>`)
    .join("");
  return `<table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>`;
}

// --- Polish: fade-in panel saat discroll ke posisinya ---
document.querySelectorAll(".panel").forEach((el) => {
  const io = new IntersectionObserver(([entry]) => {
    if (entry.isIntersecting) { el.classList.add("in-view"); io.disconnect(); }
  }, { threshold: 0.1 });
  io.observe(el);
});
