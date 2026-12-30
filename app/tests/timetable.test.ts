import { expect, test } from 'vitest';
import { plainText, readSpan, readTimetable, type Word } from '../src/timetable';

let line = 0;
/** Writes a text at a place, as the phone's eyes would report it: each word with its box. */
const put = (text: string, x: number, y: number): Word[] => {
  line++;
  let at = x;
  return text.split(' ').map(t => {
    const w = { text: t, line, x: at, y, width: t.length * 10, height: 20 };
    at += w.width + 8;
    return w;
  });
};
const short = (words: Word[]) => readTimetable(words).map(l => `${l.weekday} ${l.start}-${l.end} ${l.title}`);

test('times as people write them', () => {
  const span = (t: string) => { const s = readSpan(t); return s && `${s.start}-${s.end}|${s.rest}`; };
  expect(span('9:00-10:00')).toBe('09:00-10:00|');
  expect(span('11.30 to 12.30 Maths')).toBe('11:30-12:30|Maths');
  expect(span('2 - 3 pm')).toBe('14:00-15:00|');
  expect(span('11 - 1 pm')).toBe('11:00-13:00|');
  expect(span('1:30-3:00')).toBe('13:30-15:00|');
  expect(span('Room 204')).toBe(null);
});

test('a table with the days on the left', () => {
  const words = [
    ...put('9:00-10:00', 150, 0), ...put('10:00-11:00', 350, 0), ...put('11:00-12:00', 550, 0), ...put('2:00-3:00', 750, 0),
    ...put('Mon', 0, 100), ...put('DBMS', 170, 90), ...put('Room 4', 170, 115), ...put('Lunch', 570, 100),
    ...put('Tue', 0, 200), ...put('OS lab', 160, 200), ...put('OS lab', 360, 200), ...put('Networks', 760, 202),
    ...put('Wed', 0, 300), ...put('DBMS', 370, 300),
  ];
  expect(short(words)).toEqual(['1 09:00-10:00 DBMS Room 4', '2 09:00-11:00 OS lab', '2 14:00-15:00 Networks', '3 10:00-11:00 DBMS']);
});

test('a table with the days at the top', () => {
  const words = [
    ...put('Timetable of semester 5', 0, -100),
    ...put('Monday', 200, 0), ...put('Tuesday', 400, 0), ...put('Friday', 600, 0),
    ...put('09:00', 0, 100), ...put('Maths', 200, 100), ...put('Physics', 600, 100),
    ...put('10:30', 0, 200), ...put('Art', 410, 200),
    ...put('12:00', 0, 300), ...put('Sport', 610, 300),
  ];
  expect(short(words)).toEqual(['1 09:00-10:30 Maths', '2 10:30-12:00 Art', '5 09:00-10:30 Physics', '5 12:00-13:00 Sport']);
});

test('a list, with the day in the line or above it', () => {
  const words = [
    ...put('Mon', 0, 0), ...put('09:00-10:00 Operating Systems', 80, 0),
    ...put('Thursday', 0, 40), ...put('2 to 4 pm DBMS lab', 0, 80), ...put('4:30 pm - 5:00 pm', 0, 120), ...put('Mentor talk', 300, 121),
  ];
  expect(short(words)).toEqual(['1 09:00-10:00 Operating Systems', '4 14:00-16:00 DBMS lab', '4 16:30-17:00 Mentor talk']);
});

test('a notice is no timetable, but its text is kept in order', () => {
  const words = [...put('on Saturday at 11', 0, 40), ...put('Club meeting', 0, 0)];
  expect(readTimetable(words)).toEqual([]);
  expect(plainText(words)).toMatch(/^Club meeting\non/);
});
