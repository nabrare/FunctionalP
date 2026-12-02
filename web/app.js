// JavaScript handles the page. Python performs the lab calculations.
const byId = (id) => document.getElementById(id);
let latestForecast = null;
let eventSequence = [];

function showScreen(name) {
  document.querySelectorAll(".screen").forEach((screen) => {
    screen.hidden = screen.id !== name;
  });
  document.querySelectorAll("nav [data-screen]").forEach((button) => {
    if (button.dataset.screen === name) button.setAttribute("aria-current", "page");
    else button.removeAttribute("aria-current");
  });
  byId("menu").hidden = true;
  byId("burger").setAttribute("aria-expanded", "false");
}

function displayJson(id, value) {
  byId(id).textContent = JSON.stringify(value, null, 2);
}

async function request(url, body) {
  const options = body === undefined ? {} : {
    method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify(body),
  };
  const response = await fetch(url, options);
  if (!response.ok) {
    const error = await response.json();
    throw new Error(typeof error.detail === "string" ? error.detail : "Check the input values.");
  }
  return response.json();
}

async function loadData() {
  const data = await request("/api/data");
  byId("cards").replaceChildren();
  Object.entries(data.counts).forEach(([label, value]) => {
    const card = document.createElement("div");
    card.className = "card";
    const number = document.createElement("b");
    number.textContent = value;
    card.append(number, document.createTextNode(label));
    byId("cards").append(card);
  });
  byId("stats-rows").replaceChildren();
  const units = {temp: "°C", hum_air: "%", hum_soil: "%", light: "lx", co2: "ppm"};
  Object.entries(data.stats).forEach(([kind, stats]) => {
    const row = document.createElement("tr");
    [kind + " (" + units[kind] + ")", stats.min, stats.max,
      stats.avg === null ? "—" : stats.avg.toFixed(2), stats.count].forEach((value) => {
      const cell = document.createElement("td");
      cell.textContent = value;
      row.append(cell);
    });
    byId("stats-rows").append(row);
  });
  displayJson("zones", data.zones);
  displayJson("profiles", data.profiles);
  displayJson("seed-sample", data.sample);
  const selection = byId("filter-zone").value || "house-a";
  byId("filter-zone").replaceChildren();
  data.zones.forEach((zone) => {
    const option = document.createElement("option");
    option.value = zone.id;
    option.textContent = zone.name;
    byId("filter-zone").append(option);
  });
  byId("filter-zone").value = selection;
  byId("sensor-options").replaceChildren();
  data.sensors.forEach((sensor) => {
    const option = document.createElement("option");
    option.value = sensor.id;
    option.textContent = sensor.kind + " · " + sensor.unit;
    byId("sensor-options").append(option);
  });
  byId("load-status").textContent = "Seed loaded: " + data.counts.readings + " historical readings.";
}

async function calculateCommands() {
  const result = await request("/api/demo", {
    zone_id: byId("zone").value, manual: byId("mode").value === "manual",
    temp: Number(byId("temperature").value), hum_air: Number(byId("humidity").value),
    hum_soil: Number(byId("soil").value), light: Number(byId("light").value),
    co2: Number(byId("co2").value), time: byId("control-time").value,
  });
  byId("control-summary").textContent =
    `${result.recommendations.length} recommended commands · ${result.commands.length} simulated commands · Operating window: ${result.operating ? "open" : "closed"}`;
  displayJson("control-result", result);
}

async function filterReadings() {
  const result = await request("/api/filter", {
    zone_id: byId("filter-zone").value, kind: byId("filter-kind").value,
    start: byId("filter-start").value, end: byId("filter-end").value,
  });
  byId("filter-summary").textContent =
    `${result.count} readings selected · ${result.descendants.length} descendant beds · ${result.slot_count} operating minute slots`;
  displayJson("filter-result", result);
}

async function runForecast() {
  const result = await request("/api/forecast", {
    zone_id: byId("forecast-zone").value, day: byId("forecast-day").value,
    window: Number(byId("forecast-window").value),
    irrigation: byId("forecast-irrigation").value === "true",
  });
  latestForecast = result;
  byId("download").disabled = false;
  byId("forecast-summary").textContent =
    `${result.reading_count.toLocaleString()} readings · Without cache: ${result.uncached_ms.toFixed(3)} ms · Cache hit: ${result.cached_ms.toFixed(3)} ms · Equal results: ${result.equal_results ? "yes" : "no"}`;
  displayJson("forecast-result", result);
}

async function processReading() {
  const result = await request("/api/reading", {
    sensor_id: byId("reading-sensor").value,
    ts: byId("reading-time").value,
    value: Number(byId("reading-value").value),
  });
  byId("reading-summary").textContent = result.status === "rejected"
    ? "Rejected: " + result.error.message
    : "Accepted · " + (result.alert ? result.alert.message : "No alert");
  displayJson("reading-result", result);
  displayJson("reading-report", result);
}

async function runLazy() {
  const result = await request("/api/lazy", {
    min_minutes: Number(byId("lazy-minutes").value),
    command_limit: Number(byId("lazy-limit").value),
  });
  byId("lazy-summary").textContent =
    `${result.command_count} commands pulled · ${result.consumed_readings}/${result.total_readings} readings consumed · Before first pull: ${result.consumed_before_next}`;
  displayJson("lazy-result", result);
  displayJson("lazy-report", result);
}

async function runServices() {
  const result = await request("/api/services", {
    zone_id: byId("service-zone").value, now: byId("service-now").value,
  });
  byId("service-summary").textContent =
    `${result.commands.length} command requests · ${result.active_alerts.length} active alerts · Operating window: ${result.operating ? "open" : "closed"}`;
  displayJson("service-steps", {
    flow: result.flow, snapshot: result.snapshot,
    missing_metrics: result.missing_metrics,
    recommendations: result.recommendations, commands: result.commands,
    active_alerts: result.active_alerts,
  });
  displayJson("daily-report", {
    ...result.daily_report, replay_tick_count: result.replay_tick_count,
  });
}

function eventPayload(name) {
  const ts = "2026-01-01T12:" + String(eventSequence.length).padStart(2, "0");
  const data = {
    READING: {zone_id: "a1", sensor_id: "a1-temp", kind: "temp", value: 31},
    MODE_TICK: {zone_id: "house-a", mode: "auto", schedule: [["06:00", "22:00"]]},
    ACTUATE: {actuator_id: "a-fan", action: "ON"},
    ALERT_RAISED: {alert_id: "warm-a1", zone_id: "a1", sensor_id: "a1-temp", code: "TEMP_HIGH", message: "Temperature is high"},
    ALERT_CLEARED: {alert_id: "warm-a1"},
    DEVICE_OFFLINE: {device_id: "D-a1-temp"},
    DEVICE_ONLINE: {device_id: "D-a1-temp"},
  };
  return {ts, ...data[name]};
}

async function publishDemoEvent(name) {
  const proposed = name === null ? [] : [...eventSequence, {name, payload: eventPayload(name)}];
  const result = await request("/api/events", {events: proposed});
  eventSequence = proposed;
  byId("event-summary").textContent =
    `${result.event_count} events · ${Object.keys(result.state.alerts).length} active alerts · ${result.state.commands.length} commands`;
  displayJson("event-zones", result.state.zones);
  displayJson("event-alerts", result.state.alerts);
  displayJson("event-actions", {commands: result.state.commands, modes: result.state.modes});
  displayJson("event-devices", result.state.devices);
  displayJson("event-history", result.events);
}

// Every form uses the same small error/loading wrapper.
function connectForm(id, action) {
  byId(id).addEventListener("submit", async (event) => {
    event.preventDefault();
    const button = event.currentTarget.querySelector("button");
    button.disabled = true;
    byId("error").textContent = "";
    try { await action(); }
    catch (error) { byId("error").textContent = error.message; }
    finally { button.disabled = false; }
  });
}

byId("burger").addEventListener("click", () => {
  const open = byId("menu").hidden;
  byId("menu").hidden = !open;
  byId("burger").setAttribute("aria-expanded", String(open));
});
document.querySelectorAll("[data-screen]").forEach((button) => {
  button.addEventListener("click", () => showScreen(button.dataset.screen));
});
connectForm("controls", calculateCommands);
connectForm("reading-controls", processReading);
connectForm("filter-controls", filterReadings);
connectForm("forecast-controls", runForecast);
connectForm("lazy-controls", runLazy);
connectForm("service-controls", runServices);
document.querySelectorAll("[data-event], #event-reset").forEach((button) => {
  button.addEventListener("click", async () => {
    const buttons = document.querySelectorAll("[data-event], #event-reset");
    buttons.forEach((item) => { item.disabled = true; });
    byId("error").textContent = "";
    try { await publishDemoEvent(button.id === "event-reset" ? null : button.dataset.event); }
    catch (error) { byId("error").textContent = error.message; }
    finally { buttons.forEach((item) => { item.disabled = false; }); }
  });
});
byId("load-seed").addEventListener("click", async () => {
  byId("error").textContent = "";
  try { await loadData(); }
  catch (error) { byId("error").textContent = error.message; }
});
byId("download").addEventListener("click", () => {
  if (!latestForecast) return;
  const blob = new Blob([JSON.stringify(latestForecast, null, 2)], {type: "application/json"});
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = "soil-forecast.json";
  link.click();
  URL.revokeObjectURL(url);
});
showScreen("overview");
loadData().catch((error) => { byId("error").textContent = error.message; });


async function runWeekly() {
  const result = await request("/api/weekly", {start: byId("weekly-start").value});
  byId("weekly-summary").textContent =
    `${result.days.length} days · ${result.days_with_data} with data · ${result.reading_count} readings · ${result.command_count} pump transitions · ${result.alert_count} alert activations`;
  displayJson("weekly-flow", {flow: result.flow, execution: result.execution});
  displayJson("weekly-result", result);
  byId("weekly-rows").replaceChildren();
  byId("weekly-bars").replaceChildren();
  result.days.forEach((day) => {
    const row = document.createElement("tr");
    [day.date, day.reading_count, day.command_count, day.alert_count,
      day.percent_outside === null ? "No data" : day.percent_outside + "%"].forEach((value) => {
      const cell = document.createElement("td"); cell.textContent = value; row.append(cell);
    });
    byId("weekly-rows").append(row);
    const label = document.createElement("p");
    label.textContent = day.date + ": " + (day.percent_outside === null ? "No data" : day.percent_outside + "% outside target");
    if (day.percent_outside !== null) {
      const bar = document.createElement("progress");
      bar.max = 100; bar.value = day.percent_outside;
      bar.setAttribute("aria-label", label.textContent);
      label.append(document.createElement("br"), bar);
    }
    byId("weekly-bars").append(label);
  });
}
connectForm("weekly-controls", runWeekly);
