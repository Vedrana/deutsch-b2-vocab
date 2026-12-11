"use strict";

const STORE = "vocab-progress";
const SETTINGS = "vocab-settings";
const $ = (id) => document.getElementById(id);

let cards = [];
let progress = JSON.parse(localStorage.getItem(STORE) || "{}");
let settings = JSON.parse(localStorage.getItem(SETTINGS) || "{}");
let current = null;
let fields = [];

const cardKey = (c) => `${c.art || ""} ${c.de}`.trim();
// A card is "wrong" until it is answered correctly; older saved data has no flag, so fall back to its miss count.
const isWrong = (p) => !!p && (p.wrong ?? p.miss > 0);
const save = () => localStorage.setItem(STORE, JSON.stringify(progress));
const saveSettings = () => localStorage.setItem(SETTINGS, JSON.stringify(settings));

// Fields to guess, in display order. Only fields the card has data for are shown.
function fieldsFor(c) {
  const f = [{ label: "Übersetzung (EN)", value: c.en }];
  if (c.pos === "noun") {
    if (c.art) f.push({ label: "Artikel", value: c.art });
    if (c.pl) f.push({ label: "Plural", value: c.pl });
  } else if (c.pos === "verb") {
    if (c.pr) f.push({ label: "Präsens (er/sie/es)", value: c.pr });
    if (c.pt) f.push({ label: "Präteritum", value: c.pt });
    if (c.pf) f.push({ label: "Perfekt", value: c.pf });
  }
  if (c.lm) f.push({ label: "DWDS-Definition", dwds: true });
  if (settings.hideEx) f.unshift({ label: "Beispiel", value: c.ex.join("\n"), example: true });
  return f;
}

function pool() {
  const type = $("filter").value;
  return cards.filter((c) =>
    (type === "all" || c.pos === type) &&
    (!$("missedOnly").checked || (progress[cardKey(c)]?.miss || 0) > 0));
}

// Unseen cards get weight 2; missed cards weigh more, known cards less.
function weight(c) {
  const p = progress[cardKey(c)];
  if (!p) return 2;
  return Math.min(8, Math.max(0.15, 1 + 2 * p.miss - p.ok));
}

function pick() {
  const candidates = pool().filter((c) => c !== current);
  if (!candidates.length) return pool()[0] || null;
  let r = Math.random() * candidates.reduce((s, c) => s + weight(c), 0);
  for (const c of candidates) {
    r -= weight(c);
    if (r <= 0) return c;
  }
  return candidates[candidates.length - 1];
}

function record(missed) {
  if (!current) return;
  const k = cardKey(current);
  const p = progress[k] || { miss: 0, ok: 0 };
  if (missed) p.miss++; else p.ok++;
  p.last = Date.now();
  p.wrong = !!missed;
  progress[k] = p;
  save();
}

function reveal(i) {
  const row = fields[i];
  if (!row || row.shown) return;
  row.shown = true;
  row.valueEl.textContent = "";
  row.valueEl.classList.add("shown");
  if (row.dwds) {
    showDwds(row.valueEl);
    return;
  }
  row.value.split("\n").forEach((line) => {
    const d = document.createElement("div");
    d.textContent = line;
    row.valueEl.appendChild(d);
  });
}

const dwdsUrl = (c) => `https://www.dwds.de/wb/${encodeURIComponent(c.lm)}`;

// The page is loaded by the visitor's browser straight from dwds.de; nothing is copied or stored.
function showDwds(box) {
  const link = document.createElement("a");
  link.href = dwdsUrl(current);
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  link.textContent = "Auf DWDS öffnen ↗";
  const f = document.createElement("iframe");
  f.src = dwdsUrl(current);
  f.title = `DWDS: ${current.lm}`;
  f.referrerPolicy = "no-referrer";
  box.append(link, f);
}

function render() {
  const c = current;
  $("rows").textContent = "";
  $("dwds").textContent = "";
  $("example").textContent = "";
  if (!c) {
    $("word").textContent = "Keine Karten";
    $("badge").textContent = "";
    $("num").textContent = "";
    updateStats();
    return;
  }
  $("num").textContent = String(cards.indexOf(c) + 1).padStart(4, "0");
  $("badge").textContent = { noun: "Nomen", verb: "Verb", other: "Wort" }[c.pos];
  $("word").textContent = c.de;
  if (!settings.hideEx) {
    c.ex.forEach((e) => {
      const d = document.createElement("div");
      d.textContent = e;
      $("example").appendChild(d);
    });
  }
  $("dwds").textContent = "";
  fields = fieldsFor(c).map((f, i) => {
    const row = document.createElement("div");
    row.className = f.dwds ? "row wide" : "row";
    const n = document.createElement("span");
    n.className = "n";
    n.textContent = i + 1;
    const body = document.createElement("div");
    const label = document.createElement("div");
    label.className = "label";
    label.textContent = f.label;
    const value = document.createElement("div");
    value.className = "value";
    const btn = document.createElement("button");
    btn.textContent = "Aufdecken";
    btn.onclick = () => reveal(i);
    value.appendChild(btn);
    body.append(label, value);
    row.append(n, body);
    // the DWDS article needs the full width, so it sits below both columns
    (f.dwds ? $("dwds") : $("rows")).appendChild(row);
    return { ...f, valueEl: value, shown: false };
  });
  updateStats();
  fitWord();
}

// Keep the word on a single line by shrinking the font until it fits.
function fitWord() {
  const w = $("word");
  let size = 64;
  w.style.fontSize = size + "px";
  const max = w.parentNode.clientWidth;
  while (w.scrollWidth > max && size > 20) w.style.fontSize = --size + "px";
}

const TICKS = 70;

// One tick per slice of the deck: height = share seen, orange = contains a card you missed.
function updateTicks() {
  const type = $("filter").value;
  const list = cards.filter((c) => type === "all" || c.pos === type);
  const seen = new Array(TICKS).fill(0);
  const miss = new Array(TICKS).fill(0);
  const total = new Array(TICKS).fill(0);
  list.forEach((c, i) => {
    const b = Math.floor((i * TICKS) / list.length);
    const p = progress[cardKey(c)];
    total[b]++;
    if (p) seen[b]++;
    if (isWrong(p)) miss[b]++;
  });
  const box = $("ticks");
  while (box.children.length < TICKS) box.appendChild(document.createElement("span"));
  for (let b = 0; b < TICKS; b++) {
    const t = box.children[b];
    t.style.height = 10 + Math.round((22 * seen[b]) / (total[b] || 1)) + "px";
    t.className = miss[b] ? "m" : seen[b] ? "s" : "";
    t.title = `${seen[b]} / ${total[b]} gesehen` + (miss[b] ? ` · ${miss[b]} falsch` : "");
  }
}

function updateStats() {
  const seen = cards.filter((c) => progress[cardKey(c)]).length;
  const missed = cards.filter((c) => (progress[cardKey(c)]?.miss || 0) > 0).length;
  $("stats").textContent = `${seen} / ${cards.length} gesehen · ${missed} schon mal falsch`;
  updateTicks();
}

function next(missed) {
  record(missed);
  current = pick();
  render();
}

function revealAll() {
  // the DWDS page is heavy, so it only opens on its own button
  fields.forEach((f, i) => { if (!f.dwds) reveal(i); });
}

function say(text) {
  $("msg").textContent = text;
  setTimeout(() => ($("msg").textContent = ""), 3000);
}

$("next").onclick = () => next(false);
$("missed").onclick = () => next(true);
$("reveal").onclick = revealAll;
$("filter").onchange = $("missedOnly").onchange = () => { current = null; current = pick(); render(); };
$("menuBtn").onclick = () => {
  const open = $("menu").hidden;
  $("menu").hidden = !open;
  $("menuBtn").setAttribute("aria-expanded", String(open));
};
$("hideEx").onchange = () => { settings.hideEx = $("hideEx").checked; saveSettings(); render(); };

$("export").onclick = async () => {
  try {
    await navigator.clipboard.writeText(JSON.stringify(progress));
    say("Fortschritt in die Zwischenablage kopiert");
  } catch {
    prompt("Diesen Fortschritt (JSON) kopieren:", JSON.stringify(progress));
  }
};
$("import").onclick = () => {
  const text = prompt("Fortschritt (JSON) einfügen – ersetzt den aktuellen Fortschritt:");
  if (!text) return;
  try {
    const data = JSON.parse(text);
    if (typeof data !== "object" || Array.isArray(data) || data === null) throw new Error();
    progress = data;
    save();
    updateStats();
    say("Fortschritt importiert");
  } catch {
    say("Das ist kein gültiger Fortschritt (JSON)");
  }
};
$("reset").onclick = () => {
  if (!confirm("Gesamten gespeicherten Fortschritt löschen?")) return;
  progress = {};
  save();
  updateStats();
};

document.addEventListener("keydown", (e) => {
  if (e.metaKey || e.ctrlKey || e.altKey || e.target.tagName === "SELECT") return;
  if (e.key === " ") { e.preventDefault(); revealAll(); }
  else if (e.key === "ArrowRight" || e.key === "Enter") next(false);
  else if (e.key === "m" || e.key === "M") next(true);
  else if (e.key === "d" || e.key === "D") reveal(fields.findIndex((r) => r.dwds));
  else if (/^[1-9]$/.test(e.key)) reveal(Number(e.key) - 1);
});

addEventListener("resize", fitWord);
document.fonts.ready.then(fitWord);

fetch("cards.json")
  .then((r) => r.json())
  .then((data) => {
    cards = data;
    $("hideEx").checked = !!settings.hideEx;
    current = pick();
    render();
  })
  .catch(() => ($("word").textContent = "cards.json konnte nicht geladen werden"));
