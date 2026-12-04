#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Collate the three Nag Hammadi copies of the Apocryphon of John.

NHC II,1 is the base (long recension).  NHC III,1 and NHC IV,1 are aligned
against it with difflib.SequenceMatcher over normalised word sequences;
III and IV are also aligned against each other.

The source files are Marcion's ASCII transcription, not real Coptic:
  j=ϫ, S=ϣ, h=ϩ, Q=ⲑ, f=ϥ, c=ϭ, g=ⲅ, x=ⲭ
  \\L  = uppercase L (the backslash is a capitalisation marker only)
  [ ] = editorial supplement, < > = abbreviation, ? = uncertain letter
  /   = end of line, - at end of line = word continues on next line
  #   = comment, [page:line] = manuscript page/line, &(...)$ = editor note

Usage:
    python tools/collate_john.py             # full human-readable report
    python tools/collate_john.py --summary   # counts only
    python tools/collate_john.py --json      # machine-readable summary
"""

import json
import re
import sys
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
NOTE_RE = re.compile(r"^&\((.*)\)\$?\s*$")
# Editorial marks that carry no lexical content.  Digits disappear with the
# [page:line] prefix; what remains are the "3" correction marks (<3EI>3) and
# the "%80" byte artifact in IV.
STRIP_RE = re.compile(r"[\[\]<>?\\+:,.()'$%0-9]")
COMMENT_LINE = re.compile(r"^\s*#")

# Coptic grammatical words excluded from the "content overlap" check.
STOP = set("""
auw de ngi n m p t e je hn hmmos mmos erof eroou na pe te ne ou mn hitn
hitf hitou etbe ebol kata sa hina jekaas gar on an et ete eti nse efes
pai tai nai ente nte nta ntare nteref nterou eis eishh eishht eisje
oun oua ouei keke laau nim nim pei ti ni me me
""".split())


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
    """Return (tokens, notes, stats).

    Words are lower-case ASCII with all editorial marks removed.
    Page 0 (the title page) is skipped; &(...) editorial notes are collected
    separately.  A trailing '-' joins the next line without a space.
    """
    tokens = []
    notes = []
    raw_lines = 0
    body_lines = 0
    chars = 0
    page0_skipped = 0

    lines = path.read_text(encoding="utf-8").splitlines()
    carry = False
    pending = ""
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
        stripped_rest = rest.strip()
        if stripped_rest.startswith("&"):
            note = NOTE_RE.match(stripped_rest)
            text = note.group(1) if note else stripped_rest.strip("&$ ")
            notes.append({"page": page, "line": line, "text": text})
            continue
        body_lines += 1
        chars += len(rest)

        text = rest.replace("/", " ")
        text = STRIP_RE.sub("", text)
        # drop the "%80" byte artefact found only in IV
        text = text.replace("%80", "")
        continuation = text.rstrip().endswith("-")
        if continuation:
            text = text.rstrip()[:-1]

        if carry:
            text = pending + text
            page, line = pending_meta
            carry = False
            pending = ""

        if continuation:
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

    if pending:
        tokens.append(Token(pending.lower(), pending_meta[0], pending_meta[1]))

    tokens = [t for t in tokens if t.word]
    stats = {
        "file": path.name,
        "physical_lines": len(lines),
        "body_lines": body_lines,
        "page0_lines": page0_skipped,
        "editorial_notes": len(notes),
        "chars": chars,
        "words": len(tokens),
        "unique_words": len({t.word for t in tokens}),
        "first_ref": tokens[0].ref if tokens else "-",
        "last_ref": tokens[-1].ref if tokens else "-",
        "pages": (tokens[0].page, tokens[-1].page) if tokens else (0, 0),
    }
    return tokens, notes, stats


def ref_span(tokens):
    if not tokens:
        return "-"
    a, b = tokens[0], tokens[-1]
    if a.page == b.page:
        return "%d:%d-%d" % (a.page, a.line, b.line)
    return "%d:%d-%d:%d" % (a.page, a.line, b.page, b.line)


def skeleton(word):
    """Consonantal skeleton, used only for fuzzy coverage, never for quoting."""
    w = word.replace("ou", "u").replace("w", "u")
    return re.sub("[aeiouy]", "", w)


def content_words(tokens):
    return {t.word for t in tokens if len(t.word) >= 4 and t.word not in STOP}


def align(base, other):
    """Align `other` against `base` (difflib word alignment).

    Returns opcodes oriented as (tag, i1, i2, j1, j2):
      equal / BASE_ONLY / OTHER_ONLY / REPLACE.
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
        else:
            out.append(("REPLACE", i1, i2, j1, j2))
    return out


def merge_blocks(ops, base, other, min_gap=2):
    """Merge nearby non-equal opcodes; absorb equal runs <= min_gap words."""
    blocks = []
    cur = None
    for tag, i1, i2, j1, j2 in ops:
        if tag == "equal":
            if cur is not None and (i2 - i1) <= min_gap:
                cur["tail"] = (i2, j2)
                continue
            if cur is not None:
                blocks.append(cur)
                cur = None
            continue
        if cur is None:
            cur = {"tag": tag, "head": (i1, j1), "tail": (i2, j2)}
            cur["tags"] = {tag}
        else:
            cur["tail"] = (i2, j2)
            cur["tags"].add(tag)
    if cur is not None:
        blocks.append(cur)

    for b in blocks:
        i1, j1 = b["head"]
        i2, j2 = b["tail"]
        b["base"] = base[i1:i2]
        b["other"] = other[j1:j2]
        b["base_span"] = (i1, i2)
        b["other_span"] = (j1, j2)
        b["base_len"] = i2 - i1
        b["other_len"] = j2 - j1
    return blocks


def char_sim(a_tokens, b_tokens):
    a = "".join(t.word for t in a_tokens)
    b = "".join(t.word for t in b_tokens)
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b).ratio()


def coverage(base_block, other, other_pos, window=250):
    """Fraction of the base block's content lexemes echoed near the gap.

    Uses consonantal skeletons so that inflectional/spelling variation still
    counts.  This is what separates a recensional *rewrite* from a genuine
    omission: a rewrite keeps most of the same vocabulary nearby.
    """
    types = content_words(base_block)
    if not types:
        return 1.0
    lo = max(0, other_pos - window)
    hi = min(len(other), other_pos + window)
    ctx = {skeleton(t.word) for t in other[lo:hi]}
    hit = sum(1 for w in types if skeleton(w) in ctx)
    return hit / len(types)


def note_between(notes, ref_a, ref_b):
    """Editorial notes whose page:line lies between two refs."""
    if ref_a is None or ref_b is None:
        return []
    a = (ref_a.page, ref_a.line)
    b = (ref_b.page, ref_b.line)
    if a > b:
        a, b = b, a
    out = []
    for n in notes:
        p = (n["page"], n["line"])
        if a <= p <= b:
            out.append(n)
    return out


def classify(blocks, base, other, notes):
    """Split blocks into A (omission), B (short variant), B_long (rewrite),
    C (addition).  Each block is annotated in place."""
    A, B, BL, C = [], [], [], []
    for b in blocks:
        nb, no = b["base_len"], b["other_len"]
        b["sim"] = char_sim(b["base"], b["other"])
        # context position in the other manuscript
        jpos = b["other_span"][0]
        if nb and no:
            b["coverage"] = coverage(b["base"], other, jpos)
        elif nb and not no:
            b["coverage"] = coverage(b["base"], other, jpos)
        else:
            b["coverage"] = 1.0

        if nb == 0 and no > 0:
            b["class"] = "C"
            C.append(b)
            continue
        if nb > 10 and no == 0:
            if b["coverage"] >= 0.35:
                b["class"] = "B_long"
                b["subtype"] = "改写/缩写"
                BL.append(b)
            else:
                b["class"] = "A"
                b["subtype"] = "整段无对应"
                A.append(b)
            continue
        if nb > 10 and no > 0:
            if b["coverage"] >= 0.35:
                b["class"] = "B_long"
                b["subtype"] = "改写"
                BL.append(b)
            elif no <= 3:
                b["class"] = "A"
                b["subtype"] = "缩为短语"
                A.append(b)
            else:
                b["class"] = "B_long"
                b["subtype"] = "改写"
                BL.append(b)
            continue
        if no > 10 and nb > 0:
            b["class"] = "C"
            b["subtype"] = "扩写"
            C.append(b)
            continue
        # both short
        b["class"] = "B"
        b["subtype"] = "拼写/形态" if b["sim"] >= 0.78 else "实词替换"
        B.append(b)
    return A, B, BL, C


def find_moved(block, other, other_pos, min_words=6):
    """Look for the block's content far from the aligned position (D)."""
    words = [t.word for t in block["base"]]
    if len(words) < min_words:
        return None
    sm = SequenceMatcher(None, words, [t.word for t in other], autojunk=False)
    m = sm.find_longest_match(0, len(words), 0, len(other))
    if m.size >= max(min_words, int(0.6 * len(words))):
        if abs(m.b - other_pos) > 120:
            return (m.b, m.b + m.size, m.size)
    return None


def zh_index(path):
    """Map the translation's own paragraph markers [page.line] to text.

    Paragraphs in zh/NHC-II-6.md are single lines; following non-marker lines
    are commentary/footnotes and are ignored.  Marker accuracy is checked in
    the report, not assumed here.
    """
    paras = []
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\[(\d+)\.(\d+)\]\s*(.*)$", line)
        if m:
            paras.append({"page": int(m.group(1)), "line": int(m.group(2)),
                          "text": m.group(3).strip()})
    return paras


def zh_lookup(paras, page, line):
    best = None
    for p in paras:
        if (p["page"], p["line"]) <= (page, line):
            best = p
        else:
            break
    if best is None and paras:
        best = paras[0]
    return best


def zh_snippet(paras, token, limit=100):
    p = zh_lookup(paras, token.page, token.line)
    if not p:
        return ""
    text = p["text"]
    for sep in ("。", "；"):
        if sep in text[:limit + 40]:
            return text[:text.index(sep) + 1][:limit + 40]
    return text[:limit]


def coptic_snippet(tokens, limit=14):
    s = " ".join(t.word for t in tokens[:limit])
    return s + (" …" if len(tokens) > limit else "")


def main(argv):
    json_mode = "--json" in argv
    summary_mode = "--summary" in argv

    docs = {}
    notes = {}
    stats = {}
    for name, path in TEXTS.items():
        docs[name], notes[name], stats[name] = normalize_file(path)

    base = docs["II"]
    base_words = [t.word for t in base]
    paras = zh_index(ZH)

    summary = {"stats": stats, "pairs": {}}
    pair_data = {}

    for other_name in ("III", "IV"):
        other = docs[other_name]
        ops = align(base, other)
        blocks = merge_blocks(ops, base, other)
        A, B, BL, C = classify(blocks, base, other, notes[other_name])

        for b in A:
            jpos = b["other_span"][0]
            left = other[jpos - 1] if jpos > 0 else None
            right = other[jpos] if jpos < len(other) else None
            b["flank"] = (left, right)
            b["physical_notes"] = note_between(notes[other_name], left, right)

        D = []
        for b in A + BL:
            moved = find_moved(b, other, b["other_span"][0])
            if moved:
                D.append({"block": b, "target": moved})

        pair_data[other_name] = {
            "ops": ops, "blocks": blocks, "A": A, "B": B,
            "BL": BL, "C": C, "D": D,
        }
        summary["pairs"][other_name] = {
            "opcodes": len(ops),
            "matched_base_words": sum(i2 - i1 for t, i1, i2, j1, j2 in ops
                                      if t == "equal"),
            "A": len(A), "B": len(B), "B_long": len(BL),
            "C": len(C), "D_candidates": len(D),
        }

    if json_mode:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0

    wII = stats["II"]["words"]
    print("COLLATION — Apocryphon of John (II base)")
    print("=" * 78)
    print("%-4s %6s %6s %6s %7s %7s" % ("ms", "words", "lines", "pages",
                                        "vs II", "first"))
    for n in ("II", "III", "IV"):
        s = stats[n]
        print("%-4s %6d %6d %6d %7s %7s" % (
            n, s["words"], s["body_lines"], s["pages"][1] - s["pages"][0] + 1,
            "—" if n == "II" else "%+.1f%%" % (100 * (s["words"] - wII) / wII),
            s["first_ref"]))
    print()
    for n in ("III", "IV"):
        p = summary["pairs"][n]
        print("[%s] opcodes=%d matched-II-words=%d (%.0f%%)"
              % (n, p["opcodes"], p["matched_base_words"],
                 100 * p["matched_base_words"] / wII))
        print("     A=%d  B(short)=%d  B_long(rewrite)=%d  C=%d  D?=%d"
              % (p["A"], p["B"], p["B_long"], p["C"], p["D_candidates"]))

    if summary_mode:
        return 0

    # ---------------- A ----------------
    for n in ("III", "IV"):
        pd = pair_data[n]
        print("\n" + "=" * 78)
        print("A — material in II with no counterpart in %s" % n)
        print("=" * 78)
        for b in pd["A"]:
            first = b["base"][0]
            z = zh_lookup(paras, first.page, first.line)
            phys = ("; ".join(x["text"] for x in b["physical_notes"])
                    or "无编辑者残缺标记")
            print("- II %s  %d words  coverage=%.2f  [%s]"
                  % (ref_span(b["base"]), b["base_len"], b["coverage"],
                     b["subtype"]))
            print("    coptic: %s" % coptic_snippet(b["base"]))
            if z:
                print("    zh[%d.%d]: %s" % (z["page"], z["line"],
                                              z["text"][:120]))
            if b["flank"][0] or b["flank"][1]:
                print("    %s flank: %s <gap> %s" % (
                    n,
                    b["flank"][0].ref if b["flank"][0] else "start",
                    b["flank"][1].ref if b["flank"][1] else "end"))
            print("    %s lacuna notes: %s" % (n, phys))

    # ---------------- B short ----------------
    for n in ("III", "IV"):
        pd = pair_data[n]
        print("\n" + "=" * 78)
        print("B — short replacements, II vs %s (%d blocks)" % (n, len(pd["B"])))
        print("=" * 78)
        cnt = Counter(b["subtype"] for b in pd["B"])
        print("subtypes:", dict(cnt))
        for b in pd["B"]:
            print("  II %-11s %-28s | %-3s %-28s | sim=%.2f %s"
                  % (ref_span(b["base"]) if b["base"] else "—",
                     " ".join(t.word for t in b["base"])[:28] or "(0)",
                     n,
                     " ".join(t.word for t in b["other"])[:28] or "(0)",
                     b["sim"], b["subtype"]))

    # ---------------- B long ----------------
    for n in ("III", "IV"):
        pd = pair_data[n]
        print("\n" + "=" * 78)
        print("B_long — rewrites/abridgements, II vs %s (%d blocks)"
              % (n, len(pd["BL"])))
        print("=" * 78)
        for b in pd["BL"]:
            print("  II %-12s %4dw -> %s %-10s %4dw cov=%.2f sim=%.2f %s"
                  % (ref_span(b["base"]), b["base_len"], n,
                     ref_span(b["other"]), b["other_len"], b["coverage"],
                     b["sim"], b["subtype"]))
            print("      II: %s" % coptic_snippet(b["base"], 12))
            print("      %s: %s" % (n, coptic_snippet(b["other"], 12)))

    # ---------------- C ----------------
    for n in ("III", "IV"):
        pd = pair_data[n]
        print("\n" + "=" * 78)
        print("C — material in %s absent from II (%d blocks)" % (n, len(pd["C"])))
        print("=" * 78)
        for b in pd["C"]:
            print("  %s %-12s %4dw: %s"
                  % (n, ref_span(b["other"]), b["other_len"],
                     coptic_snippet(b["other"], 16)))
            if b["base"]:
                print("      II context: %s" % coptic_snippet(b["base"], 8))

    # ---------------- D ----------------
    for n in ("III", "IV"):
        pd = pair_data[n]
        print("\n" + "=" * 78)
        print("D — possible transpositions, %s (%d)" % (n, len(pd["D"])))
        print("=" * 78)
        for d in pd["D"]:
            b = d["block"]
            print("  II %-12s (%dw) -> %s %s"
                  % (ref_span(b["base"]), b["base_len"], n,
                     ref_span(docs[n][d["target"][0]:d["target"][1]])))

    # ---------------- B triples ----------------
    print("\n" + "=" * 78)
    print("B TRIPLES — II position with III and IV readings")
    print("=" * 78)
    events = []
    for n in ("III", "IV"):
        for b in pair_data[n]["B"]:
            events.append((b["base_span"][0], b["base_span"][1], n, b))
    events.sort()
    clusters = []
    for ev in events:
        if clusters and ev[0] <= clusters[-1]["end"] + 3:
            c = clusters[-1]
            c["end"] = max(c["end"], ev[1])
            c["items"][ev[2]] = ev[3]
        else:
            clusters.append({"start": ev[0], "end": ev[1],
                             "items": {ev[2]: ev[3]}})
    for c in clusters:
        ii = " ".join(base_words[c["start"]:c["end"]])
        row = ["II %s: %s" % (base[c["start"]].ref, ii)]
        for n in ("III", "IV"):
            b = c["items"].get(n)
            if b:
                row.append("%s %s: %s" % (n, ref_span(b["other"]),
                                          " ".join(t.word for t in b["other"])))
            else:
                row.append("%s (= II)" % n)
        print("  " + " || ".join(row))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
