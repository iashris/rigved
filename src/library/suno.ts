// Lyrics for Suno from an accented IAST text: Suno doesn't follow Vedic accent marks, but it does lean on capitals, so
// each udātta syllable (acute) and independent svarita (grave) is written in capitals, the marks dropped, one pāda a line.
import type { Entry } from './data';

// Combining marks by code point: written as escapes they get folded into look-alike literals by editors and formatters.
const mark = (n: number) => String.fromCharCode(n);
const ACUTE = mark(0x301);
const GRAVE = mark(0x300);
const MACRON = mark(0x304);
const DOT_BELOW = mark(0x323);
const RING_BELOW = mark(0x325);
const CANDRABINDU = mark(0x310);
const MARKS = new RegExp(`[${mark(0x300)}-${mark(0x36f)}]`);

/** True when a verse's IAST carries pitch accents: an acute or grave on a vowel, not the acute that is part of ś. */
export function hasAccents(s: string | undefined): boolean {
  if (!s) return false;
  const bare = s.normalize('NFD').split(`s${ACUTE}`).join('s').split(`S${ACUTE}`).join('S');
  for (let i = 1; i < bare.length; i++) {
    if (bare[i] !== ACUTE && bare[i] !== GRAVE) continue;
    let j = i - 1;
    while (j > 0 && (bare[j] === MACRON || bare[j] === DOT_BELOW || bare[j] === RING_BELOW)) j--;
    if (/[aeiourl]/i.test(bare[j])) return true;
  }
  return false;
}

type Unit = { text: string; vowel: boolean; accent: boolean; coda: boolean };

/** A word in NFD as letters with their marks: vowels (ṛ and ḷ among them, ai and au as one), consonants, and the
 *  ṃ, ḥ and m̐ that close the syllable before them. */
function units(word: string): Unit[] {
  const out: Unit[] = [];
  const chars = [...word.normalize('NFD')];
  for (let i = 0; i < chars.length; ) {
    let u = chars[i++];
    while (i < chars.length && MARKS.test(chars[i])) u += chars[i++];
    const base = u[0].toLowerCase();
    const marks = u.slice(1);
    const vowel = /[aeiou]/.test(base) || ((base === 'r' || base === 'l') && marks.includes(DOT_BELOW));
    const prev = out[out.length - 1];
    if (prev?.vowel && (u === 'i' || u === 'u') && prev.text[0].toLowerCase() === 'a' && !prev.text.includes(MACRON)) {
      prev.text += u;
      continue;
    }
    const coda = (base === 'm' && (marks.includes(DOT_BELOW) || marks.includes(CANDRABINDU))) || (base === 'h' && marks.includes(DOT_BELOW));
    const accent = vowel && (marks.includes(ACUTE) || marks.includes(GRAVE));
    out.push({ text: vowel ? u.split(ACUTE).join('').split(GRAVE).join('') : u, vowel, accent, coda });
  }
  return out;
}

/** One word with each accented syllable, its consonant onset and vowel, in capitals: agním → aGNIm, hótāraṃ → HOtāraṃ. */
function sunoWord(word: string): string {
  let out = '';
  let onset = '';
  let lastAccent = false;
  for (const u of units(word)) {
    if (!u.vowel) {
      if (u.coda && out) out += lastAccent ? u.text.toUpperCase() : u.text;
      else onset += u.text;
      continue;
    }
    const syl = onset + u.text;
    out += u.accent ? syl.toUpperCase() : syl;
    lastAccent = u.accent;
    onset = '';
  }
  if (onset) out += lastAccent ? onset.toUpperCase() : onset; // a word-final consonant closes the last syllable
  return out.normalize('NFC');
}

export function sunoLine(pada: string): string {
  return pada
    .trim()
    .split(/\s+/)
    .map((w) => w.split("'").map(sunoWord).join("'"))
    .join(' ');
}

/** The verses of a sūkta as Suno lyrics: a [Verse n] tag, then each pāda on its own line. */
export function sunoLyrics(entries: Entry[]): string {
  return entries
    .filter((e) => hasAccents(e.s))
    .map((e, i) => {
      const padas = (e.s ?? '')
        .split('|')
        .map((p) => p.trim())
        .filter(Boolean)
        .map(sunoLine);
      return [`[Verse ${i + 1}]`, ...padas].join('\n');
    })
    .join('\n\n');
}
