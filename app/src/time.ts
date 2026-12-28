const two = (n: number) => String(n).padStart(2, '0');

export function today(d = new Date()): string {
  return `${d.getFullYear()}-${two(d.getMonth() + 1)}-${two(d.getDate())}`;
}

export function clock(d = new Date()): string {
  return `${two(d.getHours())}:${two(d.getMinutes())}`;
}

/** 14:05 today, or 27 Dec 14:05. */
export function when(iso: string): string {
  const d = new Date(iso);
  if (today(d) === today()) return clock(d);
  const month = d.toLocaleString('en', { month: 'short' });
  return `${d.getDate()} ${month} ${clock(d)}`;
}
