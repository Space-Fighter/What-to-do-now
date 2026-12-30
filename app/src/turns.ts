// Small decisions of a conversation. Only text goes in and out, so each one is easy to test.

const plain = (text: string) => text.toLowerCase().replace(/(\d)[:.](?=\d)/g, '$1').replace(/\.(?=[a-z]\.)/g, '')
  .replace(/[’']/g, '').split(/[^a-z0-9]+/).filter(Boolean);

// After these words, more is coming.
const OPEN_ENDS = new Set(['and', 'or', 'but', 'because', 'to', 'at', 'from', 'until', 'till', 'for', 'with', 'by',
  'of', 'the', 'a', 'an', 'my', 'if', 'um', 'uh']);

/** Did I only stop to think? */
export const unfinished = (text: string) =>
  /(,|\.\.\.|…|-)\s*$/.test(text) || (!/[?!]\s*$/.test(text) && OPEN_ENDS.has(plain(text).at(-1) ?? ''));

/** The microphone also hears DayGoof. Most of these words are its own, so it isn't me. */
export function isEcho(heard: string, spoken: string) {
  const words = plain(heard);
  const own = new Set(plain(spoken));
  if (!words.length) return true;
  return words.filter(w => own.has(w)).length / words.length >= 0.7;
}

/** Sounds that are no message. The model also writes "you" when somebody only breathes. */
export const isFiller = (text: string) => plain(text).every(w => /^(u+h+|u+m+|h+m+|m+h*m*|e+r+m*|a+h+|you)$/.test(w));

/** "That's all" ends the conversation without asking Claude. */
export const isGoodbye = (text: string) =>
  /^((okay|ok|no|alright|thanks|thank you) )*(thats all|thats it|bye|bye bye|goodbye|good bye|stop listening|nothing else|see you)( (thanks|thank you|bye|for now|daygoof))*$/
    .test(plain(text).join(' '));

/** 14:30 becomes 2:30 PM, and signs that nobody says disappear. */
export const spokenForm = (text: string) => text
  .replace(/```[\s\S]*?```/g, ' ').replace(/\[([^\]]*)\]\([^)]*\)/g, '$1').replace(/^\s*([-*•]|#+)\s+/gm, '').replace(/[*_`#]/g, '')
  .replace(/(\d{1,2}:\d{2})\s*[–—-]\s*(?=\d{1,2}:\d{2})/g, '$1 to ')
  .replace(/\b([01]?\d|2[0-3]):([0-5]\d)\b(?!\s*[ap]\.?m)/gi, (_, h: string, m: string) =>
    `${Number(h) % 12 || 12}${m === '00' ? '' : `:${m}`} ${Number(h) < 12 ? 'AM' : 'PM'}`)
  .replace(/\p{Extended_Pictographic}/gu, '').replace(/\s*[–—]\s*/g, ', ').replace(/\s+/g, ' ').trim();

/** While I'm still speaking, the model can get stuck: "move gym to 7 move gym to 7 move gym to 7 move". */
export const unloop = (text: string) =>
  text.replace(/(?<!\S)(\S.{1,60}?)(?:[\s,.]+\1(?!\w)){2,}(.*)$/i, (all, once: string, rest: string) =>
    once.toLowerCase().startsWith(rest.trim().toLowerCase()) ? once : all);

/** The words in my tasks, so it writes "LeetCode" and not "leaked code". Its alphabet is English. */
export function names(blocks: { title: string }[]) {
  const words = blocks.flatMap(b => b.title.match(/[A-Za-z][A-Za-z']{2,}/g) ?? []).filter(w => !/^(and|the|for|with|from|my)$/i.test(w));
  // "Gym" stands in the plan, but in a sentence it is "gym".
  return [...new Set(words.flatMap(w => /^[A-Z][a-z]+$/.test(w) ? [w, w.toLowerCase()] : [w]))].slice(0, 80).join('/');
}
