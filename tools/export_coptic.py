#!/usr/bin/env python3
"""把 Marcion 的 NagHammadi.msql 导出为按论文分卷的文本文件。

用法：python -I tools/export_coptic.py src/NagHammadi.msql.bz2 src/texts
"""
import bz2
import json
import re
import sys
from pathlib import Path

STMT_SEP = ";;;***;;;"

# 篇目中文名（译文标题以 glossary / notes/index.json 为准）
ZH = {
    101: "使徒保罗的祈祷", 102: "雅各密传", 103: "真理福音", 104: "论复活",
    105: "三部训言", 106: "约翰密传（II）", 107: "多马福音", 108: "腓力福音",
    109: "掌权者的本质", 110: "论世界的起源", 111: "灵魂诠释", 112: "多马之争",
    113: "约翰密传（III）", 114: "埃及人福音", 115: "蒙福的欧格诺斯托斯",
    116: "耶稣基督的智慧", 117: "救主的对话", 118: "约翰密传（IV）",
    119: "埃及人福音（IV）", 120: "蒙福的欧格诺斯托斯（V）", 121: "保罗启示录",
    122: "雅各启示录（一）", 123: "雅各启示录（二）", 124: "亚当启示录",
    125: "彼得与十二使徒行传", 126: "雷霆，完美的智性", 127: "权威的教导",
    128: "我们大能者的观念", 129: "柏拉图《理想国》588A–589B", 130: "论第八与第九",
    131: "感恩祈祷", 132: "阿斯克勒庇俄斯 21–29", 133: "闪的复述",
    134: "伟大的塞特第二篇论文", 135: "彼得启示录", 136: "西尔瓦努斯的教导",
    137: "塞特的三根石柱", 138: "佐斯特里亚诺斯", 139: "彼得致腓力书信",
    140: "麦基洗德", 141: "诺雷亚的思想", 142: "真理的见证",
    143: "马尔萨内斯", 144: "残片（X）", 145: "知识的诠释",
    146: "瓦伦廷派讲章", 147: "论膏抹", 148: "论洗礼 A", 149: "论洗礼 B",
    150: "论圣餐 A", 151: "论圣餐 B", 152: "阿洛格尼斯", 153: "许普西弗罗涅",
    154: "残片（XI）", 155: "塞克斯图斯箴言", 156: "真理福音（XII）",
    157: "残片（XII）", 158: "三形首生的普罗特诺亚", 159: "论世界的起源（XIII 节选）",
}

ROMAN = {1: "I", 2: "II", 3: "III", 4: "IV", 5: "V", 6: "VI",
         7: "VII", 8: "VIII", 9: "IX", 10: "X", 11: "XI", 12: "XII", 13: "XIII"}


def split_statements(text):
    out, buf, i, n = [], [], 0, len(text)
    in_str = False
    while i < n:
        ch = text[i]
        if in_str:
            if ch == "\\" and i + 1 < n:
                buf.append(ch); buf.append(text[i + 1]); i += 2; continue
            if ch == "'":
                in_str = False
            buf.append(ch)
        else:
            if ch == "'":
                in_str = True; buf.append(ch)
            elif text.startswith(STMT_SEP, i):
                out.append("".join(buf)); buf = []; i += len(STMT_SEP); continue
            else:
                buf.append(ch)
        i += 1
    if "".join(buf).strip():
        out.append("".join(buf))
    return out


def unescape(body):
    out, i, n = [], 0, len(body)
    esc = {"n": "\n", "t": "\t", "r": "\r", "0": "\0",
           "\\": "\\", "'": "'", '"': '"'}
    while i < n:
        if body[i] == "\\" and i + 1 < n:
            out.append(esc.get(body[i + 1], body[i + 1])); i += 2
        else:
            out.append(body[i]); i += 1
    return "".join(out)


def parse_rows(stmt):
    m = re.match(r"\s*insert into `(\w+)` \(([^)]*)\) values\s*(.*)$", stmt, re.S)
    if not m:
        return None, []
    table, cols_raw, values_raw = m.group(1), m.group(2), m.group(3)
    cols = [c.strip().strip("`") for c in cols_raw.split(",")]
    rows, i, n = [], 0, len(values_raw)
    while i < n:
        while i < n and values_raw[i] in " ,\n\t":
            i += 1
        if i >= n or values_raw[i] != "(":
            break
        i += 1
        vals, cur = [], []
        while i < n:
            ch = values_raw[i]
            if ch == "'":
                start = i; i += 1
                while i < n:
                    if values_raw[i] == "\\":
                        i += 2; continue
                    if values_raw[i] == "'":
                        i += 1; break
                    i += 1
                cur.append(values_raw[start + 1:i - 1])
                continue
            if ch == ",":
                vals.append("".join(cur)); cur = []; i += 1; continue
            if ch == ")":
                vals.append("".join(cur)); cur = []; i += 1; break
            cur.append(ch); i += 1
        rows.append(dict(zip(cols, vals)))
    return table, rows


def codex_of(name):
    m = re.search(r"codex\s+([IVX]+)", name, re.I)
    return m.group(1) if m else "BG"


def slug(name):
    s = re.sub(r"^\(\s*codex\s+[IVX]+\s*\)\s*", "", name, flags=re.I)
    s = re.sub(r"[^A-Za-z0-9]+", "-", s).strip("-").lower()
    return s or "fragment"


def main(src, outdir):
    raw = bz2.open(src, "rb").read().decode("utf-8", errors="replace")
    books, library = {}, []
    for stmt in split_statements(raw):
        table, rows = parse_rows(stmt)
        if table == "library_book":
            for r in rows:
                books[int(r["id"])] = r
        elif table == "library":
            library.extend(rows)
    for r in library:
        r["text"] = unescape(r["text"])
        r["chapter"] = int(r["chapter"]); r["verse"] = int(r["verse"])
        r["book"] = int(r["book"])

    out = Path(outdir); out.mkdir(parents=True, exist_ok=True)
    index = []
    for bid, b in sorted(books.items(), key=lambda kv: int(kv[1]["ord"])):
        codex = codex_of(b["name"])
        rows = sorted((r for r in library if r["book"] == bid),
                      key=lambda r: (r["chapter"], r["verse"]))
        fname = f"NHC-{codex}-{b['ord']}.coptic.txt".replace("--", "-")
        lines = [
            f"# {b['name']}",
            f"# NHC {codex}, ord {b['ord']}  —  {ZH.get(bid, '')}",
            "# 底本：Marcion (Milan Konvicka), NagHammadi.msql, GPL v2",
            "# 标记：[page:line] 为抄本页码/行；'/' 为行末；'-' 为跨行连写；"
            "'?' 为存疑字母；'[...]' 为校补；'<...>' 为缩写。",
            "",
        ]
        for r in rows:
            lines.append(f"[{r['chapter']}:{r['verse']}] {r['text']}")
        (out / fname).write_text("\n".join(lines) + "\n", encoding="utf-8")
        index.append({
            "id": bid, "codex": codex, "ord": int(b["ord"]),
            "en": b["name"], "zh": ZH.get(bid, ""),
            "rows": len(rows), "file": fname,
            "chars": sum(len(r["text"]) for r in rows),
        })
    (out.parent / "index.json").write_text(
        json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"exported {len(index)} texts -> {out}")
    print(f"total chars {sum(i['chars'] for i in index):,}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
