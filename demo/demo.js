// Example chart, playback and byte frame for the seven Arduino experiments.
// app.js chooses the mode; text comes from i18n.js.
const SVG_NAMESPACE = "http://www.w3.org/2000/svg";
const FIXTURE_SECONDS_PER_POINT = 0.2;
const FRAME_FIELDS = 5;
const DASHES = ["", "11 5", "3 5", "14 4 3 4"];

const state = { modeId: 5, visiblePoints: pointCount, running: false, timer: null, status: "stReady" };
const readouts = document.querySelector("#readouts");
const chart = document.querySelector("#chart");
const toggleButton = document.querySelector("#toggle-stream");
const resetButton = document.querySelector("#reset-fixture");
const streamStatus = document.querySelector("#stream-status");
const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

function createElement(tagName, attributes = {}, content) {
  const element = document.createElement(tagName);
  for (const [name, value] of Object.entries(attributes)) element.setAttribute(name, value);
  if (content !== undefined) element.textContent = content;
  return element;
}

function createSvgElement(tagName, attributes = {}, content) {
  const element = document.createElementNS(SVG_NAMESPACE, tagName);
  for (const [name, value] of Object.entries(attributes)) element.setAttribute(name, value);
  if (content !== undefined) element.textContent = content;
  return element;
}

function currentMode() { return modes.find((item) => item.id === state.modeId); }
function penColor(mode, seriesIndex) { return `var(--pen-${mode.pens.at(seriesIndex)})`; }
function seriesName(mode, seriesIndex) { return copy[lang].modes[mode.id]?.series?.at(seriesIndex) ?? mode.series.at(seriesIndex); }
function modeTitle(mode) { const entry = catalog.find((item) => item.mode === mode.id); return entry.title[lang] ?? entry.title.en; }
function fixtureSeconds(points) { return number((points - 1) * FIXTURE_SECONDS_PER_POINT, 1); }
// Series differ by dash pattern as well as colour. Set through the style object, so a
// Content-Security-Policy without 'unsafe-inline' does not remove the traces.
function paintStroke(element, mode, seriesIndex) {
  element.style.stroke = penColor(mode, seriesIndex);
  element.style.strokeDasharray = DASHES[seriesIndex] || "none";
  return element;
}

function filled(element, color) {
  element.style.fill = color;
  return element;
}

function swatch(mode, seriesIndex) {
  const svg = createSvgElement("svg", { viewBox: "0 0 34 6", class: "swatch", "aria-hidden": "true" });
  svg.append(paintStroke(createSvgElement("line", { x1: 0, x2: 34, y1: 3, y2: 3 }), mode, seriesIndex));
  return svg;
}

function renderReadouts(mode) {
  const index = Math.max(0, state.visiblePoints - 1);
  const items = mode.series.map((_, seriesIndex) => {
    const value = number(fixtures.get(mode.id).series.at(seriesIndex).at(index), precisionFor(mode));
    const item = createElement("div", { class: "readout" });
    const label = createElement("span", { class: "readout-label", id: `readout-label-${seriesIndex}` });
    label.append(swatch(mode, seriesIndex), document.createTextNode(seriesName(mode, seriesIndex)));
    const output = createElement("output", { "aria-live": "off", "aria-labelledby": `readout-label-${seriesIndex}` }, value);
    output.append(createElement("span", { class: "unit" }, `\u00a0${modeUnit(mode, seriesIndex)}`));
    item.append(label, output);
    return item;
  });
  readouts.replaceChildren(...items);
  document.querySelector("#readout-time").textContent = t("readoutTime", { t: fixtureSeconds(state.visiblePoints) });
}

function seriesRange(mode, seriesIndex) {
  const values = fixtures.get(mode.id).series.at(seriesIndex);
  const shown = (value) => number(value, precisionFor(mode));
  return `${seriesName(mode, seriesIndex)} ${shown(Math.min(...values))} – ${shown(Math.max(...values))} ${modeUnit(mode, seriesIndex)}`;
}

function chartSize() {
  // Draw in real pixels so axis text stays legible on a phone instead of shrinking with a fixed viewBox.
  const box = chart.getBoundingClientRect();
  return { width: Math.round(box.width) || 720, height: Math.round(box.height) || 280 };
}

function renderChart(mode) {
  const { width, height } = chartSize();
  const dualAxis = mode.id === 5;
  const margin = { left: 52, right: dualAxis ? 48 : 16, top: 24, bottom: 28 };
  const plotWidth = width - margin.left - margin.right;
  const plotHeight = height - margin.top - margin.bottom;
  const axes = fixtures.get(mode.id).axes;
  chart.setAttribute("viewBox", `0 0 ${width} ${height}`);

  const grid = [];
  const labels = [];
  for (let i = 0; i <= 6; i += 1) {
    const x = margin.left + (plotWidth * i) / 6;
    grid.push(createSvgElement("line", { class: "grid-line", x1: x, y1: margin.top, x2: x, y2: height - margin.bottom }));
    labels.push(createSvgElement("text", { class: "axis-label", x, y: height - 8, "text-anchor": "middle" }, `${number((FIXTURE_SECONDS_PER_POINT * (pointCount - 1) * i) / 6, 0)}${i === 6 ? "\u00a0s" : ""}`));
  }
  for (let i = 0; i <= 4; i += 1) {
    const y = margin.top + (plotHeight * i) / 4;
    grid.push(createSvgElement("line", { class: "grid-line", x1: margin.left, y1: y, x2: width - margin.right, y2: y }));
    const tick = (axis) => number(axis.max - axis.step * i, axis.digits);
    const left = createSvgElement("text", { class: "axis-label", x: margin.left - 8, y: y + 4, "text-anchor": "end" }, tick(axes.at(0)));
    labels.push(dualAxis ? filled(left, penColor(mode, 0)) : left);
    if (dualAxis) labels.push(filled(createSvgElement("text", { class: "axis-label", x: width - margin.right + 8, y: y + 4, "text-anchor": "start" }, tick(axes.at(1))), penColor(mode, 1)));
  }
  const leftUnit = createSvgElement("text", { class: "axis-label", x: 0, y: 13 }, modeUnit(mode, 0));
  labels.push(dualAxis ? filled(leftUnit, penColor(mode, 0)) : leftUnit);
  if (dualAxis) labels.push(filled(createSvgElement("text", { class: "axis-label", x: width, y: 13, "text-anchor": "end" }, modeUnit(mode, 1)), penColor(mode, 1)));

  const heads = [];
  const lines = mode.series.map((_, seriesIndex) => {
    const axis = axes.at(seriesIndex);
    const coordinates = Array.from({ length: state.visiblePoints }, (__, pointIndex) => {
      const x = margin.left + (plotWidth * pointIndex) / (pointCount - 1);
      const value = fixtures.get(mode.id).series.at(seriesIndex).at(pointIndex);
      return [x, margin.top + plotHeight - ((value - axis.min) / (axis.max - axis.min)) * plotHeight];
    });
    const [headX, headY] = coordinates.at(-1);
    heads.push(filled(createSvgElement("circle", { cx: headX.toFixed(2), cy: headY.toFixed(2), r: 4.5 }), penColor(mode, seriesIndex)));
    return paintStroke(createSvgElement("polyline", {
      class: "series-line", points: coordinates.map(([x, y]) => `${x.toFixed(2)},${y.toFixed(2)}`).join(" "),
    }), mode, seriesIndex);
  });

  document.querySelector("#chart-grid").replaceChildren(...grid);
  document.querySelector("#chart-watermark").replaceChildren(createSvgElement("text", { class: "watermark", x: width / 2, y: 13, "text-anchor": "middle" }, t("watermark")));
  document.querySelector("#chart-lines").replaceChildren(...lines);
  document.querySelector("#chart-pens").replaceChildren(...heads);
  document.querySelector("#chart-labels").replaceChildren(...labels);
  document.querySelector("#chart-title").textContent = t("chartTitle", { name: modeTitle(mode) });
  document.querySelector("#chart-description").textContent = t("chartDesc", { series: mode.series.map((_, i) => seriesRange(mode, i)).join("; ") });
}

function wireValue(mode, shown) {
  const sent = shown / mode.wire.scale;
  return mode.wire.integer ? Math.round(sent) : sent;
}

function renderFrame(mode) {
  // Encode the current sample exactly as the firmware lays out a notification.
  const index = Math.max(0, state.visiblePoints - 1);
  const frame = new DataView(new ArrayBuffer(FRAME_FIELDS * 4));
  const fields = [{ meaning: t("deviceTime"), unit: "s", value: index * FIXTURE_SECONDS_PER_POINT, precision: 2 }];
  for (let slot = 0; slot < FRAME_FIELDS - 1; slot += 1) {
    fields.push(slot < mode.series.length ? {
      meaning: seriesName(mode, slot),
      unit: wireUnit(mode, slot),
      value: wireValue(mode, fixtures.get(mode.id).series.at(slot).at(index)),
      precision: mode.wire.integer ? 0 : precisionFor(mode) + (mode.wire.scale === 1 ? 0 : 1),
    } : { meaning: t("unused"), value: Number.NaN });
  }
  const items = fields.map((field, fieldIndex) => {
    const offset = fieldIndex * 4;
    frame.setFloat32(offset, field.value, true);
    const decoded = frame.getFloat32(offset, true);
    const item = createElement("li", Number.isNaN(decoded) ? { "data-empty": "" } : {});
    const bytes = createElement("code", { class: "bytes" });
    for (let byte = 0; byte < 4; byte += 1) bytes.append(createElement("span", {}, frame.getUint8(offset + byte).toString(16).padStart(2, "0")));
    item.append(
      createElement("strong", {}, t("channel", { n: fieldIndex + 1 })),
      createElement("span", { class: "byte-range" }, t("bytes", { a: offset, b: offset + 3 })),
      bytes,
      createElement("span", { class: "frame-value" }, Number.isNaN(decoded) ? "NaN" : `${number(decoded, field.precision)}\u00a0${field.unit}`),
      createElement("span", { class: "frame-meaning" }, field.meaning),
    );
    return item;
  });
  document.querySelector("#frame-fields").replaceChildren(...items);
  document.querySelector("#frame-summary").textContent = t("techNow", { name: modeTitle(mode), mode: mode.id, n: index + 1, total: pointCount });
}

function renderWorkspace() {
  const mode = currentMode();
  renderReadouts(mode);
  renderChart(mode);
  renderFrame(mode);
  toggleButton.textContent = t(state.running ? "pause" : "start");
  if (streamStatus.textContent !== t(state.status)) streamStatus.textContent = t(state.status);
}

function stopStream(status) {
  window.clearInterval(state.timer);
  state.timer = null;
  state.running = false;
  state.status = status;
  renderWorkspace();
}

function showMode(modeId) {
  state.modeId = modeId;
  state.visiblePoints = pointCount;
  stopStream("stReady");
}

function startStream() {
  if (reducedMotion.matches) {
    state.visiblePoints = pointCount;
    stopStream("stReduced");
    return;
  }
  if (state.visiblePoints >= pointCount) state.visiblePoints = 1;
  state.running = true;
  state.status = "stRunning";
  renderWorkspace();
  state.timer = window.setInterval(() => {
    state.visiblePoints += 1;
    if (state.visiblePoints >= pointCount) stopStream("stDone");
    else renderWorkspace();
  }, 90);
}

toggleButton.addEventListener("click", () => (state.running ? stopStream("stPaused") : startStream()));
resetButton.addEventListener("click", () => { state.visiblePoints = pointCount; stopStream("stReady"); });
reducedMotion.addEventListener("change", () => {
  if (reducedMotion.matches && state.running) { state.visiblePoints = pointCount; stopStream("stReduced"); }
});

let chartWidth = 0;
new ResizeObserver(([entry]) => {
  const width = Math.round(entry.contentRect.width);
  if (width === chartWidth) return;
  chartWidth = width; // 0 while hidden, so the chart is drawn again when it is shown.
  if (width) renderChart(currentMode());
}).observe(chart);
