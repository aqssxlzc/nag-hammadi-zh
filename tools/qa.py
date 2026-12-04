#!/usr/bin/env python3
"""质检：篇目覆盖、译文结构、则数与字数。

用法：
    python -I tools/qa.py zh
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CN = re.compile(r"[一-鿿]")


def cn_chars(s):
    return len(CN.findall(s))


def main(zdir):
    zh = ROOT / zdir
    index = json.loads((ROOT / "src" / "index.json").read_text(encoding="utf-8"))
    files = sorted(p for p in zh.glob("NHC-*.md"))
    done = {p.stem: p for p in files}

    print(f"篇目总数 {len(index)}，已译 {len(done)}")
    missing = [t for t in index if t["file"].split(".")[0] not in done]
    for t in missing:
        print(f"  未译  NHC {t['codex']},{t['ord']}  {t['zh']}")

    total = 0
    problems = 0
    for p in files:
        text = p.read_text(encoding="utf-8")
        n = cn_chars(text)
        total += n
        has_title = text.lstrip().startswith("# ")
        has_body = "## 译文" in text
        logia = len(re.findall(r"^### 第[一二三四五六七八九十百零]+则", text, re.M))
        flags = []
        if not has_title:
            flags.append("缺标题")
        if not has_body:
            flags.append("缺译文节")
        if p.stem == "NHC-II-7" and logia != 114:
            flags.append(f"则数={logia}（应为 114）")
        if n < 200:
            flags.append("过短")
        if flags:
            problems += len(flags)
        print(f"  {p.stem:<12} {n:>7} 字  则={logia:<3} {'；'.join(flags)}")

    # 注号连续性
    for p in files:
        text = p.read_text(encoding="utf-8")
        marks = sorted({int(m) for m in re.findall(r"\[\^(\d+)\]", text)})
        if marks and marks != list(range(1, len(marks) + 1)):
            print(f"  注号不连续：{p.name} -> {marks}")
            problems += 1

    print(f"\n合计 {total:,} 汉字；问题 {problems} 处")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "zh"))
