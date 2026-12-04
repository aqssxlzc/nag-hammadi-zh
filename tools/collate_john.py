#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Collate the three Nag Hammadi copies of the Apocryphon of John.

NHC II,1 (long recension) is the base.  NHC III,1 and NHC IV,1 are aligned
against it with difflib.SequenceMatcher over normalised word sequences.

The source files are Marcion's ASCII transcription, not real Coptic:
  j=S, S=c, h=H, Q=T, f=F, c=C, g=G, x=K   (see each file's header)
  \\L  = uppercase L (the backslash is a capitalisation marker only)
  [ ] = editorial supplement, < > = abbreviation, ? = uncertain letter
  /   = end of line, - at end of line = word continues on next line
  #   = comment, [page:line] = manuscript page/line, #digits = editor mark

Usage:
    python tools/collate_john.py            # human-readable report
    python tools/collate_john.py --json     # machine-readable summary
"""

import json
import re
import sys
import unicodedata
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXTS = {
    "II": ROOT / "src/texts/NHC-II-6.coptic.txt",
    "III": ROOT / "src/texts/NHC-III-13.coptic.txt",
    "IV": ROOT / "src/texts/NHC-IV-18.coptic.txt",
}
ZH = ROOT / "zh/NHC-II-6.md"

PAGE_RE = re.compile(r"^\[(\d+):(\d+)\]\s?(.*)$")
# Markers that carry no lexical content.  Note: digits disappear together
# with the [page:line] prefix; the only digits left are the "3" correction
# marks (<3EI>3) and the "1" title-page marks.
STRIP_RE = re.compile(r"[\[\]<>?\\+:,.()'$%0-9]")
COMMENT_LINE = re.compile(r"^\s*#")
EDITORIAL_NOTE = re.compile(r"^\s*&")


class Token:
    __slots__ = ("word", "page", "line")

    def __init__(self, word, page, line):
        self.word = word
        self.page = page
        self.line = line

    @property
    def ref(self):
        return "%d:%d" % (self.page, self.line)


def normalize_file(path):
    """Return (tokens, stats).

    Token words are lower-case ASCII with all editorial marks removed.
    Page 0 (title page) is skipped; editorial notes (&(...)) are skipped.
    A trailing '-' joins the next line without a space.
    """
    tokens = []
    raw_lines = 0
    body_lines = 0
    chars = 0
    page0_skipped = 0
    notes_skipped = 0

    lines = path.read_text(encoding="utf-8").splitlines()
    carry = False          # previous line ended with '-'
    pending = ""           # accumulated text for a split word
    pending_meta = None

    for raw in lines:
        if COMMENT_LINE.match(raw):
            continue
        m = PAGE_RE.match(raw)
        if not m:
            continue
        page, line, rest = int(m.group(1)), int(m.group(2)), m.group(3)
        raw_lines += 1
        if page == 0:
            page0_skipped += 1
            continue
        if EDITORIAL_NOTE.match(rest):
            notes_skipped += 1
            continue
        body_lines += 1
        chars += len(rest)

        text = rest
        # '/' is a line-end separator -> space
        text = text.replace("/", " ")
        # strip editorial brackets/marks but keep their content
        text = STRIP_RE.sub("", text)
        text = unicodedata.normalize("NFKD", text)
        text = "".join(ch for ch in text if ord(ch) < 128)

        continuation = text.rstrip().endswith("-")
        if continuation:
            text = text.rstrip()[:-1]

        if carry:
            # join to the word carried from the previous line
            text = pending + text
            page, line = pending_meta
            carry = False
            pending = ""

        if continuation:
            # the final chunk stays incomplete until the next line arrives
            # (split on last whitespace)
            stripped = text.rstrip()
            if " " in stripped:
                head, tail = stripped.rsplit(None, 1)
                for w in head.split():
                    tokens.append(Token(w.lower(), page, line))
                pending = tail
            else:
                pending = stripped
            pending_meta = (page, line)
            carry = True
            continue

        for w in text.split():
            tokens.append(Token(w.lower(), page, line))

    # flush a dangling continuation, if any
    if pending:
        tokens.append(Token(pending.lower(), pending_meta[0], pending_meta[1]))

    # drop empty tokens produced by bracketed lacunae
    tokens = [t for t in tokens if t.word]

    stats = {
        "file": path.name,
        "physical_lines": len(lines),
        "body_lines": body_lines,
        "page0_lines": page0_skipped,
        "editorial_notes": notes_skipped,
        "chars": chars,
        "words": len(tokens),
        "unique_words": len({t.word for t in tokens}),
    }
    return tokens, stats


def ref_span(tokens):
    if not tokens:
        return "-"
    a, b = tokens[0], tokens[-1]
    if a.page == b.page:
        return "%d:%d-%d" % (a.page, a.line, b.line)
    return "%d:%d-%d:%d" % (a.page, a.line, b.page, b.line)


def align(base, other):
    """Align other (III/IV) against base (II).

    Returns opcodes oriented as (tag, i1, i2, j1, j2) where i indexes base
    and j indexes other, with tags renamed into base-centric terms:
      equal        same words
      BOTH_REPLACE both sides have a short different block
      BASE_ONLY    words present in base, absent in other (candidate A)
      OTHER_ONLY   words present in other, absent in base   (candidate C)
    """
    sm = SequenceMatcher(None, [t.word for t in base],
                         [t.word for t in other], autojunk=False)
    out = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            out.append(("equal", i1, i2, j1, j2))
        elif tag == "delete":
            out.append(("BASE_ONLY", i1, i2, j1, j2))
        elif tag == "insert":
            out.append(("OTHER_ONLY", i1, i2, j1, j2))
        else:  # replace
            out.append(("REPLACE", i1, i2, j1, j2))
    return out


def merge_blocks(ops, base, other, min_gap=4):
    """Merge nearby non-equal opcodes into contiguous variant blocks.

    Small equal runs inside a variant run (<= min_gap words) are absorbed so
    that a single ancient rewrite is not split into dozens of micro-edits.
    Returns list of dicts with base/other index spans.
    """
    blocks = []
    cur = None
    for tag, i1, i2, j1, j2 in ops:
        if tag == "equal":
            n = i2 - i1
            if cur is not None and n <= min_gap:
                cur["tail"] = (i2, j2)
                continue
            if cur is not None:
                blocks.append(cur)
                cur = None
            continue
        if cur is None:
            cur = {"tag": tag, "head": (i1, j1), "tail": (i2, j2)}
        else:
            # keep the strongest tag present
            cur["tail"] = (i2, j2)
    if cur is not None:
        blocks.append(cur)
    for b in blocks:
        i1, j1 = b["head"]
        i2, j2 = b["tail"]
        b["base"] = base[i1:i2]
        b["other"] = other[j1:j2]
        b["base_span"] = (i1, i2)
        b["other_span"] = (j1, j2)
    return blocks


def classify(blocks, other_name):
    """Split merged blocks into A/B/C/D by simple structural rules."""
    A, B, C = [], [], []
    for b in blocks:
        nb, no = len(b["base"]), len(b["other"])
        if nb and no == 0 and nb > 10:
            b["class"] = "A"
            A.append(b)
        elif nb == 0 and no > 0:
            b["class"] = "C"
            C.append(b)
        elif nb and no and nb < 10 and no < 10:
            b["class"] = "B"
            B.append(b)
        elif nb > no and nb > 10:
            b["class"] = "A"
            A.append(b)
        else:
            b["class"] = "B"
            B.append(b)
    return A, B, C


def find_moved(block, base, other, ops):
    """Heuristic D detection for a base-only block.

    If >=60% of the block reappears as a contiguous run in `other` far from
    the aligned position, report the far span as a possible transposition.
    """
    words = [t.word for t in block["base"]]
    if len(words) < 6:
        return None
    sm = SequenceMatcher(None, words, [t.word for t in other], autojunk=False)
    m = sm.find_longest_match(0, len(words), 0, len(other))
    if m.size >= max(6, int(0.6 * len(words))):
        j1, j2 = m.b, m.b + m.size
        aligned_j = block["other_span"][0]
        if abs(j1 - aligned_j) > 40:
            return (j1, j2, m.size)
    return None


def zh_index(path):
    """Map paragraph markers [page.line] to Chinese text."""
    paras = []
    cur = None
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\[(\d+)\.(\d+)\]\s*(.*)$", line)
        if m:
            if cur:
                paras.append(cur)
            cur = {"page": int(m.group(1)), "line": int(m.group(2)),
                   "text": m.group(3).strip()}
        elif cur and line.strip():
            cur["text"] += line.strip()
    if cur:
        paras.append(cur)
    return paras


def zh_lookup(paras, page, line):
    """Nearest paragraph at or before manuscript page:line."""
    best = None
    for p in paras:
        if (p["page"], p["line"]) <= (page, line):
            best = p
        else:
            break
    if best is None and paras:
        best = paras[0]
    return best


def snippet(tokens, limit=12):
    return " ".join(t.word for t in tokens[:limit]) + (
        " ..." if len(tokens) > limit else "")


def main(argv):
    json_mode = "--json" in argv
    docs = {}
    for name, path in TEXTS.items():
        docs[name], docs[name + "_stats"] = normalize_file(path)

    base = docs["II"]
    paras = zh_index(ZH)

    summary = {"stats": {n: docs[n + "_stats"] for n in ("II", "III", "IV")},
               "pairs": {}}

    for other_name in ("III", "IV"):
        other = docs[other_name]
        ops = align(base, other)
        blocks = merge_blocks(ops, base, other)
        A, B, C = classify(blocks, other_name)
        D = []
        for b in A:
            moved = find_moved(b, base, other, ops)
            if moved:
                D.append((b, moved))
        summary["pairs"][other_name] = {
            "opcodes": len(ops),
            "blocks": len(blocks),
            "A": len(A), "B": len(B), "C": len(C), "D_candidates": len(D),
        }
        if not json_mode:
            print("\n" + "=" * 78)
            print("II vs %s  —  %d opcodes, %d merged variant blocks"
                  % (other_name, len(ops), len(blocks)))
            print("  A (base-only >10w): %d   B (short replace): %d   "
                  "C (other-only): %d   D candidates: %d"
                  % (len(A), len(B), len(C), len(D)))
            print("=" * 78)
            print("\n-- A: passages in II absent from %s --" % other_name)
            for b in A:
                z = zh_lookup(paras, b["base"][0].page, b["base"][0].line)
                print("  II %-12s %4dw | %s" % (ref_span(b["base"]),
                                                len(b["base"]), snippet(b["base"])))
                if z:
                    print("      zh[%d.%d]: %s" % (z["page"], z["line"],
                                                   z["text"][:80]))
            print("\n-- B: short replacements (II -> %s) --" % other_name)
            for b in B[:400]:
                print("  II %-10s  %-22s -> %s"
                      % (ref_span(b["base"]) if b["base"] else b["other"][0].ref,
                         " ".join(t.word for t in b["base"])[:40] or "(0)",
                         " ".join(t.word for t in b["other"])[:40] or "(0)"))
            print("\n-- C: material in %s absent from II --" % other_name)
            for b in C[:400]:
                print("  %s %-10s %4dw | %s" % (other_name,
                                                ref_span(b["other"]),
                                                len(b["other"]),
                                                snippet(b["other"])))
            if D:
                print("\n-- D: possible transpositions --")
                for b, mv in D:
                    print("  II %-12s (%dw) re-appears at %s %s"
                          % (ref_span(b["base"]), len(b["base"]),
                             other_name, ref_span(other[mv[0]:mv[1]])))
            # size distribution of B blocks, useful for the write-up
            sizes = Counter(len(b["base"]) for b in B)
            print("\n  B size histogram (base words):",
                  dict(sorted(sizes.items())))

    if json_mode:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print("\n" + "=" * 78)
        print("STATISTICS")
        for n in ("II", "III", "IV"):
            s = docs[n + "_stats"]
            print("  %-4s lines=%4d body=%4d words=%5d unique=%5d chars=%6d"
                  % (n, s["physical_lines"], s["body_lines"], s["words"],
                     s["unique_words"], s["chars"]))
        wII, wIII, wIV = (docs[n + "_stats"]["words"] for n in ("II", "III", "IV"))
        print("  III relative to II: %+.1f%% words" % (100 * (wIII - wII) / wII))
        print("  IV  relative to II: %+.1f%% words" % (100 * (wIV - wII) / wII))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
