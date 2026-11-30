#!/usr/bin/env python3
"""The Ṛgveda with its accents: Detlef Eichler's Devanāgarī as VedaWeb gives it, ॒ and ॑ kept, and an accented IAST
worked out from it, one pāda per segment.

The rebuild (rigveda_rebuild/build.py) took Eichler's lines but stripped the svaras. This puts them back in `meaning`
and adds `sanskrit_iast`, the same recited text (in sandhi, as chanted) in roman, with an acute on each udātta
syllable and a grave on each independent svarita (kvà, vyòma). The reader's "Suno" button turns the acutes into capitals.

Reading the Ṛgveda's marks: ॒ is the low syllable before a high one, the high (udātta) itself is unmarked, ॑ is the
svarita that follows it, and the run of unmarked syllables after a svarita (pracaya) is low again until the next ॒.
So, line by line from a low start: an unmarked syllable is udātta after ॒ or after another udātta, pracaya after ॑ or
pracaya. A ॑ right after ॒ (not after an udātta) is an independent svarita.

The pāda breaks inside Eichler's half-verse lines come from Lubotsky's concordance (same TEI), which gives the verse
pāda by pāda: the break goes at the space nearest Lubotsky's syllable count. The udātta counts are checked against
Lubotsky's acutes and the agreement printed.

Source: VedaWeb (University of Cologne), github.com/VedaWebProject/vedaweb-data, rigveda/TEI; Eichler's and
Lubotsky's texts are CC BY-NC-SA 4.0. Reads cache/vedaweb/rv_book_NN.tei. Rewrites public/data/vedas/rigveda.json in
place (`meaning`, `sanskrit_iast`); rerunnable.

Usage: .venv/bin/python -I scripts/corpus2/rigveda_accents.py
"""
import glob
import html
import os
import re
import sys
import unicodedata

from indic_transliteration import sanscript

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from jsonfmt import load, save  # noqa: E402

ROOT = os.path.join(HERE, "..", "..")
CACHE = os.path.join(ROOT, "cache", "vedaweb")
OUT = os.path.join(ROOT, "public", "data", "vedas", "rigveda.json")

ANU, SVA = "॒", "॑"
CONS = "[क-हक़-य़]़?"
VIRAMA = "्"
# one akṣara: a consonant cluster with its vowel sign, or an initial vowel; nasal, visarga and the accent ride along
AKSHARA = re.compile(
    rf"(?:{CONS}{VIRAMA})*(?:{CONS}(?!{VIRAMA})[ा-ौॢॣ]?|[ऄ-औॠॡ])"
    rf"[ऀ-ः॒॑]*(?:(?:{CONS}{VIRAMA})+(?!{CONS}))?"
)
VOWEL = re.compile("ai|au|r̥̄|r̥|l̥̄|l̥|[aāiīuūṛṝḷḹeo]")


def lines(tei, source):
    """{ref: [(pada letter, text)]} for one VedaWeb layer."""
    out = {}
    for m in re.finditer(rf'<lg xml:id="b(\d\d)_h(\d\d\d)_(\d\d)_{source}"[^>]*>(.*?)</lg>', tei, re.S):
        ref = f"{m[1]}.{m[2]}.{m[3]}"
        out[ref] = [
            (p, unicodedata.normalize("NFC", html.unescape(t)).strip())
            for p, t in re.findall(rf'<l xml:id="[^"]*_{source}_([a-z])">([^<]*)</l>', m[4])
        ]
    return out


# between akṣaras: १ or ३ with its marks (kampa, an independent svarita right before an udātta), or an avagraha
GAP = re.compile("\u0969(?:[\u0915-\u0939]\u094d)+|[\u0967\u0969][\u0951\u0952]*[\u0901-\u0903]?|\u093d[\u0951\u0952]*")


def syllables(line):
    """[(akṣara without marks, accent, word index)] for one Eichler line; accent is U udātta, S independent svarita,
    s dependent svarita, '' low. Raises on any character the pattern can't place."""
    out, state = [], "low"  # state: what the last syllable was, low (॒ or line start), high, or svarita/pracaya

    def gap(chunk, wi):
        nonlocal state
        for t in GAP.findall(chunk):
            if t[0] == "\u093d":  # avagraha, the elided a: written ' in roman, not a syllable of its own
                out.append(("\u093d", "", wi))
            elif out and not set(t) & {ANU, SVA}:  # a bare ३ is pluti, the vowel drawn out: ī3
                out[-1] = (out[-1][0] + t, out[-1][1], out[-1][2])
            elif out:  # kampa: the svarita is held, then dips before the coming udātta
                nasal = "".join(c for c in t if "\u0901" <= c <= "\u0903")  # a visarga written after the digit
                out[-1] = (out[-1][0] + nasal, "S", out[-1][2])
                state = "low"
        if "".join(GAP.findall(chunk)) != chunk:
            raise ValueError(f"unparsed {chunk!r} in {line!r}")

    for wi, word in enumerate(line.split()):
        pos = 0
        for m in AKSHARA.finditer(word):
            gap(word[pos:m.start()], wi)
            pos = m.end()
            ak = m[0]
            bare = ak.replace(ANU, "").replace(SVA, "")
            if SVA in ak:
                acc = "s" if state == "high" else "S"
                state = "low" if ANU in ak else "after"
            elif ANU in ak:
                acc, state = "", "low"
            elif state in ("low", "high"):
                acc, state = "U", "high"
            else:
                acc = ""
            out.append((bare, acc, wi))
        gap(word[pos:], wi)
    return out


def roman(bare, acc):
    if bare == "\u093d":
        return "'"
    s = sanscript.transliterate(bare, sanscript.DEVANAGARI, sanscript.IAST)
    s = s.replace("ḻ", "ḷ").replace("~", "m̐")  # the site's IAST: ḷ for ळ, m̐ for candrabindu
    if acc in ("U", "S"):
        m = VOWEL.search(s)
        if m:
            i = m.start() + 1
            s = s[:i] + ("́" if acc == "U" else "̀") + s[i:]
    return s


def vowels(text):
    t = unicodedata.normalize("NFD", text.lower())
    t = "".join(c for c in t if not unicodedata.combining(c) or c == "̥")
    return len(re.findall(r"ai|au|r̥|l̥|[aiueo]", t))


def udattas(text):
    """Lubotsky's acutes; ś is s + an acute once decomposed, so it goes first."""
    return unicodedata.normalize("NFD", text.replace("ś", "").replace("Ś", "")).count("\u0301")


def split_padas(sylls, targets):
    """Break one line's syllables into len(targets) pādas, each break at the word boundary nearest the target count."""
    starts = [i for i in range(1, len(sylls)) if sylls[i][2] != sylls[i - 1][2]] or [len(sylls)]
    # Lubotsky counts words out of sandhi (ná u for nó), so scale his counts to the syllables actually recited
    n = sum(1 for x in sylls if x[0] != "\u093d")
    scale = n / sum(targets)
    cuts, acc = [], 0.0
    for t in targets[:-1]:
        acc += t * scale
        near = min(starts, key=lambda i: (abs(i - acc), i))
        # sandhi often fuses the last word of a pāda with the first of the next (vyomanyásmin): break inside it then
        cuts.append(near if abs(near - acc) <= 1.5 else int(acc + 0.5))
    cuts = sorted(c for c in set(cuts) if 0 < c < len(sylls))
    bounds = [0] + cuts + [len(sylls)]
    segs = [list(sylls[a:b]) for a, b in zip(bounds, bounds[1:])]
    # a break inside a word leaves the consonant that ends the pāda on the next line (aśnava | tpóṣam): move it back
    for prev, seg in zip(segs, segs[1:]):
        bare, acc, wi = seg[0]
        m = re.match(f"{CONS}{VIRAMA}", bare)
        if m and prev and prev[-1][2] == wi:
            prev.append((m[0], "", wi))
            seg[0] = (bare[m.end():], acc, wi)
    return segs


def words_text(sylls):
    words, cur, last = [], "", None
    for bare, acc, wi in sylls:
        if last is not None and wi != last:
            words.append(cur)
            cur = ""
        cur += roman(bare, acc)
        last = wi
    words.append(cur)
    return unicodedata.normalize("NFC", " ".join(words))


def main():
    eich, lub = {}, {}
    for f in sorted(glob.glob(os.path.join(CACHE, "rv_book_*.tei"))):
        tei = open(f, encoding="utf-8").read()
        eich.update(lines(tei, "eichler"))
        lub.update(lines(tei, "lubotsky"))
    if len(eich) != 10552:
        sys.exit(f"expected 10552 Eichler verses, found {len(eich)}: download rigveda/TEI into cache/vedaweb")

    rows, fmt = load(OUT)
    agree = total = 0
    off = []
    for r in rows:
        ref = f"{r['mandala']:02d}.{r['hymn']:03d}.{r['verse']:02d}"
        e = eich[ref]
        lp = dict(lub.get(ref, []))
        letters = [p for p, _ in lub.get(ref, [])]
        halves, padas = [], []
        for i, (p, text) in enumerate(e):
            nxt = e[i + 1][0] if i + 1 < len(e) else None
            mine = [x for x in letters if x >= p and (nxt is None or x < nxt)] or [p]
            sylls = syllables(text)
            halves.append(text)
            targets = [vowels(lp.get(x, "")) for x in mine]
            padas += [words_text(s) for s in split_padas(sylls, targets)] if all(targets) else [words_text(sylls)]
            want = sum(udattas(lp.get(x, "")) for x in mine)
            got = sum(1 for s in sylls if s[1] == "U")
            total += 1
            if got == want:
                agree += 1
            elif len(off) < 8:
                off.append((ref, p, got, want, text))
        r["meaning"] = " । ".join(halves) + " ॥"
        r["sanskrit_iast"] = " | ".join(padas) + " ||"
    save(OUT, rows, fmt)
    print(f"{len(rows)} verses; udātta count matches Lubotsky in {agree}/{total} half-verses ({agree / total:.1%})")
    for o in off:
        print("  differs:", o)


if __name__ == "__main__":
    main()
