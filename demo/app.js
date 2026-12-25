// Finder: filters, list, detail panel, language. State lives in the address (#e=…&t=…&h=…&q=…&l=…),
// so a teacher can share a filtered list or one experiment. Works from file://.
const RAW = "raw.githubusercontent.com/sebastianspicker/curious-signals-phyphox/main/experiments/";
const BLOB = "https://github.com/sebastianspicker/curious-signals-phyphox/blob/main/experiments/";
const TOPICS = Object.keys(copy.en.topic);
const DEVICES = Object.keys(copy.en.device);
const PHONE_SENSOR = { transitmethode: "light", albedo: "light", missiontomars: "pressure", "static-friction": "accelerometer", "magnetic-current": "magnetic", "audio-magnetic": "sound" };
const byId = (id) => document.getElementById(id);
const view = { id: "temperature_plot_v1-2", device: null, opened: false, topics: new Set(), have: new Set(), query: "" };
let draftsOpen = false;

const titleOf = (entry) => entry.title[lang] ?? entry.title.en;
const textLang = (entry) => (entry.title[lang] ? lang : "en");
const fold = (text) => text.toLocaleLowerCase(lang).normalize("NFD").replace(/\p{M}/gu, "");

function matches(entry) {
  if (view.topics.size && !entry.topics.some((topic) => view.topics.has(topic))) return false;
  if (view.have.size && !entry.setups.some((setup) => setup.every((device) => view.have.has(device)))) return false;
  if (!view.query.trim()) return true;
  const text = fold([titleOf(entry), entry.title.en, entry.description[lang] ?? "", entry.description.en, entry.id, ...entry.topics.map((topic) => t("topic")[topic]), ...entry.equipment.map((device) => t("device")[device])].join(" "));
  return fold(view.query).trim().split(/\s+/).every((word) => text.includes(word));
}

function tile(entry, size) {
  const box = createElement("span", { class: "tile", "data-collection": entry.collection });
  box.append(createElement("img", { src: `icons/${entry.icon}`, alt: "", width: size, height: size }));
  return box;
}

function deviceLine(entry) {
  const name = (device) => {
    if (device === "phone") return t("phoneNeed")[PHONE_SENSOR[entry.id]];
    if (device === "lab") return t("labNeed")[entry.id];
    const count = entry.quantity?.[device] ? `${entry.quantity[device]} × ` : "";
    const solar = entry.id === "transitmethode" && device === "multimeter" ? ` ${t("solar")}` : "";
    return count + (t("deviceInline")[device] ?? t("device")[device]) + solar;
  };
  const text = entry.setups.map((setup) => setup.map(name).join(` ${t("and")} `)).join(t("or"));
  return text.charAt(0).toLocaleUpperCase(lang) + text.slice(1);
}

function renderOptions(container, keys, labels, chosen, name) {
  container.replaceChildren(...keys.map((key) => {
    const label = createElement("label", { class: "option" });
    const input = createElement("input", { type: "checkbox", name, value: key });
    input.checked = chosen.has(key);
    label.append(input, createElement("span", {}, labels[key]));
    return label;
  }));
}

function renderList() {
  const found = catalog.filter(matches);
  const filtered = view.topics.size > 0 || view.have.size > 0 || view.query.trim() !== "";
  const groups = ["core", "astronomy", "drafts"].map((collection) => {
    const entries = found.filter((entry) => entry.collection === collection);
    if (!entries.length) return null;
    const list = createElement("ul", { class: "entries" });
    for (const entry of entries) {
      const link = createElement("a", { class: "entry", href: address({ id: entry.id }), "data-id": entry.id, "data-collection": collection });
      if (entry.id === view.id) link.setAttribute("aria-current", "true");
      const words = createElement("span", { class: "entry-text" });
      words.append(createElement("span", { class: "entry-title", lang: textLang(entry) }, titleOf(entry)), createElement("span", { class: "entry-need" }, deviceLine(entry)));
      link.append(tile(entry, 48), words);
      const item = createElement("li");
      item.append(link);
      list.append(item);
    }
    const heading = createElement("h2", { class: "group-title" });
    heading.append(createElement("span", {}, t("groups")[collection]), createElement("span", { class: "group-count" }, t("count")(entries.length)));
    if (collection !== "drafts") {
      const section = createElement("section", { class: "group" });
      section.append(heading, list);
      return section;
    }
    const details = createElement("details", { class: "group drafts" });
    details.open = draftsOpen || filtered || entries.some((entry) => entry.id === view.id);
    const summary = createElement("summary");
    summary.append(heading, createElement("span", { class: "drafts-note" }, t("draftsNote")));
    details.append(summary, list);
    summary.addEventListener("click", () => { draftsOpen = !details.open; });
    return details;
  });
  byId("list").replaceChildren(...groups.filter(Boolean));
  byId("count").textContent = filtered ? t("count")(found.length) : t("countAll")(catalog.length);
  byId("none").hidden = found.length > 0;
  byId("detail").hidden = found.length === 0 && !view.opened; // On a phone the open experiment is the whole page.
  byId("reset").hidden = !filtered;
}

function drawQr(container, text, label) {
  const matrix = qrMatrix(text);
  const size = matrix.length + 8; // four modules of quiet zone on every side
  const path = matrix.flatMap((row, y) => row.map((dark, x) => (dark ? `M${x + 4} ${y + 4}h1v1h-1z` : ""))).join("");
  const svg = createSvgElement("svg", { viewBox: `0 0 ${size} ${size}`, role: "img", "aria-label": label, "shape-rendering": "crispEdges" });
  svg.append(createSvgElement("rect", { width: size, height: size, fill: "#fff" }), createSvgElement("path", { d: path, fill: "#000" }));
  container.replaceChildren(svg);
}

function needItems(entry) {
  const items = [deviceLine(entry)];
  const extra = t("extraNeed")[entry.id];
  if (extra) items.push(extra.charAt(0).toLocaleUpperCase(lang) + extra.slice(1));
  if (PHONE_SENSOR[entry.id] === "light") items.push(t("note").phoneLight);
  if (PHONE_SENSOR[entry.id] === "pressure") items.push(t("note").phonePressure);
  if (entry.equipment.includes("nano")) items.push(t("note").nano);
  if (entry.equipment.includes("sensortag-cc2650")) items.push(t("note").cc2650);
  if (entry.equipment.includes("sensortag-cc2541")) items.push(t("note").cc2541);
  if (entry.equipment.includes("multimeter")) items.push(t("note").multimeter);
  if (entry.equipment.includes("mouse")) items.push(t("note").mouse);
  return items;
}

// phyphox records only when every Bluetooth device named in a file is connected, so experiments
// that work with several sensors have one file per sensor.
function chosenFile(entry) {
  if (!entry.files) return entry.file;
  const devices = Object.keys(entry.files);
  const device = devices.includes(view.device) ? view.device : devices.find((key) => view.have.has(key)) ?? devices[0];
  view.device = device;
  return entry.files[device];
}

function renderTransfer(entry) {
  const file = chosenFile(entry);
  const description = entry.fileDescriptions?.[view.device] ?? entry.description;
  byId("detail-description").textContent = description[lang] ?? description.en;
  byId("detail-description").lang = textLang(entry);
  byId("source-choice").hidden = !entry.files;
  byId("source-options").replaceChildren(...Object.keys(entry.files ?? {}).map((device) => {
    const label = createElement("label", { class: "source" });
    const input = createElement("input", { type: "radio", name: "source", value: device });
    input.checked = device === view.device;
    label.append(input, createElement("span", {}, device === "phone" ? t("phoneShort") : t("device")[device]));
    return label;
  }));
  byId("open-app").href = `phyphox://${RAW}${file}`;
  byId("on-github").href = BLOB + file;
  drawQr(byId("qr"), `phyphox://${RAW}${file}`, t("qrLabel")(titleOf(entry)));
}

function renderDetail() {
  const entry = catalog.find((item) => item.id === view.id);
  const title = titleOf(entry);
  const box = tile(entry, 72);
  box.id = "detail-tile";
  byId("detail-tile").replaceWith(box);
  byId("detail").dataset.collection = entry.collection;
  byId("detail-title").textContent = title;
  byId("detail-title").lang = textLang(entry);
  byId("detail-collection").textContent = `${entry.collection === "drafts" ? t("draftBadge") : t("groups")[entry.collection]}${t("colon")}${entry.topics.map((topic) => t("topic")[topic]).join(", ")}`;
  const note = byId("detail-note");
  note.hidden = entry.collection !== "drafts" && entry.id !== "owon_digital_multimeter-debug";
  if (entry.collection === "drafts") note.replaceChildren(createElement("strong", {}, t("draftTitle")), ` ${t("draftBody")}`);
  else note.textContent = t("helperBody");
  byId("need-list").replaceChildren(...needItems(entry).map((text) => createElement("li", {}, text)));
  renderTransfer(entry);
  byId("preview").hidden = !entry.mode;
  byId("no-preview").hidden = Boolean(entry.mode);
  if (entry.mode && entry.mode !== state.modeId) showMode(entry.mode); // A filter or language change keeps the example running.
  else if (entry.mode) renderWorkspace();
  else if (state.running) stopStream("stPaused");
}

function renderText() {
  document.documentElement.lang = lang;
  document.title = t("docTitle");
  const read = (key) => key.split(".").reduce((value, part) => value[part], copy[lang]);
  for (const element of document.querySelectorAll("[data-t]")) element.textContent = read(element.dataset.t);
  for (const element of document.querySelectorAll("[data-t-html]")) element.innerHTML = read(element.dataset.tHtml); // own copy only, never file content
  for (const element of document.querySelectorAll("[data-t-label]")) element.setAttribute("aria-label", read(element.dataset.tLabel));
  for (const button of document.querySelectorAll("[data-lang]")) button.setAttribute("aria-pressed", button.dataset.lang === lang);
  byId("search").placeholder = t("searchHint");
  byId("steps").innerHTML = t("steps").map(([head, body]) => `<li><h3>${head}</h3><p>${body}</p></li>`).join("");
  byId("checks").replaceChildren(...t("checks").map((text) => createElement("li", {}, text)));
  renderOptions(byId("topic-options"), TOPICS, t("topic"), view.topics, "topic");
  renderOptions(byId("equipment-options"), DEVICES, t("device"), view.have, "have");
}

function address({ id = view.id } = {}) {
  const parts = new URLSearchParams();
  if (id) parts.set("e", id);
  if (view.topics.size) parts.set("t", [...view.topics].join(","));
  if (view.have.size) parts.set("h", [...view.have].join(","));
  if (view.query.trim()) parts.set("q", view.query.trim());
  parts.set("l", lang);
  return `#${parts}`;
}

function renderFolds() {
  for (const button of document.querySelectorAll(".fold")) {
    const chosen = button.getAttribute("aria-controls") === "topic-options" ? view.topics.size : view.have.size;
    button.textContent = t(button.dataset.t) + (chosen ? ` (${chosen})` : "");
  }
}

function render() { renderText(); renderFolds(); renderList(); renderDetail(); renderWorkspace(); document.body.dataset.view = view.opened ? "detail" : "list"; }

function readAddress() {
  const parts = new URLSearchParams(location.hash.slice(1));
  if (Object.hasOwn(copy, parts.get("l") ?? "")) lang = parts.get("l");
  const wanted = catalog.find((entry) => entry.id === parts.get("e"));
  if (wanted && wanted.id !== view.id) { view.id = wanted.id; view.device = null; }
  view.opened = Boolean(wanted) && parts.get("v") !== "list";
  if ((parts.get("h") ?? "") !== [...view.have].join(",")) view.device = null;
  view.topics = new Set((parts.get("t") ?? "").split(",").filter((key) => TOPICS.includes(key)));
  view.have = new Set((parts.get("h") ?? "").split(",").filter((key) => DEVICES.includes(key)));
  view.query = parts.get("q") ?? "";
  byId("search").value = view.query;
}

function filtersChanged() {
  // Never leave an experiment on show that the filters rule out.
  const found = catalog.filter(matches);
  if (found.length && !found.some((entry) => entry.id === view.id)) { view.id = found[0].id; }
  view.device = null; // Offer the file for the equipment that is ticked now.
  renderDetail();
  history.replaceState(null, "", `${address()}&v=list`);
  view.opened = false;
  renderFolds();
  renderList();
}

byId("filters").addEventListener("submit", (event) => event.preventDefault());
byId("filters").addEventListener("change", (event) => {
  const chosen = event.target.name === "topic" ? view.topics : view.have;
  if (event.target.checked) chosen.add(event.target.value); else chosen.delete(event.target.value);
  filtersChanged();
});
byId("filters").addEventListener("click", (event) => {
  if (event.target.matches(".fold")) event.target.setAttribute("aria-expanded", event.target.getAttribute("aria-expanded") !== "true");
});
byId("search").addEventListener("input", (event) => { view.query = event.target.value; filtersChanged(); });
byId("reset").addEventListener("click", () => {
  view.topics.clear(); view.have.clear(); view.query = "";
  byId("search").value = "";
  for (const input of byId("filters").querySelectorAll("input")) input.checked = false;
  filtersChanged();
  byId("search").focus();
});
document.querySelector(".langs").addEventListener("click", (event) => {
  const button = event.target.closest("[data-lang]");
  if (!button) return;
  lang = button.dataset.lang;
  history.replaceState(null, "", address() + (view.opened ? "" : "&v=list"));
  render();
});

function openExperiment() {
  readAddress();
  render();
  scrollTo({ top: byId("detail").offsetTop - 16 < scrollY || narrow.matches ? byId("detail").offsetTop - 16 : scrollY });
  byId("detail-title").focus({ preventScroll: true });
}
const narrow = window.matchMedia("(max-width: 899px)");
byId("list").addEventListener("click", (event) => {
  const link = event.target.closest(".entry");
  if (!link || event.metaKey || event.ctrlKey || event.shiftKey) return;
  event.preventDefault();
  history.pushState(null, "", link.getAttribute("href"));
  openExperiment();
});
// Section links keep the filters, the experiment and the language in the address.
for (const link of document.querySelectorAll(".skip, .brand, .sections a")) {
  link.addEventListener("click", (event) => {
    event.preventDefault();
    const target = document.querySelector(link.getAttribute("href"));
    if (target.id === "find" && view.opened) {
      history.pushState(null, "", `${address()}&v=list`);
      view.opened = false;
      document.body.dataset.view = "list";
    }
    target.focus({ preventScroll: true });
    target.scrollIntoView();
  });
}
byId("source-options").addEventListener("change", (event) => {
  view.device = event.target.value;
  renderTransfer(catalog.find((entry) => entry.id === view.id));
  byId("source-options").querySelector("input:checked").focus();
});
byId("back").addEventListener("click", (event) => {
  event.preventDefault();
  history.pushState(null, "", `${address()}&v=list`);
  view.opened = false;
  document.body.dataset.view = "list";
  const link = byId("list").querySelector(`[data-id="${CSS.escape(view.id)}"]`) ?? byId("search");
  link.focus();
  link.scrollIntoView({ block: "center" });
});
window.addEventListener("popstate", () => {
  readAddress();
  render();
});
byId("qr-large").addEventListener("click", () => {
  const entry = catalog.find((item) => item.id === view.id);
  byId("qr-dialog-title").textContent = titleOf(entry);
  drawQr(byId("qr-big"), `phyphox://${RAW}${chosenFile(entry)}`, t("qrLabel")(titleOf(entry)));
  byId("qr-dialog").showModal();
});

// The detail panel stays in view next to a long list, even when it is taller than the window.
new ResizeObserver(([entry]) => byId("detail").style.setProperty("--detail-height", `${entry.contentRect.height}px`)).observe(byId("detail"));

lang = ["en", "de", "fr"].find((code) => navigator.language.toLowerCase().startsWith(code)) ?? "en";
readAddress();
render();
if (!location.hash) history.replaceState(null, "", `${address()}&v=list`);
