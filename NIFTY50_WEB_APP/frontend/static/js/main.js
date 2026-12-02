(() => {
  const page = document.body.dataset.page || "/";
  const $ = (selector) => document.querySelector(selector);
  const $$ = (selector) => Array.from(document.querySelectorAll(selector));
  const root = document.documentElement;
  const money = (value) => value == null || !Number.isFinite(Number(value)) ? "—" : Number(value).toLocaleString("en-IN", {maximumFractionDigits: 2});
  const pct = (value, digits = 2) => value == null || !Number.isFinite(Number(value)) ? "—" : `${Number(value).toFixed(digits)}%`;
  let charts = {};
  let priceHistory = null;
  let allMarketRows = [];
  let visibleRows = [];
  let currentPage = 1;
  const pageSize = 12;

  function toast(message, error = false) {
    const node = $("#toastMessage");
    if (!node) return;
    node.textContent = message;
    node.className = `toast-message show${error ? " error" : ""}`;
    window.clearTimeout(toast.timer);
    toast.timer = window.setTimeout(() => node.classList.remove("show"), 4200);
  }

  async function api(url, options) {
    const response = await fetch(url, options);
    const contentType = response.headers.get("content-type") || "";
    const body = contentType.includes("application/json") ? await response.json() : null;
    if (!response.ok) throw new Error(body && body.error ? body.error : `Request failed (${response.status}).`);
    return body;
  }

  function queryRange() {
    const start = $("#startDate")?.value;
    const end = $("#endDate")?.value;
    const params = new URLSearchParams();
    if (start) params.set("start", start);
    if (end) params.set("end", end);
    return params.toString() ? `?${params}` : "";
  }

  function setText(selector, value) {
    const node = $(selector);
    if (node) node.textContent = value == null ? "—" : value;
  }

  function chartDefaults() {
    return {
      responsive: true, maintainAspectRatio: false, animation: {duration: 350},
      interaction: {mode: "index", intersect: false},
      plugins: {
        legend: {display: true, labels: {color: getComputedStyle(root).getPropertyValue("--muted").trim(), boxWidth: 9, usePointStyle: true, pointStyle: "line", font: {size: 10}}},
        tooltip: {backgroundColor: getComputedStyle(root).getPropertyValue("--surface-3").trim(), titleColor: getComputedStyle(root).getPropertyValue("--text").trim(), bodyColor: getComputedStyle(root).getPropertyValue("--muted").trim(), borderColor: getComputedStyle(root).getPropertyValue("--border").trim(), borderWidth: 1, padding: 10}
      },
      scales: {
        x: {grid: {display: false}, ticks: {color: getComputedStyle(root).getPropertyValue("--faint").trim(), maxTicksLimit: 8, maxRotation: 0, font: {size: 9}}, border: {display: false}},
        y: {grid: {color: getComputedStyle(root).getPropertyValue("--border").trim(), drawTicks: false}, ticks: {color: getComputedStyle(root).getPropertyValue("--faint").trim(), font: {size: 9}, padding: 8}, border: {display: false}}
      }
    };
  }

  function drawChart(id, config) {
    const canvas = document.getElementById(id);
    if (!canvas || !window.Chart) return;
    if (charts[id]) charts[id].destroy();
    const defaults = chartDefaults();
    charts[id] = new Chart(canvas, {...config, options: {...defaults, ...config.options, plugins: {...defaults.plugins, ...config.options?.plugins}, scales: {...defaults.scales, ...config.options?.scales}}});
  }

  function lineDataset(label, values, color, fill = false) {
    return {label, data: values, borderColor: color, backgroundColor: fill ? `${color}20` : color, borderWidth: 2, pointRadius: 0, pointHoverRadius: 3, tension: .22, fill};
  }

  function closeChart(data, id = "priceChart", range = 0, moving = false) {
    let indexes = data.dates.map((_, i) => i);
    if (range > 0) indexes = indexes.slice(-range);
    const labels = indexes.map(i => data.dates[i]);
    const datasets = [lineDataset("NIFTY 50", indexes.map(i => data.close[i]), "#56c5a5", true)];
    if (moving) {
      datasets[0].label = "Close";
      datasets.push(lineDataset("20-session SMA", indexes.map(i => data.sma20[i]), "#72a7ff"));
      datasets.push(lineDataset("50-session SMA", indexes.map(i => data.sma50[i]), "#ffbf69"));
      datasets.push(lineDataset("200-session SMA", indexes.map(i => data.sma200[i]), "#c39bff"));
    }
    drawChart(id, {type: "line", data: {labels, datasets}, options: {plugins: {legend: {display: moving}}, scales: {y: {ticks: {callback: value => Number(value).toLocaleString("en-IN")}}}}});
    const period = $("#chartPeriod");
    if (period && labels.length) period.textContent = `${labels[0]} — ${labels[labels.length - 1]}`;
  }

  async function loadOverview() {
    try {
      const [overview, volatility, returns] = await Promise.all([
        api(`/api/overview${queryRange()}`), api(`/api/volatility${queryRange()}`), api(`/api/returns${queryRange()}`)
      ]);
      setText("#indexValue", money(overview.latest.close));
      const change = $("#indexChange");
      if (change) {
        change.textContent = `${overview.change >= 0 ? "+" : ""}${money(overview.change)} (${overview.change_percent >= 0 ? "+" : ""}${Number(overview.change_percent).toFixed(2)}%)`;
        change.classList.toggle("positive", overview.change >= 0);
        change.classList.toggle("negative", overview.change < 0);
      }
      setText("#indexDate", overview.date);
      setText("#previousClose", money(overview.previous_close));
      setText("#dayHigh", money(overview.day_high));
      setText("#dayLow", money(overview.day_low));
      setText("#overviewVolatility", pct(volatility.summary.annualized_volatility));
      setText("#updatedAt", overview.updated_at ? `Fetched ${new Date(overview.updated_at).toLocaleString()}` : "Updated —");
      setText("#topStatus", overview.source || "Latest available");
      setText("#dataSource", (overview.source || "Historical").split("·")[0].trim());
      setText("#totalReturn", pct(returns.summary.total_return));
      setText("#positiveDays", returns.summary.positive_days.toLocaleString());
      setText("#negativeDays", returns.summary.negative_days.toLocaleString());
      if (window.Chart && overview.history.length) {
        const history = overview.history;
        priceHistory = {dates: history.map(row => row.date), close: history.map(row => row.close)};
        closeChart(priceHistory, "priceChart", selectedDays(), false);
      }
    } catch (error) { toast(error.message, true); setText("#indexChange", "Market data unavailable"); }
  }

  function selectedDays() {
    const selected = $("[data-chart-range] .selected");
    return selected ? Number(selected.dataset.days) : 365;
  }

  function renderMarketTable() {
    const body = $("#marketTableBody");
    if (!body) return;
    const search = ($("#tableSearch")?.value || "").trim().toLowerCase();
    visibleRows = allMarketRows.filter(row => !search || Object.values(row).some(value => String(value ?? "").toLowerCase().includes(search)));
    const totalPages = Math.max(1, Math.ceil(visibleRows.length / pageSize));
    currentPage = Math.min(Math.max(1, currentPage), totalPages);
    const start = (currentPage - 1) * pageSize;
    const rows = visibleRows.slice(start, start + pageSize);
    body.innerHTML = rows.length ? rows.map(row => `<tr><td>${escapeHtml(row.date)}</td><td>${money(row.open)}</td><td>${money(row.high)}</td><td>${money(row.low)}</td><td>${money(row.close)}</td><td>${money(row.volume)}</td></tr>`).join("") : '<tr><td colspan="6" class="empty-cell">No rows match these filters.</td></tr>';
    setText("#tableCount", `${visibleRows.length.toLocaleString()} trading sessions`);
    setText("#pageInfo", visibleRows.length ? `Showing ${start + 1}–${Math.min(start + pageSize, visibleRows.length)} of ${visibleRows.length}` : "No results");
    $("#prevPage")?.toggleAttribute("disabled", currentPage <= 1);
    $("#nextPage")?.toggleAttribute("disabled", currentPage >= totalPages);
  }

  function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, char => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[char]));
  }

  async function loadMarket() {
    try {
      const result = await api(`/api/market${queryRange()}`);
      allMarketRows = result.data.reverse();
      currentPage = 1;
      renderMarketTable();
    } catch (error) { setText("#tableCount", error.message); toast(error.message, true); }
  }

  function renderSummaryTable(selector, summary) {
    const node = $(selector);
    if (!node) return;
    const names = [["Mean", "mean"], ["Median", "median"], ["Standard deviation", "std"], ["Variance", "variance"], ["Minimum", "min"], ["Maximum", "max"], ["Skewness", "skewness"], ["Kurtosis", "kurtosis"]];
    node.innerHTML = names.map(([label, key]) => `<tr><td>${label}</td><td>${summary[key] == null ? "—" : Number(summary[key]).toLocaleString("en-IN", {maximumFractionDigits: 4})}</td></tr>`).join("");
  }

  function drawHistogram(values, id) {
    const finite = values.filter(Number.isFinite);
    if (!finite.length) return;
    const min = Math.min(...finite), max = Math.max(...finite);
    const binCount = Math.min(24, Math.max(8, Math.ceil(Math.sqrt(finite.length))));
    const width = (max - min || 1) / binCount;
    const bins = Array.from({length: binCount}, () => 0);
    finite.forEach(value => bins[Math.min(binCount - 1, Math.floor((value - min) / width))]++);
    const labels = bins.map((_, index) => `${(min + index * width).toFixed(1)}%`);
    drawChart(id, {type: "bar", data: {labels, datasets: [{label: "Trading days", data: bins, backgroundColor: "#56c5a580", borderColor: "#56c5a5", borderWidth: 1, borderRadius: 3}]}, options: {plugins: {legend: {display: false}}, scales: {x: {ticks: {maxTicksLimit: 8}}, y: {beginAtZero: true}}}});
  }

  async function loadReturns() {
    try {
      const [result, chartsData] = await Promise.all([api(`/api/returns${queryRange()}`), api(`/api/charts${queryRange()}`)]);
      setText("#totalReturn", pct(result.summary.total_return));
      setText("#avgDaily", pct(result.summary.average_daily, 3));
      setText("#avgWeekly", pct(result.summary.average_weekly, 3));
      setText("#avgMonthly", pct(result.summary.average_monthly, 3));
      setText("#avgAnnual", pct(result.summary.average_annual, 3));
      setText("#positiveDays", result.summary.positive_days.toLocaleString());
      setText("#negativeDays", result.summary.negative_days.toLocaleString());
      setText("#bestWorst", `${pct(result.summary.best_day)} / ${pct(result.summary.worst_day)}`);
      drawChart("dailyReturnsChart", {type: "line", data: {labels: result.daily.map(v => v.date), datasets: [lineDataset("Daily return", result.daily.map(v => v.return), "#72a7ff")]}, options: {plugins: {legend: {display: false}}, scales: {y: {ticks: {callback: v => `${v}%`}}}}});
      const cumulative = result.cumulative;
      drawChart("cumulativeChart", {type: "line", data: {labels: cumulative.map(v => v.date), datasets: [lineDataset("Cumulative return", cumulative.map(v => v.return), "#56c5a5", true)]}, options: {scales: {y: {ticks: {callback: v => `${v}%`}}}}});
      const weekly = result.weekly;
      drawBars("weeklyChart", weekly.map(v => v.date), weekly.map(v => v.return), "Weekly return");
      const monthly = chartsData.monthly_returns;
      drawBars("monthlyChart", monthly.labels, monthly.values, "Monthly return");
      const annual = chartsData.annual_returns;
      drawBars("annualChart", annual.labels, annual.values, "Annual return");
    } catch (error) { toast(error.message, true); }
  }

  function drawBars(id, labels, values, label) {
    if (!labels?.length) return;
    drawChart(id, {type: "bar", data: {labels, datasets: [{label, data: values, backgroundColor: values.map(v => v >= 0 ? "#56c5a580" : "#ff777e80"), borderColor: values.map(v => v >= 0 ? "#56c5a5" : "#ff777e"), borderWidth: 1, borderRadius: 3}]}, options: {plugins: {legend: {display: false}}, scales: {y: {ticks: {callback: v => `${v}%`}}}}});
  }

  async function loadVolatility() {
    try {
      const result = await api(`/api/volatility${queryRange()}`);
      setText("#dailyVol", pct(result.summary.daily_volatility, 3));
      setText("#annualVol", pct(result.summary.annualized_volatility));
      setText("#rolling20", pct(result.summary.rolling_20_current));
      setText("#riskLevel", result.summary.risk_level);
      setText("#highVolPeriod", result.summary.high_period ? `${pct(result.summary.high_period.value)} · ${result.summary.high_period.date}` : "Not enough data");
      setText("#lowVolPeriod", result.summary.low_period ? `${pct(result.summary.low_period.value)} · ${result.summary.low_period.date}` : "Not enough data");
      setText("#volInterpretation", result.summary.interpretation);
      drawChart("volatilityChart", {type: "line", data: {labels: result.rolling_20.map(v => v.date), datasets: [lineDataset("20-session", result.rolling_20.map(v => v.value), "#56c5a5"), lineDataset("50-session", result.rolling_50.map(v => v.value), "#72a7ff")]}, options: {scales: {y: {ticks: {callback: v => `${v}%`}}}}});
    } catch (error) { toast(error.message, true); }
  }

  function renderHeatmap(correlation) {
    const host = $("#correlationHeatmap");
    if (!host) return;
    if (!correlation.labels.length) { host.textContent = "No correlation data available."; return; }
    let html = '<table class="heatmap"><thead><tr><th></th>' + correlation.labels.map(label => `<th>${escapeHtml(label)}</th>`).join("") + "</tr></thead><tbody>";
    correlation.labels.forEach((label, row) => {
      html += `<tr><th>${escapeHtml(label)}</th>`;
      correlation.values[row].forEach(value => {
        const intensity = Math.round(Math.abs(value || 0) * 55);
        const color = (value || 0) >= 0 ? `rgba(86,197,165,${intensity / 100})` : `rgba(255,119,126,${intensity / 100})`;
        html += `<td style="background:${color}" title="${label} correlation ${Number(value).toFixed(2)}">${Number(value).toFixed(2)}</td>`;
      });
      html += "</tr>";
    });
    host.innerHTML = html + "</tbody></table>";
  }

  async function loadEDA() {
    try {
      const [data, stats] = await Promise.all([api(`/api/charts${queryRange()}`), api(`/api/statistics${queryRange()}`)]);
      closeChart(data, "movingAverageChart", 0, true);
      drawBars("monthlyChart", data.monthly_performance.labels, data.monthly_performance.values, "Monthly return");
      drawHistogram(data.return_distribution, "histogramChart");
      renderHeatmap(data.correlation);
      renderBoxPlot(stats.return_boxplot);
      const summary = stats.daily_returns;
      const target = $("#edaSummary");
      if (target) target.innerHTML = [["Average daily return", summary.mean, "%"], ["Median daily return", summary.median, "%"], ["Standard deviation", summary.std, "%"], ["Skewness", summary.skewness, ""], ["Kurtosis", summary.kurtosis, ""]].map(([label, value, unit]) => `<div><span>${label}</span><strong>${value == null ? "—" : `${Number(value).toFixed(3)}${unit}`}</strong></div>`).join("");
    } catch (error) { toast(error.message, true); }
  }

  function renderBoxPlot(values) {
    const host = $("#returnsBoxPlot");
    if (!host) return;
    if (!values) { host.textContent = "Not enough data to calculate a box plot."; return; }
    const min = values.min, max = values.max;
    const span = max - min || 1;
    const x = value => 12 + ((value - min) / span) * 376;
    const labels = [["Minimum", min], ["Q1", values.q1], ["Median", values.median], ["Q3", values.q3], ["Maximum", max]];
    host.innerHTML = `<svg viewBox="0 0 400 72" role="img" aria-label="Daily returns box plot" preserveAspectRatio="none"><title>Daily returns: min ${min.toFixed(2)}%, first quartile ${values.q1.toFixed(2)}%, median ${values.median.toFixed(2)}%, third quartile ${values.q3.toFixed(2)}%, max ${max.toFixed(2)}%</title><line x1="${x(min)}" y1="36" x2="${x(max)}" y2="36" stroke="var(--muted)" stroke-width="2"/><line x1="${x(min)}" y1="25" x2="${x(min)}" y2="47" stroke="var(--muted)" stroke-width="2"/><line x1="${x(max)}" y1="25" x2="${x(max)}" y2="47" stroke="var(--muted)" stroke-width="2"/><rect x="${x(values.q1)}" y="20" width="${Math.max(1, x(values.q3) - x(values.q1))}" height="32" rx="3" fill="var(--accent-soft)" stroke="var(--accent)" stroke-width="2"/><line x1="${x(values.median)}" y1="20" x2="${x(values.median)}" y2="52" stroke="var(--accent)" stroke-width="3"/></svg><div class="boxplot-labels">${labels.map(([label, value]) => `<span><small>${label}</small><strong>${Number(value).toFixed(2)}%</strong></span>`).join("")}</div>`;
  }

  async function loadStatistics() {
    try {
      const data = await api(`/api/statistics${queryRange()}`);
      renderSummaryTable("#priceStats", data.price);
      renderSummaryTable("#returnStats", data.daily_returns);
      drawHistogram(data.return_series.map(v => v.value), "histogramChart");
    } catch (error) { toast(error.message, true); }
  }

  function initTheme() {
    const saved = localStorage.getItem("nifty-theme");
    if (saved) root.dataset.theme = saved;
    $("#themeToggle")?.addEventListener("click", () => {
      root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
      localStorage.setItem("nifty-theme", root.dataset.theme);
      Object.values(charts).forEach(chart => chart.destroy());
      charts = {};
      loadPageData();
    });
  }

  function loadPageData() {
    if (page === "/") loadOverview();
    if (page === "/market-data") loadMarket();
    if (page === "/returns") loadReturns();
    if (page === "/volatility") loadVolatility();
    if (page === "/eda") loadEDA();
    if (page === "/statistics") loadStatistics();
  }

  function initEvents() {
    $("#refreshButton")?.addEventListener("click", async event => {
      const button = event.currentTarget;
      button.disabled = true;
      try { await api("/api/refresh", {method: "POST"}); toast("Market data refreshed."); loadPageData(); }
      catch (error) { toast(error.message, true); }
      finally { button.disabled = false; }
    });
    $("#csvUpload")?.addEventListener("change", async event => {
      const file = event.target.files[0];
      if (!file) return;
      const form = new FormData(); form.append("file", file);
      try { const result = await api("/api/upload", {method: "POST", body: form}); toast(result.message); loadPageData(); }
      catch (error) { toast(error.message, true); }
      event.target.value = "";
    });
    $("#downloadCsv")?.addEventListener("click", event => {
      event.preventDefault();
      window.location.href = `/api/export.csv${queryRange()}`;
    });
    $$(".report-download").forEach(link => link.addEventListener("click", event => {
      event.preventDefault();
      window.location.href = `/api/report.pdf${queryRange()}`;
    }));
    $("#menuToggle")?.addEventListener("click", () => { $("#sidebar")?.classList.add("open"); $("#sidebarScrim")?.classList.add("show"); });
    $("#sidebarScrim")?.addEventListener("click", () => { $("#sidebar")?.classList.remove("open"); $("#sidebarScrim")?.classList.remove("show"); });
    $(".notice-dismiss")?.addEventListener("click", event => event.currentTarget.closest(".notice-strip").remove());
    $("#tableSearch")?.addEventListener("input", () => { currentPage = 1; renderMarketTable(); });
    $("#prevPage")?.addEventListener("click", () => { currentPage--; renderMarketTable(); });
    $("#nextPage")?.addEventListener("click", () => { currentPage++; renderMarketTable(); });
    $("#applyFilters")?.addEventListener("click", () => loadPageData());
    $("#clearFilters")?.addEventListener("click", () => { if ($("#startDate")) $("#startDate").value = ""; if ($("#endDate")) $("#endDate").value = ""; if ($("#tableSearch")) $("#tableSearch").value = ""; loadPageData(); });
    $$("[data-chart-range] button").forEach(button => button.addEventListener("click", () => {
      $$("[data-chart-range] button").forEach(item => item.classList.remove("selected"));
      button.classList.add("selected");
      const canvas = $("#priceChart");
      if (canvas && priceHistory) closeChart(priceHistory, "priceChart", Number(button.dataset.days));
    }));
    const members = $$(".team-grid input");
    members.forEach((input, index) => {
      const key = `nifty-team-${index}`;
      const saved = localStorage.getItem(key);
      if (saved) input.value = saved;
      input.addEventListener("input", () => localStorage.setItem(key, input.value));
    });
  }

  initTheme();
  initEvents();
  loadPageData();
})();
