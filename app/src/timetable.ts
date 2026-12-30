// Turns the words of a photographed timetable into lessons. Ordinary code, no AI: it looks where each word stands.
export type Word = { text: string; line: number; x: number; y: number; width: number; height: number };
export type Lesson = { title: string; weekday: number; start: string; end: string };
type Cell = { text: string; x: number; y: number; width: number; height: number };

const DAY = /^(mon|tue|tues|wed|thu|thur|thurs|fri|sat|sun)(day|nesday|sday|rsday|urday)?[.:,]?$/i;
const ORDER = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'];
const PAUSE = /^(lunch|break|recess|lunch break|tea break|short break|-+|–|free)$/i;
const ONE = String.raw`(\d{1,2})(?:[:.](\d{2}))?\s*([ap]\.?m\.?)?`;
const SPAN = new RegExp(String.raw`${ONE}\s*(?:-|–|—|to)\s*${ONE}`, 'i');
const SINGLE = new RegExp(String.raw`^${ONE}$`, 'i');

const two = (n: number) => String(n).padStart(2, '0');
const clock = (m: number) => `${two(Math.floor(m / 60))}:${two(m % 60)}`;
const minutes = (t: string) => Number(t.slice(0, 2)) * 60 + Number(t.slice(3));
const weekday = (text: string) => (DAY.test(text.trim()) ? ORDER.indexOf(text.trim().slice(0, 3).toLowerCase()) + 1 : 0);

/** "2" in a timetable means 14:00, and "9" means 09:00. */
function time(hour: string, minute = '0', half = ''): number | null {
  let h = Number(hour);
  const m = Number(minute);
  if (h > 23 || m > 59) return null;
  if (/^p/i.test(half)) h = h % 12 + 12;
  else if (/^a/i.test(half)) h %= 12;
  else if (h > 0 && h < 7) h += 12;
  return h * 60 + m;
}

/** A time from … to …, and what else the text says. */
export function readSpan(text: string): { start: string; end: string; rest: string } | null {
  const found = SPAN.exec(text);
  if (!found) return null;
  const [all, h1, m1, a1, h2, m2, a2] = found;
  if (!m1 && !m2 && !a1 && !a2 && /[\w-]$/.test(text.slice(0, found.index))) return null;  // a part of a number or a name
  const end = time(h2, m2, a2);
  // In "1 - 2 pm" the half of the day counts for both, but not in "11 - 1 pm".
  let start = time(h1, m1, a1 ?? (Number(h1) % 12 <= Number(h2) % 12 ? a2 : undefined));
  if (start === null || end === null) return null;
  if (end <= start) return end + 720 > start && end + 720 < 1440 ? { start: clock(start), end: clock(end + 720), rest: text.replace(all, ' ').trim() } : null;
  return { start: clock(start), end: clock(end), rest: text.replace(all, ' ').trim() };
}

const middle = (c: Cell) => ({ x: c.x + c.width / 2, y: c.y + c.height / 2 });

/** Words that stand close together belong to one cell. A wide gap is the border between two. */
export function cells(words: Word[]): Cell[] {
  const lines = new Map<number, Word[]>();
  for (const w of words) lines.set(w.line, [...(lines.get(w.line) ?? []), w]);
  const all: Cell[] = [];
  for (const line of lines.values()) {
    let now: Cell | null = null;
    for (const w of line.sort((a, b) => a.x - b.x)) {
      const day = weekday(w.text) > 0;
      if (now && !day && !weekday(now.text) && w.x - (now.x + now.width) < 1.1 * Math.max(w.height, now.height)) {
        const bottom: number = Math.max(now.y + now.height, w.y + w.height);
        now.text += ` ${w.text}`;
        now.width = w.x + w.width - now.x;
        now.y = Math.min(now.y, w.y);
        now.height = bottom - now.y;
      } else {
        now = { text: w.text, x: w.x, y: w.y, width: w.width, height: w.height };
        all.push(now);
      }
    }
  }
  return all;
}

/** The words as a text, for everything that isn't a timetable. */
export function plainText(words: Word[]): string {
  return rows(cells(words)).map(r => r.map(c => c.text).join('  ')).join('\n');
}

function rows(all: Cell[]): Cell[][] {
  const found: Cell[][] = [];
  for (const c of [...all].sort((a, b) => middle(a).y - middle(b).y)) {
    const row = found.at(-1);
    if (row && Math.abs(middle(row[0]).y - middle(c).y) < 0.6 * Math.min(row[0].height, c.height)) row.push(c);
    else found.push([c]);
  }
  return found.map(r => r.sort((a, b) => a.x - b.x));
}

const spread = (all: number[]) => Math.max(...all) - Math.min(...all);
const nearest = <T,>(all: T[], how: (t: T) => number) => all.reduce((best, t) => (how(t) < how(best) ? t : best));
const typicalStep = (places: number[]) => {
  const steps = places.sort((a, b) => a - b).slice(1).map((p, i) => p - places[i]).sort((a, b) => a - b);
  return steps[Math.floor(steps.length / 2)];
};

export function readTimetable(words: Word[]): Lesson[] {
  const all = cells(words);
  const lessons = grid(all) ?? list(all);
  const order = (l: Lesson) => l.weekday * 1440 + minutes(l.start);
  return join(lessons.filter(l => l.title && !PAUSE.test(l.title)).sort((a, b) => order(a) - order(b)));
}

/** Days on one side, times on the other, subjects between them. */
function grid(all: Cell[]): Lesson[] | null {
  const days = all.filter(c => weekday(c.text));
  if (days.length < 2) return null;
  const down = spread(days.map(d => middle(d).y)) > spread(days.map(d => middle(d).x));  // are the days below each other?
  const along = (c: Cell) => (down ? middle(c).y : middle(c).x);   // from day to day
  const across = (c: Cell) => (down ? middle(c).x : middle(c).y);  // from time to time
  const edge = Math.min(...days.map(across));
  const size = (c: Cell) => (down ? c.width : c.height);

  // The times stand in the line before the first day, or beside the days.
  const first = Math.min(...days.map(along));
  let times = all.filter(c => !weekday(c.text) && along(c) < first).flatMap(c => {
    const span = readSpan(c.text);
    if (span && !span.rest) return [{ cell: c, start: span.start, end: span.end }];
    const single = SINGLE.exec(c.text.trim());
    const at = single && (single[2] || single[3]) ? time(single[1], single[2], single[3]) : null;
    return at === null ? [] : [{ cell: c, start: clock(at), end: '' }];
  }).sort((a, b) => across(a.cell) - across(b.cell));
  if (times.length < 2) return null;
  // "9:00" alone lasts until the next one begins. Two of them in one column are its beginning and its end.
  const joined: typeof times = [];
  for (const t of times) {
    const last = joined.at(-1);
    if (last && !last.end && !t.end && Math.abs(across(last.cell) - across(t.cell)) < 0.5 * size(t.cell)) {
      const [a, b] = [last.start, t.start].sort();
      Object.assign(last, { start: a, end: b });
    } else joined.push(t);
  }
  times = joined.map((t, i) => ({ ...t, end: t.end || (joined[i + 1]?.start ?? clock(Math.min(1439, minutes(t.start) + 60))) }))
    .filter(t => t.end > t.start);
  if (times.length < 1) return null;

  const dayStep = typicalStep(days.map(along)), timeStep = times.length > 1 ? typicalStep(times.map(t => across(t.cell))) : Infinity;
  const used = new Set(times.map(t => t.cell));
  const found = new Map<string, { lesson: Lesson; y: number }>();
  for (const c of [...all].sort((a, b) => middle(a).y - middle(b).y)) {
    if (used.has(c) || weekday(c.text) || across(c) <= edge) continue;
    const day = nearest(days, d => Math.abs(along(d) - along(c)));
    const at = nearest(times, t => Math.abs(across(t.cell) - across(c)));
    if (Math.abs(along(day) - along(c)) > 0.6 * dayStep || Math.abs(across(at.cell) - across(c)) > 0.6 * timeStep) continue;
    const key = `${weekday(day.text)} ${at.start}`;
    const old = found.get(key);
    if (old) old.lesson.title += ` ${c.text}`;  // a second line in the same cell, such as the room
    else found.set(key, { lesson: { title: c.text, weekday: weekday(day.text), start: at.start, end: at.end }, y: c.y });
  }
  return found.size ? [...found.values()].map(f => f.lesson) : null;
}

/** One lesson in each line. The day stands in the line, or above it. */
function list(all: Cell[]): Lesson[] {
  let day = 0;
  return rows(all).flatMap(row => {
    const named = row.map(c => weekday(c.text)).filter(Boolean);
    if (named.length > 1) return [];
    day = named[0] ?? day;
    const span = readSpan(row.filter(c => !weekday(c.text)).map(c => c.text).join(' '));
    if (!day || !span) return [];
    return [{ title: span.rest.replace(/^[\s:|,–-]+|[\s:|,–-]+$/g, ''), weekday: day, start: span.start, end: span.end }];
  });
}

/** The same subject twice in a row is one long lesson. */
function join(all: Lesson[]): Lesson[] {
  const found: Lesson[] = [];
  for (const l of all) {
    const last = found.at(-1);
    if (last && last.weekday === l.weekday && last.end === l.start && last.title.toLowerCase() === l.title.toLowerCase()) last.end = l.end;
    else found.push({ ...l });
  }
  return found;
}
