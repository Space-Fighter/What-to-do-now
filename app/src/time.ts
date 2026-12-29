const two = (n: number) => String(n).padStart(2, '0');

export function today(d = new Date()): string {
  return `${d.getFullYear()}-${two(d.getMonth() + 1)}-${two(d.getDate())}`;
}

export function clock(d = new Date()): string {
  return `${two(d.getHours())}:${two(d.getMinutes())}`;
}

/** 2026-12-28 becomes Mon 28 Dec. */
export function shortDay(day: string): string {
  const d = new Date(`${day}T12:00:00`);
  const name = (part: object) => d.toLocaleString('en', part);
  return `${name({ weekday: 'short' })} ${d.getDate()} ${name({ month: 'short' })}`;
}

/** 14:05 today, or 27 Dec 14:05. */
export function when(iso: string): string {
  const d = new Date(iso);
  if (today(d) === today()) return clock(d);
  const month = d.toLocaleString('en', { month: 'short' });
  return `${d.getDate()} ${month} ${clock(d)}`;
}

/** How long until a time today: 24:05, or 1:24:05. */
export function countdown(now: Date, time: string): string {
  const [h, m] = time.split(':').map(Number);
  const left = Math.max(0, h * 3600 + m * 60 - (now.getHours() * 3600 + now.getMinutes() * 60 + now.getSeconds()));
  const hours = Math.floor(left / 3600), rest = `${two(Math.floor(left / 60) % 60)}:${two(left % 60)}`;
  return hours ? `${hours}:${rest}` : rest;
}

/** Monday, 28 December */
export function longDay(d = new Date()): string {
  const name = (part: object) => d.toLocaleString('en', part);
  return `${name({ weekday: 'long' })}, ${d.getDate()} ${name({ month: 'long' })}`;
}
