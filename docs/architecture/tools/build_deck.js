// Builds docs/architecture/architecture.pptx.
//   npm install --prefix docs/architecture/tools
//   node docs/architecture/tools/build_deck.js
//
// The words live in data files: db-tables.json, files.json, endpoints.json, key-code.txt and
// lessons.js. This file only draws. Diagrams come from ../*-dark.png and their link tags from
// ../*.excalidraw, so run diagrams.py and render.py first.
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");
const JSZip = require("jszip");
const PptxGenJS = require("pptxgenjs");

const HERE = __dirname;
const DOCS = path.join(HERE, "..");
const OUT = path.join(DOCS, "architecture.pptx");
const json = (name) => JSON.parse(fs.readFileSync(path.join(HERE, name), "utf8"));

const TABLES = json("db-tables.json");
const FILES = json("files.json");
const ENDPOINTS = json("endpoints.json");
const L = require("./lessons.js");

// ---------------------------------------------------------------- theme
const THEME = {
  name: "DayPilot Dark",
  colors: {
    dk1: "ECEFF3", lt1: "111111", dk2: "AEB6C1", lt2: "1E2228",
    accent1: "6BD66B", accent2: "5CB8FF", accent3: "FFD84D",
    accent4: "FF8A7A", accent5: "FFA94D", accent6: "4DD4C6",
    hlink: "5CB8FF", folHlink: "5CB8FF",
  },
};
const pres = new PptxGenJS();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5 inches
pres.title = "DayPilot: how it works and how to build it";
pres.author = "Space-Fighter";
pres.theme = { headFontFace: "Arial Rounded MT Bold", bodyFontFace: "Calibri" };
const C = pres.SchemeColor;
const TEXT = C.text1, MUTED = C.text2, BG = C.background1, PANEL = C.background2;
const GREEN = C.accent1, BLUE = C.accent2, YELLOW = C.accent3, CORAL = C.accent4, ORANGE = C.accent5, TEAL = C.accent6;
const TABLE_COLOR = { gray: MUTED, red: CORAL, orange: ORANGE };
const MONO = "Consolas";
const W = 13.33, M = 0.5, FULL = W - 2 * M, TOP = 1.3, BOTTOM = 6.95;

const placeholder = (name, x, y, w, h, fontSize, color, extra = {}) => ({
  placeholder: { options: { name, type: name === "title" ? "title" : "body", x, y, w, h, fontSize, color, margin: 0, align: "left", valign: "middle", ...extra }, text: "" },
});
const number = { x: 12.33, y: 7.05, w: 0.5, h: 0.3, fontSize: 11, color: MUTED, align: "right" };
pres.defineSlideMaster({ title: "COVER", background: { color: THEME.colors.lt1 }, objects: [
  placeholder("title", 0.8, 2.0, 7.4, 1.6, 54, TEXT, { bold: false }), placeholder("body", 0.8, 3.7, 6.6, 1.6, 22, MUTED, { valign: "top" })] });
pres.defineSlideMaster({ title: "CHAPTER", background: { color: THEME.colors.lt1 }, slideNumber: { ...number }, objects: [
  placeholder("title", 3.4, 2.1, 9.2, 1.0, 44, TEXT), placeholder("body", 3.4, 3.2, 9.0, 2.6, 20, MUTED, { valign: "top" })] });
pres.defineSlideMaster({ title: "CONTENT", background: { color: THEME.colors.lt1 }, slideNumber: { ...number }, objects: [
  placeholder("title", M, 0.35, FULL, 0.7, 28, TEXT)] });
pres.defineSlideMaster({ title: "CODE", background: { color: THEME.colors.lt1 }, slideNumber: { ...number }, objects: [
  placeholder("title", M, 0.3, 9.2, 0.55, 26, TEXT)] });

// ---------------------------------------------------------------- slide list
// Slides are listed first and drawn second, so a link can point forward.
const slides = [];
const warnings = [];
let chapter = "";
const add = (id, layout, title, draw, notes) => slides.push({ id, layout, title, draw, notes, chapter });
const go = (id) => {
  const i = slides.findIndex((s) => s.id === id);
  if (i < 0) throw new Error("No slide called " + id);
  return { slide: i + 1, tooltip: slides[i].title };
};

// ---------------------------------------------------------------- text helpers
// File names, functions, columns and addresses are coloured so they stand out in a sentence.
const CODEISH = /(`[^`]+`|(?:src|scripts|migrations)\/[\w.-]+|\b\w+\.(?:ts|kt|sql|jsonc|md)\b|\b\w+(?:\.\w+)?\(\)|\b(?:GET|POST) \/v1\/\w+|\/mcp\b|\/v1\b|\b[a-z]+_[a-z_]+\b|\*\*[^*]+\*\*)/g;
function rich(text, base = {}) {
  const runs = [];
  for (const part of String(text).split(CODEISH)) {
    if (!part) continue;
    if (part.startsWith("**")) runs.push({ text: part.slice(2, -2), options: { ...base, bold: true } });
    else if (part.match(CODEISH)) runs.push({ text: part.replace(/`/g, ""), options: { ...base, color: TEAL } });
    else runs.push({ text: part, options: { ...base } });
  }
  return runs;
}
/** Several paragraphs, each {text, ...options}, as one array of runs. */
function paragraphs(list) {
  const out = [];
  list.forEach((p, i) => {
    const { text, prefix, prefixColor, plain, ...opt } = p;
    const runs = plain ? [{ text, options: { ...opt } }] : rich(text, opt);
    if (prefix) runs.unshift({ text: prefix, options: { ...opt, bold: true, color: prefixColor || YELLOW } });
    if (i < list.length - 1) runs[runs.length - 1].options.breakLine = true;
    out.push(...runs);
  });
  return out;
}
/** How many lines a text takes, with a little slack. */
function lines(text, width, size) {
  const max = Math.floor((width * 72) / (size * 0.5));
  return String(text).split("\n").reduce((n, para) => {
    let used = 0, rows = 1;
    for (const word of para.split(" ")) {
      if (used && used + word.length > max) { rows++; used = 0; }
      used += word.length + 1;
    }
    return n + rows;
  }, 0);
}
const lineH = (size) => (size * 1.22) / 72;
const box = (slide, runs, o) => slide.addText(runs, { isTextBox: true, margin: 0, valign: "top", align: "left", color: TEXT, ...o });

/** Titled blocks of text under each other in one text box. Shrinks to 13 pt if needed. */
function stack(slide, sections, { x, y, w, h, size = 15, name }) {
  const height = (s) => sections.reduce((sum, sec) => {
    const body = Array.isArray(sec.body) ? sec.body : [sec.body];
    return sum + lineH(s) + 10 / 72 + body.reduce((n, b) => n + lines((sec.bullets ? "xxxx" : "") + (b.text || b), w, s) * lineH(s) + 4 / 72, 0);
  }, 0);
  while (height(size) > h && size > 13) size -= 0.5;
  if (height(size) > h) warnings.push(`${name}: text needs ${height(size).toFixed(1)} in, has ${h.toFixed(1)}`);
  const list = [];
  sections.forEach((sec, i) => {
    list.push({ text: sec.head, plain: true, bold: true, color: sec.color || YELLOW, fontSize: size, paraSpaceBefore: i ? 10 : 0 });
    (Array.isArray(sec.body) ? sec.body : [sec.body]).forEach((b, n) => {
      const item = typeof b === "string" ? { text: b } : b;
      list.push({ ...item, fontSize: size, color: TEXT, paraSpaceBefore: 3, ...(sec.numbered ? { prefix: `${n + 1}  ` } : {}), ...(sec.bullets ? { bullet: { indent: 13 } } : {}) });
    });
  });
  // a bullet belongs to the paragraph, so every run of that paragraph carries it
  box(slide, paragraphs(list), { x, y, w, h, objectName: name });
}

function panel(slide, x, y, w, h, name, color = PANEL) {
  slide.addShape(pres.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.09, fill: { color }, line: { color, width: 0 }, objectName: name });
}

/** Cards in a grid: {head, body, color}. */
function cards(slide, items, { cols, y = TOP, h = BOTTOM - TOP, size = 16, gap = 0.3 }) {
  const rows = Math.ceil(items.length / cols);
  const cw = (FULL - gap * (cols - 1)) / cols, ch = (h - gap * (rows - 1)) / rows;
  let s = size;
  const need = (it, z) => lines(it.head, cw - 0.5, z + 3) * lineH(z + 3) + 0.12 + lines(it.body, cw - 0.5, z) * lineH(z) + 0.45;
  while (items.some((it) => need(it, s) > ch) && s > 13) s -= 0.5;
  items.forEach((it, i) => {
    const x = M + (i % cols) * (cw + gap), top = y + Math.floor(i / cols) * (ch + gap);
    if (need(it, s) > ch) warnings.push(`card "${it.head}" is too full`);
    panel(slide, x, top, cw, ch, `Card ${i + 1}`);
    const body = it.body.split("\n").map((t, n) => ({ text: t, fontSize: s, color: TEXT, paraSpaceBefore: n ? 5 : 6 }));
    box(slide, paragraphs([{ text: it.head, plain: true, bold: true, fontSize: s + 3, color: it.color || YELLOW }, ...body]),
      { x: x + 0.25, y: top + 0.2, w: cw - 0.5, h: ch - 0.3, objectName: `Card ${i + 1} text` });
  });
}

/** A table. Columns: [{head, w, mono, color}]. Picks a font size that fits. */
function grid(slide, columns, rows, { x = M, y = TOP, h = BOTTOM - TOP, size = 15, name = "Table", accent = YELLOW }) {
  const pad = 0.09;
  const rowH = (r, s) => Math.max(...columns.map((c, i) => lines(r[i], (c.w - 2 * pad) * (c.mono ? 0.88 : 1), s) * lineH(s))) + 0.13;
  const total = (s) => 0.38 + rows.reduce((n, r) => n + rowH(r, s), 0);
  while (total(size) > h && size > 12.5) size -= 0.5;
  if (total(size) > h) warnings.push(`${name}: table needs ${total(size).toFixed(1)} in, has ${h.toFixed(1)}`);
  // spread spare room, but don't make a short table look stretched
  const spare = Math.min(0.16, Math.max(0, (h - total(size)) / rows.length));
  const border = [{ type: "none" }, { type: "none" }, { type: "solid", pt: 0.75, color: "343A42" }, { type: "none" }];
  const margin = [0.04, pad, 0.04, pad];
  const data = [columns.map((c) => ({ text: c.head, options: { bold: true, color: accent, fontSize: size - 1, fill: { color: PANEL }, border: [{ type: "none" }, { type: "none" }, { type: "none" }, { type: "none" }], margin: margin.slice(), valign: "middle" } }))];
  rows.forEach((r) => data.push(columns.map((c, i) => ({
    text: c.mono || c.color ? [{ text: String(r[i]), options: { color: c.color || TEXT, bold: !!c.bold, ...(c.mono ? { fontFace: MONO, fontSize: size - 1.5 } : {}) } }] : rich(r[i], { color: TEXT }),
    options: { fontSize: size, border: border.map((b) => ({ ...b })), margin: margin.slice(), valign: "middle", ...(c.mono ? { fontSize: size - 1.5 } : {}) },
  }))));
  slide.addTable(data, { x, y, w: columns.reduce((n, c) => n + c.w, 0), colW: columns.map((c) => c.w), rowH: [0.38, ...rows.map((r) => rowH(r, size) + spare)], objectName: name });
}

// ---------------------------------------------------------------- code
const KEYWORDS = new Set(("const let var val fun class interface export default import from return if else for while new async await suspend override private when is in as by try catch finally throw extends data object function type " +
  "select insert into values update set where and or not null exists on conflict do nothing create table index primary key references unique check join left lateral true false order limit between returning desc group filter default").split(" "));
function highlight(line, size) {
  const runs = [];
  const re = /(\/\/.*$|--\s.*$)|("(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*')|(@\w+)|([A-Za-z_]\w*)|(\d[\d_.]*f?)|(\s+)|(.)/g;
  for (const m of line.matchAll(re)) {
    let color = TEXT;
    if (m[1]) color = MUTED;
    else if (m[2]) color = GREEN;
    else if (m[3]) color = YELLOW;
    else if (m[4]) color = KEYWORDS.has(m[4]) ? BLUE : /^[A-Z]/.test(m[4]) ? YELLOW : TEXT;
    else if (m[5]) color = ORANGE;
    const last = runs[runs.length - 1];
    if (last && last.options.color === color) last.text += m[0];
    else runs.push({ text: m[0], options: { color, fontFace: MONO, fontSize: size } });
  }
  if (!runs.length) runs.push({ text: " ", options: { fontFace: MONO, fontSize: size, color: TEXT } });
  return runs;
}
/** Code on a panel. Numbered marks sit in the left margin. */
function code(slide, source, { x, y, w, h, max = 13, name = "Code", fitHeight = false }) {
  const rows = source.map((l) => (typeof l === "string" ? { text: l } : l));
  const marked = rows.some((r) => r.mark), gutter = marked ? 0.42 : 0.2;
  const widest = Math.max(...rows.map((r) => r.text.length));
  const size = Math.floor(2 * Math.min(max, ((w - gutter - 0.15) * 72) / (widest * 0.552), ((h - 0.3) * 72) / (rows.length * 1.2))) / 2;
  if (size < 10) warnings.push(`${name}: code is only ${size} pt`);
  const step = (size * 1.2) / 72;
  if (fitHeight) h = rows.length * step + 0.3;
  panel(slide, x, y, w, h, `${name} panel`);
  const runs = [];
  rows.forEach((r, i) => {
    const line = highlight(r.text, size);
    if (i < rows.length - 1) line[line.length - 1].options.breakLine = true;
    runs.push(...line);
  });
  box(slide, runs, { x: x + gutter, y: y + 0.15, w: w - gutter - 0.05, h: rows.length * step + 0.05, lineSpacing: size * 1.2, wrap: false, objectName: name });
  rows.forEach((r, i) => {
    if (!r.mark) return;
    slide.addText(String(r.mark), { shape: pres.ShapeType.ellipse, x: x + 0.1, y: y + 0.15 + i * step + step / 2 - 0.115, w: 0.23, h: 0.23, margin: 0, align: "center", valign: "middle", fontSize: 10, bold: true, color: BG, fill: { color: YELLOW }, objectName: `Mark ${r.mark}` });
  });
  return h;
}

// ---------------------------------------------------------------- diagrams
const pngSize = (file) => { const b = fs.readFileSync(file); return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) }; };
const BOARDS = {};
function board(name) {
  if (BOARDS[name]) return BOARDS[name];
  const png = path.join(DOCS, name + "-dark.png");
  const elements = JSON.parse(fs.readFileSync(path.join(DOCS, name + ".excalidraw"), "utf8")).elements.filter((e) => !e.isDeleted && e.type !== "frame");
  let x0 = Infinity, y0 = Infinity;
  for (const e of elements) {
    const pts = e.points || [[0, 0]];
    x0 = Math.min(x0, e.x + Math.min(...pts.map((p) => p[0])));
    y0 = Math.min(y0, e.y + Math.min(...pts.map((p) => p[1])));
  }
  const size = pngSize(png);
  const tags = elements.filter((e) => e.customData && e.customData.tag && e.type !== "text")
    .map((e) => ({ code: e.customData.tag, x: e.x - x0 + 30, y: e.y - y0 + 30, w: e.width, h: e.height }));
  return (BOARDS[name] = { png, w: size.w / 2, h: size.h / 2, tags });
}
const BAND = 112; // the board's own title: the slide has one already
/** Draws part of a board. region = {y, h} in board units. Returns how to turn board units into inches. */
function diagram(slide, name, { x, y, w, h, region, link, alt }) {
  const b = board(name);
  const ry = region ? region.y : BAND, rh = region ? region.h : b.h - ry;
  const scale = Math.min(w / b.w, h / rh);
  const dw = b.w * scale, dh = rh * scale, dx = x + (w - dw) / 2;
  slide.addImage({ path: b.png, x: dx, y, w: dw, h: b.h * scale, sizing: { type: "crop", x: 0, y: ry * scale, w: dw, h: dh }, altText: alt || `Diagram: ${name}`, objectName: `Diagram ${name}`, ...(link ? { hyperlink: link } : {}) });
  return { scale, bottom: y + dh, tags: b.tags.filter((t) => t.y >= ry && t.y < ry + rh).map((t) => ({ code: t.code, x: dx + t.x * scale, y: y + (t.y - ry) * scale, w: t.w * scale, h: t.h * scale })) };
}
const CLEAR = "image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==";
function hotspots(slide, tags) {
  tags.forEach((t) => slide.addImage({ data: CLEAR, transparency: 100, x: t.x - 0.04, y: t.y - 0.04, w: t.w + 0.08, h: t.h + 0.08, hyperlink: go(t.code), altText: `Go to the code for ${t.code}`, objectName: `Link ${t.code}` }));
}
const linkRow = (slide, parts, o) => box(slide, parts, { fontSize: 13, color: MUTED, valign: "middle", ...o });
const linkRun = (text, id, extra = {}) => ({ text, options: { hyperlink: go(id), color: BLUE, ...extra } });

function diagramSlide(id, name, title, takeaway, notes) {
  add(id, "CONTENT", title, (s) => {
    const d = diagram(s, name, { x: M, y: 1.15, w: FULL, h: 5.3, alt: `${title}. ${takeaway}` });
    hotspots(s, d.tags);
    box(s, [...rich(takeaway + "  ", { color: TEXT }), { text: "Click a small tag, such as S9 or A5, to see its code. ", options: { color: MUTED } },
      { text: "Open this diagram in Excalidraw", options: { color: BLUE, hyperlink: { url: name + ".excalidraw", tooltip: "Opens the editable diagram" } } }],
    { x: M, y: 6.5, w: 11.7, h: 0.5, fontSize: 14, valign: "middle", objectName: "Takeaway" });
  }, notes);
}

// ---------------------------------------------------------------- key code
const KEY = {};
{
  let cur = null, part = "code";
  for (const raw of fs.readFileSync(path.join(HERE, "key-code.txt"), "utf8").split(/\r?\n/)) {
    if (raw.startsWith("=== ")) {
      const [tag, file, title, where] = raw.slice(4).split(" | ").map((t) => t.trim());
      cur = KEY[tag] = { tag, file, title, where, code: [], steps: [], concept: [], lib: [] };
      part = "code";
    } else if (!cur) continue;
    else if (/^--- (steps|concept|lib)$/.test(raw)) part = raw.slice(4);
    else if (part === "code") {
      const m = raw.match(/^@(\d) (.*)$/);
      cur.code.push(m ? { text: m[2], mark: +m[1] } : { text: raw.replace(/^ {3}/, "") });
    } else if (raw.trim()) cur[part].push(part === "steps" ? raw : raw.split(" :: "));
  }
  for (const k of Object.values(KEY)) {
    while (k.code.length && !k.code[k.code.length - 1].text.trim()) k.code.pop();
    const marks = k.code.filter((l) => l.mark).length;
    if (marks !== k.steps.length) throw new Error(`${k.tag}: ${marks} marks but ${k.steps.length} steps`);
  }
}
const pill = (s, text, x, y, color, w = 0.62) => s.addText(text, { shape: pres.ShapeType.roundRect, rectRadius: 0.08, x, y, w, h: 0.34, margin: 0, align: "center", valign: "middle", fontSize: 14, bold: true, color: BG, fill: { color }, objectName: `Tag ${text}` });

function codeSlide(k) {
  add(k.tag, "CODE", k.title, (s) => {
    const phone = k.tag[0] === "A", color = phone ? BLUE : TEAL;
    pill(s, k.tag, M, 0.92, color);
    box(s, [{ text: k.file, options: { fontFace: MONO, color: MUTED } }], { x: M + 0.75, y: 0.92, w: 8.3, h: 0.34, fontSize: 14, valign: "middle", objectName: "File name" });
    // the place on the diagram, ringed; click it to go back there
    const small = k.where === "data-model" ? { region: { y: BAND, h: 400 } } : {};
    const t = diagram(s, k.where, { x: 9.9, y: 0.25, w: 2.93, h: 1.12, link: go("d:" + k.where), alt: `Where ${k.file} is on the diagram`, ...small });
    const hits = t.tags.filter((q) => q.code === k.tag);
    if (!hits.length) throw new Error(`${k.tag} is not on ${k.where}`);
    hits.forEach((q) => s.addShape(pres.ShapeType.ellipse, { x: q.x + q.w / 2 - 0.16, y: q.y + q.h / 2 - 0.13, w: 0.32, h: 0.26, fill: { color: YELLOW, transparency: 100 }, line: { color: YELLOW, width: 2.25 }, objectName: "You are here" }));
    const y = 1.5, h = 5.45;
    code(s, k.code, { x: M, y, w: 7.55, h });
    stack(s, [
      { head: "What the numbered lines do", body: k.steps, numbered: true },
      ...k.concept.map(([n, t2]) => ({ head: `Concept: ${n.charAt(0).toLowerCase() === n.charAt(0) ? n : n}`, body: t2, color: GREEN })),
      { head: "Library functions used", color: BLUE, body: k.lib.map(([f, m]) => ({ text: m, prefix: f + "  ", prefixColor: TEAL })) },
    ], { x: 8.35, y, w: 4.48, h, size: 15, name: `${k.tag} explanation` });
  }, `${k.file}\n\nRead the code beside the numbers first, then the rest.\n\n` + k.steps.map((t, i) => `${i + 1}. ${t}`).join("\n") + `\n\n${k.concept.map((c) => c.join(": ")).join("\n")}\n\nThis is the planned code. It will be updated to match the real file once that is written.`);
}

// ---------------------------------------------------------------- repeated slide kinds
function chapterSlide(n, id, title, about) {
  chapter = `${n}. ${title}`;
  add(id, "CHAPTER", title, (s) => {
    s.addText(String(n), { shape: pres.ShapeType.ellipse, x: 0.95, y: 2.15, w: 1.9, h: 1.9, margin: 0, align: "center", valign: "middle", fontSize: 66, fontFace: "+mj-lt", color: BG, fill: { color: [GREEN, BLUE, YELLOW, CORAL, ORANGE, TEAL][(n - 1) % 6] }, objectName: "Chapter number" });
    s.addText(about, { placeholder: "body" });
  }, `Chapter ${n}: ${title}. ${about}`);
}
const cardSlide = (id, title, items, cols, notes, opt = {}) => add(id, "CONTENT", title, (s) => cards(s, items, { cols, ...opt }), notes);
const gridSlide = (id, title, columns, rows, notes, opt = {}) => add(id, "CONTENT", title, (s) => grid(s, columns, rows, { name: title, ...opt }), notes);

function tableSlide(t, i) {
  add("t:" + t.name, "CONTENT", `Table ${i + 1}: ${t.name}`, (s) => {
    const color = TABLE_COLOR[t.color];
    stack(s, [
      { head: "What it is for", body: t.purpose, color },
      { head: "Linked with, and why", color, body: t.links.map(([n, why]) => ({ text: why, prefix: n + ":  ", prefixColor: TEAL })) },
      { head: "How data gets in and out", color, bullets: true, body: t.points },
    ], { x: M, y: TOP, w: 4.35, h: 5.5, size: 15, name: `${t.name} explanation` });
    grid(s, [{ head: "Column", w: 1.4, mono: true, color }, { head: "What it holds and what it is for", w: 4.75 }, { head: "Example", w: 1.53, mono: true }],
      t.columns.map((c) => [c[0], c[2], c[3]]), { x: 5.15, h: 5.5, name: `${t.name} columns`, accent: color });
    linkRow(s, [{ text: "See the code:  " }, ...t.tags.flatMap((g) => [linkRun(g, g), { text: "   " }]), linkRun("all tables on one diagram", "d:data-model")], { x: M, y: 6.95, w: 8, h: 0.35, objectName: "Links" });
  }, `${t.name}: ${t.about}\n${t.purpose}\n\n` + t.columns.map((c) => `${c[0]} (${c[1]}): ${c[2]} Example: ${c[3]}`).join("\n"));
}

function fileSlide(f) {
  add("f:" + f.file, "CONTENT", f.file, (s) => {
    const color = f.side === "phone" ? BLUE : TEAL;
    stack(s, [
      { head: "What it is for", body: f.for, color },
      { head: "Database tables it uses", body: f.tables, color },
      { head: "Files it works with", body: f.with, color },
      { head: "Is it an API?", body: f.api, color },
    ], { x: M, y: TOP, w: 4.6, h: 5.5, size: 16, name: "About this file" });
    const nameW = Math.min(3.0, Math.max(1.9, Math.max(...f.functions.map((q) => Math.min(24, q[0].length))) * 0.125));
    const cols = [{ head: "Function or part", w: nameW, mono: true, color }, { head: "What it does", w: 7.43 - nameW }];
    if (f.snippet) {
      grid(s, cols, f.functions, { x: 5.4, h: 2.2, name: "Functions", accent: color });
      const h = code(s, f.snippet.code.split("\n"), { x: 5.4, y: 3.55, w: 7.43, h: 2.3, fitHeight: true });
      box(s, rich(f.snippet.says), { x: 5.4, y: 3.7 + h, w: 7.43, h: 0.9, fontSize: 15, objectName: "What the code says" });
    } else grid(s, cols, f.functions, { x: 5.4, h: 5.5, size: 16, name: "Functions", accent: color });
    if (f.code.length) linkRow(s, [{ text: "The important code, line by line:  " }, ...f.code.flatMap((g) => [linkRun(`${g} ${KEY[g].title}`, g), { text: "    " }])], { x: M, y: 6.95, w: 11.6, h: 0.35, objectName: "Links" });
  }, `${f.file}\n${f.for}\nTables: ${f.tables}\nWorks with: ${f.with}\nAPI: ${f.api}\n\n` + f.functions.map((q) => q.join(": ")).join("\n"));
}

function endpointSlide(e) {
  add("e:" + e.name, "CONTENT", e.name, (s) => {
    const color = e.door === "phone" ? BLUE : YELLOW;
    pill(s, e.door === "phone" ? "Used by the phone" : "Tool for Claude", 10.73, 0.5, color, 2.1);
    stack(s, [
      { head: "What it does", body: e.does, color },
      { head: "Who calls it, and when", body: e.caller, color },
      { head: "Database tables", body: e.tables, color },
      { head: "The path through the files", body: e.path, numbered: true, color },
    ], { x: M, y: TOP, w: 5.1, h: 5.5, size: 16, name: "About this endpoint" });
    const x = 5.95, w = 6.88;
    let y = TOP;
    const label = (t) => { box(s, [{ text: t, options: { bold: true, color } }], { x, y, w, h: 0.28, fontSize: 14, objectName: t }); y += 0.31; };
    const blocks = [["What is sent", e.send], ["What comes back", e.back], ["The important code", e.code]];
    for (const [t, src] of blocks) {
      label(t);
      y += code(s, src.split("\n"), { x, y, w, h: 1.9, max: 13, name: t, fitHeight: true }) + 0.13;
    }
    const left = 6.9 - y;
    let size = 15;
    while (lines(e.says, w, size) * lineH(size) > left && size > 13) size -= 0.5;
    if (lines(e.says, w, size) * lineH(size) > left) warnings.push(`${e.name}: explanation is too long (${left.toFixed(2)} in left)`);
    box(s, rich(e.says), { x, y, w, h: left, fontSize: size, objectName: "What the code means" });
    linkRow(s, [{ text: "See the code:  " }, linkRun(`${e.tag} ${KEY[e.tag].title}`, e.tag)], { x: M, y: 6.95, w: 8, h: 0.35, objectName: "Links" });
  }, `${e.name}\n${e.does}\nCalled by: ${e.caller}\nTables: ${e.tables}\n${e.path.map((p, i) => `${i + 1}. ${p}`).join("\n")}\n\n${e.says}`);
}

// Two columns of code side by side with an explanation under each.
function pairSlide(id, title, items, notes) {
  add(id, "CONTENT", title, (s) => {
    const gap = 0.4, w = (FULL - gap) / 2;
    const tallest = Math.max(...items.map((it) => it.code.split("\n").length));
    items.forEach((it, i) => {
      const x = M + i * (w + gap);
      box(s, [{ text: it.head, options: { bold: true, color: it.color || YELLOW } }], { x, y: TOP, w, h: 0.35, fontSize: 18, objectName: `Heading ${i + 1}` });
      const src = it.code.split("\n");
      while (src.length < tallest) src.push("");
      const h = code(s, src, { x, y: TOP + 0.45, w, h: 3.0, max: 14, fitHeight: true, name: `Code ${i + 1}` });
      stack(s, it.says.map(([head, body]) => ({ head, body, color: it.color })), { x, y: TOP + 0.65 + h, w, h: 5.0 - h, size: 16, name: `Text ${i + 1}` });
    });
  }, notes);
}

// ---------------------------------------------------------------- the deck itself
L.build({
  add, go, chapterSlide, cardSlide, gridSlide, pairSlide, diagramSlide, diagram, hotspots, cards, grid, code, stack, box, panel, rich, paragraphs, linkRun, linkRow, pill, pres,
  tables: () => TABLES.forEach(tableSlide),
  files: (side) => FILES.filter((f) => f.side === side).forEach((f) => { fileSlide(f); f.code.filter((c) => c !== "S1").forEach((c) => codeSlide(KEY[c])); }),
  codeSlide: (tag) => codeSlide(KEY[tag]),
  endpoints: (door) => ENDPOINTS.filter((e) => e.door === door).forEach(endpointSlide),
  slides, FILES, KEY, TEXT, MUTED, BG, PANEL, GREEN, BLUE, YELLOW, CORAL, ORANGE, TEAL, M, W, FULL, TOP, BOTTOM, MONO,
});

let section = null;
slides.forEach((d) => {
  if (d.chapter !== section) pres.addSection({ title: (section = d.chapter) });
  const s = pres.addSlide({ masterName: d.layout, sectionTitle: d.chapter });
  s.addText(d.title, { placeholder: "title" });
  d.draw(s);
  if (d.layout !== "COVER" && d.id !== "contents") linkRow(s, [linkRun("Contents", "contents")], { x: 11.3, y: 7.05, w: 1.1, h: 0.3, fontSize: 11, align: "right", objectName: "Back to contents" });
  if (d.notes) s.addNotes(d.notes);
});

// ---------------------------------------------------------------- finish the file
(async () => {
  const zip = await JSZip.loadAsync(await pres.write({ outputType: "nodebuffer" }));
  // theme colours (the library only sets fonts)
  const part = "ppt/theme/theme1.xml";
  const order = ["dk1", "lt1", "dk2", "lt2", "accent1", "accent2", "accent3", "accent4", "accent5", "accent6", "hlink", "folHlink"];
  const scheme = `<a:clrScheme name="${THEME.name}">${order.map((k) => `<a:${k}><a:srgbClr val="${THEME.colors[k]}"/></a:${k}>`).join("")}</a:clrScheme>`;
  zip.file(part, (await zip.file(part).async("string")).replace(/<a:clrScheme\b[\s\S]*?<\/a:clrScheme>/, () => scheme).replace(/(<a:(?:theme|fontScheme)\b[^>]*?\bname=")[^"]*"/g, (_, h) => `${h}${THEME.name}"`));
  // the library stores a picture again for every slide that shows it: keep one copy of each
  const first = {}, moved = {};
  for (const name of Object.keys(zip.files).filter((n) => /^ppt\/media\/./.test(n))) {
    const hash = crypto.createHash("sha1").update(await zip.file(name).async("nodebuffer")).digest("hex");
    if (first[hash]) { moved[path.posix.basename(name)] = path.posix.basename(first[hash]); zip.remove(name); } else first[hash] = name;
  }
  for (const name of Object.keys(zip.files).filter((n) => /\.rels$/.test(n))) {
    const xml = await zip.file(name).async("string");
    const next = xml.replace(/media\/([^"]+)"/g, (all, f) => (moved[f] ? `media/${moved[f]}"` : all));
    if (next !== xml) zip.file(name, next);
  }
  for (const name of Object.keys(zip.files)) if (zip.files[name].dir) delete zip.files[name];
  fs.writeFileSync(OUT, await zip.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
  console.log(`${slides.length} slides, ${(fs.statSync(OUT).size / 1e6).toFixed(1)} MB`);
  warnings.forEach((w) => console.log("warning:", w));
})();
