// Same-origin routes; Nginx proxies /api/ to the local Flask service.
const API_ROOT = "/api/traffic";
const SUMMARY_ENDPOINT = `${API_ROOT}/summary`;
const TRAFFIC_ENDPOINT = `${API_ROOT}?limit=15`;
const HISTORY_ENDPOINT = `${API_ROOT}?limit=360`;
const ALERT_HISTORY_ENDPOINT = `${API_ROOT}/alert-history?limit=5`;
const PEAK_HOURS_ENDPOINT = `${API_ROOT}/peak-hours`;
const REPLAY_ENDPOINT = API_ROOT;
const REFRESH_INTERVAL_MS = 5_000;
const REPLAY_INTERVAL_MS = 1_000;
const ALERT_THRESHOLD = 80;
const STALE_READING_MS = 15_000;
const HISTORY_WINDOW_MS = 5 * 60 * 1_000;
const MAX_CONFIRMED_ALERT_GAP_MS = 15_000;
const CHART_COLORS = Object.freeze({
  mint: "#65E1BD",
  gold: "#EAB85C",
  grid: "#304451",
  primary: "#F2F6F5",
  secondary: "#B5C6CA",
});

const vehicleCountElement = document.getElementById("vehicle-count");
const activeRoadsCountElement = document.getElementById("active-roads-count");
const averageCongestionElement = document.getElementById("average-congestion");
const activeAlertsCountElement = document.getElementById("active-alerts-count");
const lastReadingTimeElement = document.getElementById("last-reading-time");
const connectionStatusElement = document.getElementById("connection-status");
const liveIndicatorElement = document.getElementById("live-indicator");
const liveStatusElement = document.getElementById("live-status");
const replayButtonElement = document.getElementById("replay-button");
const pauseReplayButtonElement = document.getElementById("pause-replay-button");
const backToLiveButtonElement = document.getElementById("back-to-live-button");
const allRoadsButtonElement = document.getElementById("all-roads-button");
const roadsTableBodyElement = document.getElementById("roads-table-body");
const alertsListElement = document.getElementById("alerts-list");
const alertBannerElement = document.getElementById("alert-banner");
const alertIconElement = document.getElementById("alert-icon");
const alertHistoryButtonElement = document.getElementById("alert-history-button");
const alertHistoryPanelElement = document.getElementById("alert-history-panel");
const alertHistoryStatusElement = document.getElementById("alert-history-status");
const alertHistoryListElement = document.getElementById("alert-history-list");
const peakHoursTabElement = document.getElementById("peak-hours-tab");
const liveTrafficTabElement = document.getElementById("live-traffic-tab");
const peakPanelContentElement = document.getElementById("peak-panel-content");
const liveTrafficPanelContentElement = document.getElementById("live-traffic-panel-content");
const peakDataStatusElement = document.getElementById("peak-data-status");
const peakPeriodElement = document.getElementById("peak-period");
const recordsAnalyzedElement = document.getElementById("records-analyzed");
const peakStatsElement = document.getElementById("peak-stats");
const peakChartFrameElement = document.getElementById("peak-chart-frame");
const peakChartElement = document.getElementById("peak-chart");
const trafficHistoryTitleElement = document.getElementById("traffic-history-title");
const trafficHistoryStatusElement = document.getElementById("traffic-history-status");
const trafficHistoryChartElement = document.getElementById("traffic-history-chart");

let hasSuccessfulReading = false;
let latestTimestamp = null;
let latestTimestampReceivedAt = 0;
let selectedRoadName = null;
let activeChartTab = "peak";
let latestSummary = null;
let latestRows = [];
let latestHistoryRecords = [];
let peakChart;
let trafficHistoryChart;
let alertHistoryRecords = null;
let alertEpisodes = [];
const replayState = {
  active: false,
  paused: false,
  frames: [],
  index: 0,
  timer: null,
};

function formatReadingTime(timestamp) {
  return timestamp || "—";
}

function timestampToMilliseconds(timestamp) {
  const match = /^(\d{4})-(\d{2})-(\d{2}) (\d{2}):(\d{2}):(\d{2})$/.exec(timestamp || "");
  if (!match) return Number.NaN;
  return new Date(
    Number(match[1]),
    Number(match[2]) - 1,
    Number(match[3]),
    Number(match[4]),
    Number(match[5]),
    Number(match[6]),
  ).getTime();
}

function setLiveState(state) {
  const states = {
    live: ["Live", "live-indicator"],
    delayed: ["Delayed", "live-indicator is-delayed"],
    offline: ["Offline", "live-indicator is-offline"],
    connecting: ["Connecting", "live-indicator is-connecting"],
    replay: ["Replay", "live-indicator is-delayed"],
  };
  const [label, className] = states[state];
  liveStatusElement.textContent = label;
  liveIndicatorElement.className = className;
}

function setConnectionStatus(message = "", delayed = false) {
  connectionStatusElement.textContent = message;
  connectionStatusElement.className = delayed
    ? "connection-status is-delayed"
    : "connection-status";

  if (replayState.active) {
    setLiveState("replay");
  } else if (message === "Connection lost") {
    setLiveState("offline");
  } else if (delayed) {
    setLiveState("delayed");
  } else if (message) {
    setLiveState("connecting");
  } else {
    setLiveState("live");
  }
}

function createCell(text, className = "") {
  const cell = document.createElement("td");
  cell.textContent = text;
  if (className) cell.className = className;
  return cell;
}

function renderRoads(rows) {
  roadsTableBodyElement.replaceChildren();

  rows.forEach((row, index) => {
    const tableRow = document.createElement("tr");
    const congestionCell = document.createElement("td");
    const congestionInline = document.createElement("span");
    const percentage = Number(row.congestion_percentage);
    const progress = document.createElement("span");
    const progressLabel = document.createElement("span");
    const progressTrack = document.createElement("span");
    const progressBar = document.createElement("span");
    const statusCell = createCell(row.status, `status status-${row.status.toLowerCase()}`);

    tableRow.dataset.roadName = row.road_name;
    tableRow.tabIndex = 0;
    if (index === 0) tableRow.classList.add("is-most-congested");
    if (row.road_name === selectedRoadName) tableRow.classList.add("is-selected");
    tableRow.addEventListener("click", () => selectRoad(row.road_name));
    tableRow.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        selectRoad(row.road_name);
      }
    });

    congestionCell.className = "congestion-cell";
    congestionInline.className = "congestion-inline";
    progress.setAttribute("role", "progressbar");
    progress.setAttribute("aria-label", `${row.road_name} congestion`);
    progress.setAttribute("aria-valuemin", "0");
    progress.setAttribute("aria-valuemax", "100");
    progress.setAttribute("aria-valuenow", String(percentage));
    progressLabel.className = "congestion-label";
    progressLabel.textContent = `${percentage}%`;
    progressTrack.className = "congestion-track";
    progressBar.className = "congestion-bar";
    progressBar.style.width = `${Math.max(0, Math.min(100, percentage))}%`;
    progressTrack.append(progressBar);
    congestionInline.append(progressLabel, progressTrack);
    progress.append(congestionInline);
    congestionCell.append(progress);
    tableRow.append(
      createCell(row.road_name),
      createCell(Number(row.vehicle_count).toLocaleString()),
      congestionCell,
      statusCell,
    );
    roadsTableBodyElement.append(tableRow);
  });
}

function getActiveAlerts(rows) {
  return rows.filter(
    (row) => row.status === "Heavy" && Number(row.congestion_percentage) > ALERT_THRESHOLD,
  );
}

function renderAlerts(alerts) {
  alertsListElement.replaceChildren();
  if (alerts.length === 0) {
    const item = document.createElement("li");
    item.className = "no-alerts";
    item.textContent = "No active alerts";
    alertsListElement.append(item);
    alertIconElement.textContent = "✓";
    alertBannerElement.className = "alert-banner";
    return;
  }

  alertIconElement.textContent = "!";
  alertBannerElement.className = "alert-banner has-alerts";
  alerts.forEach((alert) => {
    const item = document.createElement("li");
    item.className = "alert-item";
    item.textContent = `${alert.road_name}: ${alert.congestion_percentage}% congestion`;
    alertsListElement.append(item);
  });
}

function summaryFromRows(rows) {
  return {
    timestamp: rows[0]?.timestamp || null,
    total_vehicle_count: rows.reduce((total, row) => total + row.vehicle_count, 0),
    total_roads: rows.length,
    average_congestion: rows.length
      ? Number((rows.reduce((total, row) => total + row.congestion_percentage, 0) / rows.length).toFixed(1))
      : 0,
    heavy_roads: getActiveAlerts(rows).length,
  };
}

function showReading(summary, rows, { replay = false } = {}) {
  vehicleCountElement.textContent = Number(summary.total_vehicle_count).toLocaleString();
  activeRoadsCountElement.textContent = Number(summary.total_roads).toLocaleString();
  averageCongestionElement.textContent = `${Number(summary.average_congestion)}%`;
  activeAlertsCountElement.textContent = Number(summary.heavy_roads).toLocaleString();
  lastReadingTimeElement.textContent = formatReadingTime(summary.timestamp);
  lastReadingTimeElement.dateTime = summary.timestamp || "";
  renderRoads(rows);
  renderAlerts(getActiveAlerts(rows));

  if (replay) {
    setConnectionStatus(`Replay · ${selectedRoadName || "All roads"}`);
    hasSuccessfulReading = true;
    return;
  }

  if (summary.timestamp !== latestTimestamp) {
    latestTimestamp = summary.timestamp;
    latestTimestampReceivedAt = Date.now();
  }
  const delayed = Date.now() - latestTimestampReceivedAt >= STALE_READING_MS;
  setConnectionStatus(delayed ? "Reading delayed" : "", delayed);
  hasSuccessfulReading = true;
}

function showConnectionFailure() {
  setConnectionStatus("Connection lost");
  if (!hasSuccessfulReading) {
    [vehicleCountElement, activeRoadsCountElement, averageCongestionElement, activeAlertsCountElement]
      .forEach((element) => { element.textContent = "—"; });
    lastReadingTimeElement.textContent = "—";
    lastReadingTimeElement.dateTime = "";
  }
}

function cycleRowsFromRecords(records, expectedRoads = 5) {
  const cyclesByTimestamp = new Map();
  records.forEach((record) => {
    if (!cyclesByTimestamp.has(record.timestamp)) cyclesByTimestamp.set(record.timestamp, []);
    cyclesByTimestamp.get(record.timestamp).push(record);
  });

  return [...cyclesByTimestamp.entries()]
    .map(([timestamp, rows]) => {
      const uniqueRows = [...new Map(rows.map((row) => [row.road_name, row])).values()];
      return { timestamp, rows: uniqueRows };
    })
    .filter(({ rows }) => rows.length === expectedRoads)
    .sort((first, second) => first.timestamp.localeCompare(second.timestamp));
}

function getCompleteCycle(summary, records) {
  if (!summary.timestamp || !Array.isArray(records) || summary.total_roads <= 0) return null;
  const match = cycleRowsFromRecords(records, summary.total_roads)
    .find((cycle) => cycle.timestamp === summary.timestamp);
  if (!match) return null;
  const rows = match.rows.sort((first, second) => second.congestion_percentage - first.congestion_percentage);
  const computed = summaryFromRows(rows);
  if (computed.total_vehicle_count !== summary.total_vehicle_count || computed.heavy_roads !== summary.heavy_roads) {
    return null;
  }
  return rows;
}

function calculateAlertEpisodes(records, maxGapMs = MAX_CONFIRMED_ALERT_GAP_MS) {
  const recordsByRoad = new Map();
  records.forEach((record) => {
    if (!recordsByRoad.has(record.road_name)) recordsByRoad.set(record.road_name, []);
    recordsByRoad.get(record.road_name).push(record);
  });

  const episodes = [];
  recordsByRoad.forEach((roadRecords, roadName) => {
    const sorted = [...roadRecords].sort((first, second) => first.timestamp.localeCompare(second.timestamp));
    let active = null;

    sorted.forEach((record) => {
      const timestampMs = timestampToMilliseconds(record.timestamp);
      const isAlert = Number(record.congestion_percentage) > ALERT_THRESHOLD;

      if (!active && isAlert) {
        active = {
          roadName,
          startTimestamp: record.timestamp,
          lastTimestamp: record.timestamp,
          lastTimestampMs: timestampMs,
          peakCongestion: Number(record.congestion_percentage),
          durationMs: 0,
        };
        return;
      }

      if (!active) return;
      const gapMs = timestampMs - active.lastTimestampMs;
      const gapIsConfirmed = !Number.isNaN(gapMs) && gapMs >= 0 && gapMs <= maxGapMs;

      if (isAlert) {
        if (!gapIsConfirmed) {
          episodes.push({ ...active, endTimestamp: active.lastTimestamp, ongoing: false });
          active = {
            roadName,
            startTimestamp: record.timestamp,
            lastTimestamp: record.timestamp,
            lastTimestampMs: timestampMs,
            peakCongestion: Number(record.congestion_percentage),
            durationMs: 0,
          };
          return;
        }
        active.durationMs += gapMs;
        active.lastTimestamp = record.timestamp;
        active.lastTimestampMs = timestampMs;
        active.peakCongestion = Math.max(active.peakCongestion, Number(record.congestion_percentage));
        return;
      }

      if (gapIsConfirmed) active.durationMs += gapMs;
      episodes.push({ ...active, endTimestamp: record.timestamp, ongoing: false });
      active = null;
    });

    if (active) episodes.push({ ...active, endTimestamp: active.lastTimestamp, ongoing: true });
  });

  return episodes.sort((first, second) => second.endTimestamp.localeCompare(first.endTimestamp));
}

function formatDuration(durationMs) {
  const seconds = Math.round(durationMs / 1_000);
  if (seconds < 60) return `${seconds} second${seconds === 1 ? "" : "s"}`;
  const minutes = Math.floor(seconds / 60);
  const remainingSeconds = seconds % 60;
  return remainingSeconds ? `${minutes}m ${remainingSeconds}s` : `${minutes} min`;
}

function renderAlertHistory(episodes) {
  alertHistoryListElement.replaceChildren();
  if (episodes.length === 0) {
    const message = document.createElement("p");
    message.className = "no-alerts";
    message.textContent = "No recorded alerts available";
    alertHistoryListElement.append(message);
    return;
  }

  episodes.slice(0, 5).forEach((episode) => {
    const item = document.createElement("article");
    const road = document.createElement("strong");
    const start = document.createElement("span");
    const peak = document.createElement("span");
    const duration = document.createElement("span");
    const replay = document.createElement("button");

    item.className = "alert-history-item";
    road.className = "alert-history-road";
    peak.className = "alert-history-value";
    duration.className = "alert-history-duration";
    road.textContent = episode.roadName;
    start.textContent = `Start ${episode.startTimestamp}`;
    peak.textContent = `Peak ${episode.peakCongestion}%`;
    duration.textContent = episode.ongoing ? "Ongoing" : formatDuration(episode.durationMs);
    replay.className = "alert-history-replay";
    replay.type = "button";
    replay.textContent = "Replay this alert";
    replay.addEventListener("click", () => startReplayForAlert(episode));
    item.append(road, start, peak, duration, replay);
    alertHistoryListElement.append(item);
  });
}

async function toggleAlertHistory() {
  const willOpen = alertHistoryPanelElement.hidden;
  alertHistoryPanelElement.hidden = !willOpen;
  alertHistoryButtonElement.textContent = willOpen ? "Hide alert history" : "View alert history";
  if (!willOpen || alertHistoryRecords) return;

  alertHistoryButtonElement.disabled = true;
  alertHistoryStatusElement.textContent = "Loading history…";
  try {
    const response = await fetch(ALERT_HISTORY_ENDPOINT, { cache: "no-store" });
    if (!response.ok) throw new Error("Alert history request failed");
    const history = await response.json();
    if (!Array.isArray(history.episodes)) throw new Error("Alert history response has an unexpected shape");
    alertEpisodes = history.episodes;
    renderAlertHistory(alertEpisodes);
    alertHistoryStatusElement.textContent = "";
  } catch (error) {
    console.error("Unable to load alert history:", error);
    alertHistoryStatusElement.textContent = "Unable to load alert history";
  } finally {
    alertHistoryButtonElement.disabled = false;
  }
}

function showIncompleteCycle() {
  if (hasSuccessfulReading) setConnectionStatus("Waiting for a complete reading");
}

function setActiveChartTab(tab) {
  activeChartTab = tab;
  const live = tab === "live";
  peakHoursTabElement.classList.toggle("is-active", !live);
  peakHoursTabElement.setAttribute("aria-selected", String(!live));
  liveTrafficTabElement.classList.toggle("is-active", live);
  liveTrafficTabElement.setAttribute("aria-selected", String(live));
  peakPanelContentElement.hidden = live;
  liveTrafficPanelContentElement.hidden = !live;
  if (live) renderCurrentTrafficHistory();
}

function selectRoad(roadName) {
  selectedRoadName = roadName;
  allRoadsButtonElement.disabled = false;
  setActiveChartTab("live");
  renderRoads(latestRows);
  renderCurrentTrafficHistory();
}

function selectAllRoads() {
  selectedRoadName = null;
  allRoadsButtonElement.disabled = true;
  renderRoads(latestRows);
  renderCurrentTrafficHistory();
}

function historySeries(records, summary, rows) {
  const currentCycle = { timestamp: summary.timestamp, rows };
  const cycles = cycleRowsFromRecords(records, summary.total_roads)
    .filter((cycle) => cycle.timestamp <= summary.timestamp);
  const existingIndex = cycles.findIndex((cycle) => cycle.timestamp === summary.timestamp);
  if (existingIndex >= 0) cycles[existingIndex] = currentCycle;
  else cycles.push(currentCycle);
  cycles.sort((first, second) => first.timestamp.localeCompare(second.timestamp));

  const latestTime = timestampToMilliseconds(summary.timestamp);
  const recent = cycles.filter((cycle) => {
    const cycleTime = timestampToMilliseconds(cycle.timestamp);
    return Number.isNaN(latestTime) || Number.isNaN(cycleTime) || cycleTime >= latestTime - HISTORY_WINDOW_MS;
  });
  return recent.map((cycle) => ({
    label: cycle.timestamp.slice(11),
    value: selectedRoadName
      ? cycle.rows.find((row) => row.road_name === selectedRoadName)?.vehicle_count ?? 0
      : cycle.rows.reduce((total, row) => total + row.vehicle_count, 0),
  }));
}

function renderTrafficHistory(records, summary, rows) {
  if (!summary?.timestamp || !rows.length) return;
  const series = historySeries(records, summary, rows);
  trafficHistoryTitleElement.textContent = selectedRoadName
    ? `${selectedRoadName} · Last 5 minutes`
    : "All roads · Last 5 minutes";
  trafficHistoryStatusElement.textContent = series.length ? "" : "Waiting for readings";
  const labels = series.map((point) => point.label);
  const values = series.map((point) => point.value);

  if (!trafficHistoryChart) {
    if (typeof Chart === "undefined") return;
    trafficHistoryChart = new Chart(trafficHistoryChartElement, {
      type: "line",
      data: {
        labels,
        datasets: [{
          data: values,
          borderColor: CHART_COLORS.mint,
          backgroundColor: "rgb(101 225 189 / 16%)",
          fill: true,
          tension: 0.28,
          borderWidth: 2,
          pointRadius: (context) => context.dataIndex === values.length - 1 ? 4 : 0,
          pointBackgroundColor: CHART_COLORS.mint,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
        plugins: { legend: { display: false }, tooltip: { enabled: true } },
        scales: {
          x: { grid: { display: false }, border: { display: false }, ticks: { color: CHART_COLORS.secondary, maxTicksLimit: 6 } },
          y: { beginAtZero: true, grid: { color: CHART_COLORS.grid }, border: { display: false }, ticks: { color: CHART_COLORS.secondary, precision: 0 } },
        },
      },
    });
    return;
  }

  trafficHistoryChart.data.labels = labels;
  trafficHistoryChart.data.datasets[0].data = values;
  trafficHistoryChart.data.datasets[0].pointRadius = (context) => context.dataIndex === values.length - 1 ? 4 : 0;
  trafficHistoryChart.update();
}

function renderCurrentTrafficHistory() {
  if (replayState.active) {
    const records = replayState.frames.slice(0, replayState.index + 1).flatMap((frame) => frame.rows);
    const frame = replayState.frames[replayState.index];
    if (frame) renderTrafficHistory(records, summaryFromRows(frame.rows), frame.rows);
    return;
  }
  if (latestSummary && latestRows.length) renderTrafficHistory(latestHistoryRecords, latestSummary, latestRows);
}

const peakValueLabelsPlugin = {
  id: "peakValueLabels",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea } = chart;
    const bars = chart.getDatasetMeta(0).data;
    const values = chart.data.datasets[0].data;
    ctx.save();
    ctx.fillStyle = CHART_COLORS.primary;
    ctx.font = "700 12px Arial";
    ctx.textBaseline = "middle";
    bars.forEach((bar, index) => {
      const label = `${values[index]}%`;
      const labelX = Math.min(bar.x + 7, chartArea.right - ctx.measureText(label).width);
      ctx.fillText(label, labelX, bar.y);
    });
    ctx.restore();
  },
};

function renderPeakChart(hourlyBreakdown, peakHour) {
  const labels = hourlyBreakdown.map((period) => period.label);
  const values = hourlyBreakdown.map((period) => Number(period.average_congestion));
  const colors = hourlyBreakdown.map((period) => period.label === peakHour ? CHART_COLORS.gold : CHART_COLORS.mint);
  if (!peakChart) {
    if (typeof Chart === "undefined") throw new Error("Chart.js did not load");
    peakChart = new Chart(peakChartElement, {
      type: "bar",
      data: { labels, datasets: [{ data: values, backgroundColor: colors, borderRadius: 6, barPercentage: 0.62 }] },
      plugins: [peakValueLabelsPlugin],
      options: {
        indexAxis: "y", responsive: true, maintainAspectRatio: false, animation: false,
        layout: { padding: { right: 40 } }, plugins: { legend: { display: false }, tooltip: { enabled: false } },
        scales: {
          x: { min: 0, max: 100, grid: { color: CHART_COLORS.grid }, border: { display: false }, ticks: { color: CHART_COLORS.secondary, callback: (value) => `${value}%` } },
          y: { grid: { display: false }, border: { display: false }, ticks: { color: CHART_COLORS.secondary, font: { size: 11, weight: "600" } } },
        },
      },
    });
    return;
  }
  peakChart.data.labels = labels;
  peakChart.data.datasets[0].data = values;
  peakChart.data.datasets[0].backgroundColor = colors;
  peakChart.update();
}

function showInsufficientPeakData() {
  peakDataStatusElement.textContent = "Not enough historical data yet";
  peakPeriodElement.textContent = "—";
  recordsAnalyzedElement.textContent = "—";
  peakStatsElement.hidden = true;
  peakChartFrameElement.hidden = true;
}

function showPeakHours(peakData) {
  const breakdown = peakData.hourly_breakdown;
  const peakPeriod = breakdown.find((period) => period.label === peakData.peak_hour);
  if (peakData.status !== "ok" || !Array.isArray(breakdown) || !peakPeriod) throw new Error("Peak-hours response has an unexpected shape");
  peakPeriodElement.textContent = `${peakData.peak_hour} (${peakPeriod.average_congestion}%)`;
  recordsAnalyzedElement.textContent = peakData.total_records_analyzed.toLocaleString();
  peakDataStatusElement.textContent = "";
  peakStatsElement.hidden = false;
  peakChartFrameElement.hidden = false;
  renderPeakChart(breakdown, peakData.peak_hour);
}

async function refreshPeakHours() {
  if (replayState.active) return;
  try {
    const response = await fetch(PEAK_HOURS_ENDPOINT, { cache: "no-store" });
    if (!response.ok) throw new Error("Peak-hours request failed");
    const data = await response.json();
    if (data.status === "insufficient_data") showInsufficientPeakData();
    else showPeakHours(data);
  } catch (error) {
    console.error("Unable to load peak-hours data:", error);
    peakDataStatusElement.textContent = "Unable to load peak-hours data";
  }
}

async function refreshTrafficSummary() {
  if (replayState.active) return;
  try {
    const [summaryResponse, currentResponse, historyResponse] = await Promise.all([
      fetch(SUMMARY_ENDPOINT, { cache: "no-store" }),
      fetch(TRAFFIC_ENDPOINT, { cache: "no-store" }),
      fetch(HISTORY_ENDPOINT, { cache: "no-store" }),
    ]);
    if (!summaryResponse.ok || !currentResponse.ok || !historyResponse.ok) throw new Error("Traffic data request failed");
    const [summary, currentRecords, historyRecords] = await Promise.all([
      summaryResponse.json(), currentResponse.json(), historyResponse.json(),
    ]);
    const completeRows = getCompleteCycle(summary, currentRecords);
    if (!completeRows) { showIncompleteCycle(); return; }
    latestSummary = summary;
    latestRows = completeRows;
    latestHistoryRecords = historyRecords;
    showReading(summary, completeRows);
    if (activeChartTab === "live") renderCurrentTrafficHistory();
  } catch (error) {
    console.error("Unable to load traffic summary:", error);
    showConnectionFailure();
  }
}

function setReplayControls() {
  replayButtonElement.hidden = replayState.active;
  pauseReplayButtonElement.hidden = !replayState.active;
  backToLiveButtonElement.hidden = !replayState.active;
  pauseReplayButtonElement.textContent = replayState.paused ? "Resume" : "Pause";
}

function stopReplayTimer() {
  if (replayState.timer) window.clearInterval(replayState.timer);
  replayState.timer = null;
}

function showReplayFrame() {
  const frame = replayState.frames[replayState.index];
  if (!frame) return;
  const rows = [...frame.rows].sort((first, second) => second.congestion_percentage - first.congestion_percentage);
  showReading(summaryFromRows(rows), rows, { replay: true });
  if (activeChartTab === "live") renderCurrentTrafficHistory();
}

function advanceReplay() {
  if (replayState.paused) return;
  showReplayFrame();
  if (replayState.index >= replayState.frames.length - 1) {
    replayState.paused = true;
    stopReplayTimer();
    setReplayControls();
    return;
  }
  replayState.index += 1;
}

function beginReplay(records, episode) {
  const cycles = cycleRowsFromRecords(records);
  const startIndex = cycles.findIndex((cycle) => cycle.timestamp === episode.startTimestamp);
  const endIndex = cycles.findIndex((cycle) => cycle.timestamp === episode.endTimestamp);
  if (startIndex < 0) throw new Error("Replay start reading was not found");

  selectedRoadName = episode.roadName;
  allRoadsButtonElement.disabled = false;
  // Start on the alert's first Heavy reading so the replay timestamp matches
  // the history item the user selected.
  const frameStart = startIndex;
  const frameEnd = endIndex >= startIndex
    ? Math.min(cycles.length, endIndex + 1)
    : Math.min(cycles.length, startIndex + 7);
  replayState.active = true;
  // Let the selected alert open on its exact first Heavy reading. The user
  // can explicitly continue through the following frames with Resume.
  replayState.paused = true;
  replayState.frames = cycles.slice(frameStart, frameEnd);
  replayState.index = 0;
  setActiveChartTab("live");
  setReplayControls();
  showReplayFrame();
  replayState.timer = window.setInterval(advanceReplay, REPLAY_INTERVAL_MS);
}

async function startReplayForAlert(episode) {
  replayButtonElement.disabled = true;
  try {
    const records = alertHistoryRecords || await (async () => {
      const response = await fetch(REPLAY_ENDPOINT, { cache: "no-store" });
      if (!response.ok) throw new Error("Replay history request failed");
      return response.json();
    })();
    alertHistoryRecords = records;
    beginReplay(records, episode);
  } catch (error) {
    console.error("Unable to start replay:", error);
    setConnectionStatus("Replay unavailable");
  } finally {
    replayButtonElement.disabled = false;
  }
}

async function startReplay() {
  replayButtonElement.disabled = true;
  try {
    const response = await fetch(REPLAY_ENDPOINT, { cache: "no-store" });
    if (!response.ok) throw new Error("Replay history request failed");
    const records = await response.json();
    alertHistoryRecords = records;
    alertEpisodes = calculateAlertEpisodes(records);
    const latestEpisode = alertEpisodes[0];
    if (!latestEpisode) {
      setConnectionStatus("No recorded alerts available for replay");
      return;
    }
    beginReplay(records, latestEpisode);
  } catch (error) {
    console.error("Unable to start replay:", error);
    setConnectionStatus("Replay unavailable");
  } finally {
    replayButtonElement.disabled = false;
  }
}

function toggleReplayPause() {
  replayState.paused = !replayState.paused;
  setReplayControls();
  if (!replayState.paused && !replayState.timer) replayState.timer = window.setInterval(advanceReplay, REPLAY_INTERVAL_MS);
}

async function backToLive() {
  stopReplayTimer();
  replayState.active = false;
  replayState.paused = false;
  replayState.frames = [];
  replayState.index = 0;
  setReplayControls();
  setLiveState("connecting");
  await refreshDashboard();
}

async function refreshDashboard() {
  if (replayState.active) return;
  await Promise.all([refreshTrafficSummary(), refreshPeakHours()]);
}

peakHoursTabElement.addEventListener("click", () => setActiveChartTab("peak"));
liveTrafficTabElement.addEventListener("click", () => setActiveChartTab("live"));
allRoadsButtonElement.addEventListener("click", selectAllRoads);
replayButtonElement.addEventListener("click", startReplay);
pauseReplayButtonElement.addEventListener("click", toggleReplayPause);
backToLiveButtonElement.addEventListener("click", backToLive);
alertHistoryButtonElement.addEventListener("click", toggleAlertHistory);

refreshDashboard();
window.setInterval(refreshDashboard, REFRESH_INTERVAL_MS);
