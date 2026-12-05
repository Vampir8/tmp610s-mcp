const statusLabel = document.getElementById("status");
const value = document.getElementById("value");
const unit = document.getElementById("unit");
const mode = document.getElementById("function");
const range = document.getElementById("range");
const gauge = document.getElementById("gauge");
const extremes = document.getElementById("extremes");
const canvas = document.getElementById("chart");
const language = document.getElementById("language");
const storageKey = "tmp610s.language";
const requestedLanguage = new URLSearchParams(location.search).get("lang");
const supported = code => Object.hasOwn(translations, code);
let locale = "en";
let feedbackKey = "";

function storedLocale() {
  try { return localStorage.getItem(storageKey); }
  catch { return null; }
}

function t(key, fields = {}) {
  const lookup = catalog => key.split(".").reduce((value, part) => value?.[part], catalog);
  const template = lookup(translations[locale]) ?? lookup(translations.en) ?? key;
  return template.replace(/\{(\w+)\}/g, (match, name) => fields[name] ?? match);
}

function setLocale(code) {
  locale = supported(code) ? code : "en";
  language.value = locale;
  document.documentElement.lang = locale;
  document.title = t("title");
  document.getElementById("overlay").href = "/obs?lang=" + encodeURIComponent(locale);
  for (const element of document.querySelectorAll("[data-text]")) {
    element.textContent = t(element.dataset.text);
  }
  for (const element of document.querySelectorAll("[data-label]")) {
    element.setAttribute("aria-label", t(element.dataset.label));
  }
  for (const option of functionSelect.options) option.textContent = t("modes." + option.value);
  for (const option of rangeSelect.options) {
    if (/^\d+$/.test(option.value)) option.textContent = t("manual", { index: option.value });
  }
  setFeedback(feedbackKey);
  for (const entry of savedList.children) formatSaved(entry);
  render(lastState);
}

function setFeedback(key) {
  feedbackKey = key;
  feedback.textContent = key ? t(key) : "";
}

function draw(history, now, measurementUnit) {
  const { width, height } = canvas.getBoundingClientRect();
  if (!width || !height) return;
  const scale = window.devicePixelRatio || 1;
  canvas.width = width * scale;
  canvas.height = height * scale;
  const ctx = canvas.getContext("2d");
  ctx.scale(scale, scale);

  const left = 65;
  const top = 14;
  const right = width - 8;
  const bottom = height - 12;
  const readings = history.filter(([, v]) => v !== null).map(([, v]) => v);
  const low = readings.length ? Math.min(...readings) : 0;
  const high = readings.length ? Math.max(...readings) : 1;
  const pad = (high - low) * .1 || Math.abs(high) * .005 || .01;
  const min = low - pad;
  const max = high + pad;
  ctx.font = "11px Segoe UI, sans-serif";
  ctx.textAlign = "right";
  ctx.textBaseline = "middle";
  for (let i = 0; i <= 4; i++) {
    const y = top + (bottom - top) * i / 4;
    ctx.strokeStyle = "#d6e1eb";
    ctx.beginPath();
    ctx.moveTo(left, y);
    ctx.lineTo(right, y);
    ctx.stroke();
    if (readings.length) {
      ctx.fillStyle = "#51667b";
      ctx.fillText(Number((max - (max - min) * i / 4).toPrecision(5)), left - 8, y);
    }
  }
  ctx.fillStyle = "#51667b";
  ctx.textAlign = "left";
  if (readings.length) ctx.fillText(measurementUnit, left + 6, 6);
  else ctx.fillText(t("noSamples"), left + 6, height / 2);
  ctx.strokeStyle = ctx.fillStyle = "#135dbb";
  ctx.lineWidth = 2;
  let previous = null;
  for (const [t, v] of history) {
    if (v === null) { previous = null; continue; }
    const x = Math.max(left, right - (now - t) / 60 * (right - left));
    const y = bottom - (v - min) / (max - min) * (bottom - top);
    ctx.beginPath();
    if (previous && t - previous.t <= 4) {
      ctx.moveTo(previous.x, previous.y);
      ctx.lineTo(x, y);
      ctx.stroke();
    } else {
      ctx.arc(x, y, 2, 0, 2 * Math.PI);
      ctx.fill();
    }
    previous = { x, y, t };
  }
}

function drawGauge(reading, history) {
  const values = history.map(([, v]) => v).filter(v => v !== null);
  const min = values.length ? Math.min(...values) : null;
  const max = values.length ? Math.max(...values) : null;
  const format = (v) => Number(v.toPrecision(6));
  extremes.textContent = reading && min !== null
    ? t("extrema", { min: format(min), max: format(max), unit: reading.unit }) : "";
  const { width, height } = gauge.getBoundingClientRect();
  if (!width || !height) return;
  const scale = window.devicePixelRatio || 1;
  gauge.width = width * scale;
  gauge.height = height * scale;
  const ctx = gauge.getContext("2d");
  ctx.scale(scale, scale);
  const radius = Math.min(width * .43, 140);
  const centerY = radius + 16;
  const start = 1.19 * Math.PI;
  const end = 1.81 * Math.PI;
  const arc = (color, stop) => {
    ctx.beginPath();
    ctx.strokeStyle = color;
    ctx.lineWidth = 8;
    ctx.lineCap = "round";
    ctx.arc(width / 2, centerY, radius, start, stop);
    ctx.stroke();
  };
  arc("#d6e1eb", end);
  if (reading?.value == null || min === null) return;
  const position = min === max ? .5 : Math.max(0, Math.min(1, (reading.value - min) / (max - min)));
  arc("#135dbb", start + (end - start) * position);
}

function render(data) {
  const reading = data.reading;
  const show = reading && ["live", "demo", "hold"].includes(data.status);
  statusLabel.textContent = t("status." + data.status);
  statusLabel.dataset.state = data.status;
  value.textContent = show ? reading.display.slice(0, -reading.unit.length).trim() : "—";
  unit.textContent = show ? reading.unit : "";
  mode.textContent = show ? (reading.function_alias ? t("modes." + reading.function_alias) : reading.function) : t("multimeter");
  range.textContent = show ? t("range") + " " + reading.range : "";
  updateControls(data, show);
  drawGauge(show ? reading : null, data.history);
  draw(data.history, data.now, reading?.unit || "");
}

async function refresh() {
  try {
    const response = await fetch("/api/state", { cache: "no-store" });
    if (!response.ok) throw new Error("HTTP " + response.status);
    render(await response.json());
  } catch {
    render({ status: "offline", history: [] });
  } finally {
    setTimeout(refresh, 300);
  }
}
const form = document.getElementById("modeForm");
const functionSelect = document.getElementById("functionSelect");
const rangeSelect = document.getElementById("rangeSelect");
const apply = document.getElementById("apply");
const hold = document.getElementById("hold");
const relative = document.getElementById("relative");
const reference = document.getElementById("reference");
const save = document.getElementById("save");
const exportButton = document.getElementById("export");
const feedback = document.getElementById("feedback");
const savedList = document.getElementById("saved");
const saved = [];
let lastState = { status: "connecting", history: [] };
let busy = false;
let edited = false;

function updateControls(data, show) {
  lastState = { ...data, show };
  const controls = data.controls || {};
  apply.disabled = hold.disabled = relative.disabled = busy || !data.can_control;
  save.disabled = !show || !data.reading;
  exportButton.disabled = !saved.length;
  hold.setAttribute("aria-pressed", String(Boolean(controls.hold)));
  relative.setAttribute("aria-pressed", String(Boolean(controls.rel)));
  reference.hidden = !data.reference;
  reference.textContent = data.reference ? t("reference", { value: data.reference.display }) : "";
  if (!edited && controls.function && [...functionSelect.options].some(option => option.value === controls.function)) {
    functionSelect.value = controls.function;
    rangeSelect.value = [...rangeSelect.options].some(option => option.value === controls.range)
      ? controls.range : "auto";
  }
}

async function command(payload) {
  if (busy) return false;
  busy = true;
  updateControls(lastState, lastState.show);
  setFeedback("sending");
  try {
    const response = await fetch("/api/control", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-TMP610S-Control": "1" },
      body: JSON.stringify(payload)
    });
    const result = await response.json();
    if (!response.ok) {
      const known = Object.hasOwn(translations.en.errors, result.code ?? "");
      setFeedback(known ? "errors." + result.code : "failed");
      return false;
    }
    setFeedback(lastState.status === "demo" ? "demoAck" : "meterAck");
    return true;
  } catch {
    setFeedback("failed");
    return false;
  } finally {
    busy = false;
    updateControls(lastState, lastState.show);
  }
}

form.addEventListener("change", () => { edited = true; });
form.addEventListener("submit", async event => {
  event.preventDefault();
  if (await command({ action: "mode", function: functionSelect.value, range: rangeSelect.value })) edited = false;
});
hold.addEventListener("click", () => command({ action: "hold", enabled: !lastState.controls?.hold }));
relative.addEventListener("click", () => command({ action: "rel", enabled: !lastState.controls?.rel }));
save.addEventListener("click", () => {
  if (!lastState.show) return;
  const { reading, controls } = lastState;
  const timestamp = new Date().toISOString();
  saved.push([timestamp, reading.function, reading.value, reading.unit, reading.overload, Boolean(controls?.rel)]);
  const entry = document.createElement("li");
  entry.dataset.timestamp = timestamp;
  entry.dataset.display = reading.display;
  formatSaved(entry);
  savedList.prepend(entry);
  exportButton.disabled = false;
});
exportButton.addEventListener("click", () => {
  const csv = [["timestamp_utc", "function", "value", "unit", "overload", "relative"], ...saved]
    .map(row => row.map(value => '"' + String(value ?? "").replaceAll('"', '""') + '"').join(",")).join("\r\n");
  const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = "tmp610s-readings.csv";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});
function formatSaved(entry) {
  entry.textContent = new Date(entry.dataset.timestamp).toLocaleTimeString(locale) + " · " + entry.dataset.display;
}

for (const [code, catalog] of Object.entries(translations)) {
  language.add(new Option(catalog.name, code));
}
for (const code of Object.keys(translations.en.modes)) functionSelect.add(new Option("", code));
language.addEventListener("change", () => {
  const url = new URL(location.href);
  url.searchParams.delete("lang");
  history.replaceState(null, "", url);
  try { localStorage.setItem(storageKey, language.value); } catch { /* Optional preference storage. */ }
  setLocale(language.value);
});
window.addEventListener("storage", event => {
  if (event.key === storageKey && !new URLSearchParams(location.search).has("lang")) {
    setLocale(event.newValue);
  }
});
setLocale(supported(requestedLanguage) ? requestedLanguage : storedLocale());
refresh();
