#!/usr/bin/env python3
"""从 CopticScriptorium 的 TEI 提取《多马福音》各则文本（仅用于分则边界核对）。"""
import html
import json
import re
import sys
from pathlib import Path


def strip_tags(s):
    s = re.sub(r"<lb[^>]*/>", " ", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = html.unescape(s)
    return re.sub(r"\s+", " ", s).strip()


def main(src, out):
    x = Path(src).read_text(encoding="utf-8")
    body = x[x.find("<body"):]
    # 每个 div1 n="整段" 切出来
    parts = re.split(r'<div1 n="(\d+)">', body)
    logia = {}
    for i in range(1, len(parts), 2):
        n = int(parts[i])
        seg = parts[i + 1].split("<div1")[0]
        logia[str(n)] = strip_tags(seg)
    Path(out).write_text(json.dumps(logia, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"logia={len(logia)} range={min(logia)}..{max(logia)}")
    for n in ("0", "1", "2", "114"):
        if n in logia:
            print(n, ":", logia[n][:120])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
