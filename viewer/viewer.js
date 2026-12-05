const statusLabel = document.getElementById("status");
const value = document.getElementById("value");
const unit = document.getElementById("unit");
const mode = document.getElementById("function");
const range = document.getElementById("range");
const canvas = document.getElementById("chart");
const labels = {
  connecting: "Łączenie…", disconnected: "Szukam miernika…", waiting: "Czekam na pomiar",
  hold: "HOLD · ostatni pomiar", live: "Na żywo", demo: "Demo · dane symulowane",
  offline: "Serwer niedostępny"
};
const functions = {
  "DC voltage": "Napięcie DC", "AC voltage": "Napięcie AC", "AC+DC voltage": "Napięcie AC+DC",
  "DC current": "Prąd DC", "AC current": "Prąd AC", "AC+DC current": "Prąd AC+DC",
  resistance: "Rezystancja", "online resistance": "Rezystancja w obwodzie",
  capacitance: "Pojemność", diode: "Dioda", continuity: "Ciągłość",
  frequency: "Częstotliwość", temperature: "Temperatura"
};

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
    ctx.strokeStyle = "#2a3848";
    ctx.beginPath();
    ctx.moveTo(left, y);
    ctx.lineTo(right, y);
    ctx.stroke();
    if (readings.length) {
      ctx.fillStyle = "#9cadbf";
      ctx.fillText(Number((max - (max - min) * i / 4).toPrecision(5)), left - 8, y);
    }
  }
  ctx.fillStyle = "#9cadbf";
  ctx.textAlign = "left";
  if (readings.length) ctx.fillText(measurementUnit, left + 6, 6);
  else ctx.fillText("Brak próbek", left + 6, height / 2);
  ctx.strokeStyle = ctx.fillStyle = "#6ef1c2";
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

function render(data) {
  const reading = data.reading;
  const show = reading && ["live", "demo", "hold"].includes(data.status);
  statusLabel.textContent = labels[data.status];
  statusLabel.dataset.state = data.status;
  value.textContent = show ? reading.display.slice(0, -reading.unit.length).trim() : "—";
  unit.textContent = show ? reading.unit : "";
  mode.textContent = show ? functions[reading.function] || reading.function : "Multimetr";
  range.textContent = show ? "Zakres " + reading.range : "";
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
refresh();
