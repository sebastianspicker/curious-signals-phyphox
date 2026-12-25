// Example data for the seven Arduino experiments. scripts/build_catalog.py --check compares
// modes, files and channel counts with protocol/contract.json, and scales with its own table.
// pens mirror each experiment's phyphox colours (yellow → ochre, white → ink on paper).
// wire.scale is what phyphox multiplies the transmitted value by to get the shown unit;
// wire.integer marks channels the firmware sends as whole counts (analogRead, APDS.readColor).
const modes = [
  { id: 1, experiment: "accelerometer_plot_v1-2.phyphox", unit: "m/s²", series: ["x", "y", "z", "magnitude"], pens: ["green", "blue", "ochre", "ink"], wire: { unit: "g", scale: 9.80665 }, base: [0.2, -0.1, 9.72], amp: [0.7, 0.45, 0.3] },
  { id: 2, experiment: "gyroscope_plot_v1-2.phyphox", unit: "rad/s", series: ["x", "y", "z", "magnitude"], pens: ["green", "blue", "ochre", "ink"], wire: { unit: "°/s", scale: 1.14688 * Math.PI / 180 }, base: [0.01, -0.02, 0.04], amp: [0.12, 0.08, 0.14] },
  { id: 3, experiment: "magnetometer_plot_v1-2.phyphox", unit: "µT", series: ["x", "y", "z", "magnitude"], pens: ["green", "blue", "ochre", "ink"], wire: { scale: 1.14688 }, base: [21.4, -8.2, 42.6], amp: [4.2, 3.3, 5.1] },
  { id: 4, experiment: "pressure_plot_v1-2.phyphox", unit: "hPa", series: ["pressure"], pens: ["orange"], wire: { unit: "kPa", scale: 10 }, base: [1013.2], amp: [0.8] },
  { id: 5, experiment: "temperature_plot_v1-2.phyphox", units: ["°C", "%"], series: ["temperature", "humidity"], pens: ["orange", "blue"], wire: { scale: 1 }, base: [22.6, 46.8], amp: [0.55, 2.4] },
  { id: 6, experiment: "light_plot_v1-2.phyphox", unit: "a.u.", series: ["ambient", "red", "green", "blue"], pens: ["ink", "red", "green", "blue"], wire: { scale: 1, integer: true }, base: [640, 225, 310, 180], amp: [85, 42, 58, 36] },
  { id: 9, experiment: "analog_input_plot_v1-2.phyphox", unit: "mV", series: ["A0", "A1", "A2"], pens: ["green", "blue", "ochre"], wire: { unit: "ADC", scale: 3300 / 1023, integer: true }, base: [1245, 1974, 736], amp: [239, 148, 200] },
];

const pointCount = 121;
const axisSteps = 4;

function fixtureValue(mode, seriesIndex, pointIndex) {
  const phase = seriesIndex * 0.87 + mode.id * 0.19;
  const wave = Math.sin(pointIndex * (0.09 + seriesIndex * 0.013) + phase);
  const detail = Math.sin(pointIndex * 0.31 + phase * 1.7) * 0.2;
  const drift = Math.cos(pointIndex * 0.035 + mode.id) * 0.28;
  return mode.base.at(seriesIndex) + mode.amp.at(seriesIndex) * (wave * 0.52 + detail + drift);
}

function modeUnit(mode, index) { return mode.units ? mode.units.at(index) : mode.unit; }
function wireUnit(mode, index) { return mode.wire.unit ?? modeUnit(mode, index); }
function precisionFor(mode) { return mode.id === 6 || mode.id === 9 ? 0 : mode.id === 4 ? 1 : 2; }

// Only values the board can send: whole counts, and the magnitude computed from the components.
function boardSeries(mode) {
  const series = mode.base.map((_, seriesIndex) => Array.from({ length: pointCount }, (__, pointIndex) => {
    const value = fixtureValue(mode, seriesIndex, pointIndex);
    return mode.wire.integer ? Math.round(value / mode.wire.scale) * mode.wire.scale : value;
  }));
  if (mode.series.at(-1) === "magnitude") series.push(series[0].map((x, i) => Math.hypot(x, series[1][i], series[2][i])));
  return Object.freeze(series.map((values) => Object.freeze(values)));
}

// The smallest axis of four equal steps of 1, 2, 2.5 or 5 times a power of ten that holds all values.
function niceAxis(values) {
  const min = Math.min(...values);
  const max = Math.max(...values);
  for (let power = Math.floor(Math.log10((max - min) / axisSteps)); ; power += 1) {
    for (const factor of [1, 2, 2.5, 5]) {
      const step = factor * 10 ** power;
      const start = Math.floor(min / step) * step;
      if (start + axisSteps * step >= max) {
        return Object.freeze({ min: start, max: start + axisSteps * step, step, digits: Math.max(0, (factor === 2.5 ? 1 : 0) - power) });
      }
    }
  }
}

// Example data and their axes are calculated once, independent of playback.
const fixtures = new Map(modes.map((mode) => {
  const series = boardSeries(mode);
  const shared = niceAxis(series.flat());
  return [mode.id, Object.freeze({ series, axes: Object.freeze(series.map((values) => (mode.units ? niceAxis(values) : shared))) })];
}));
