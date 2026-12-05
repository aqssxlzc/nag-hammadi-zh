#!/usr/bin/env python3
"""生成静态站，体例仿《联邦党人文集》：
连续编号的篇目、分卷目录、每篇独立页面、页脚前后导航。

用法：python -I -X utf8 tools/build_site.py
输出：site/
"""
import html
import re
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent.parent
ZH = ROOT / "zh"
DOCS = ROOT / "docs"
SITE = ROOT / "site"

TITLE = "拿戈玛第文库"
SUBTITLE = "科普特语文献汉译"

CODEX_ORDER = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII",
               "IX", "X", "XI", "XII", "XIII"]
CODEX_NAME = {
    "I": "抄本一", "II": "抄本二", "III": "抄本三", "IV": "抄本四",
    "V": "抄本五", "VI": "抄本六", "VII": "抄本七", "VIII": "抄本八",
    "IX": "抄本九", "X": "抄本十", "XI": "抄本十一", "XII": "抄本十二",
    "XIII": "抄本十三",
}
CN = "零一二三四五六七八九"


def cn_num(n: int) -> str:
    """1 → 一，12 → 十二，50 → 五十"""
    if n < 10:
        return CN[n]
    if n < 20:
        return "十" + (CN[n - 10] if n > 10 else "")
    tens, ones = divmod(n, 10)
    return CN[tens] + "十" + (CN[ones] if ones else "")


MD_EXT = ["extra", "toc", "sane_lists", "footnotes"]

CSS = """
:root {
  --paper: #fbfaf7;
  --ink: #1d1d1b;
  --ink-2: #4a4a46;
  --ink-3: #7a7a74;
  --rule: #d8d5cd;
  --rule-2: #b9b5aa;
  --accent: #8a3324;
  --measure: 34rem;
}
* { box-sizing: border-box; }
html { font-size: 17px; }
body {
  margin: 0;
  background: var(--paper);
  color: var(--ink);
  font-family: "Noto Serif CJK SC", "Source Han Serif SC", "Songti SC",
               "SimSun", "Georgia", serif;
  line-height: 1.9;
  letter-spacing: .01em;
}
a { color: var(--accent); text-decoration: none; }
a:hover { text-decoration: underline; text-underline-offset: .2em; }
.wrap { max-width: var(--measure); margin: 0 auto; padding: 0 1.25rem; }
header.site {
  border-bottom: 1px solid var(--rule);
  padding: 1.1rem 0 .9rem;
  margin-bottom: 2.4rem;
}
header.site .wrap { display: flex; align-items: baseline; gap: 1rem; }
header.site .brand { font-size: 1.05rem; letter-spacing: .08em; color: var(--ink); }
header.site nav { margin-left: auto; font-size: .85rem; color: var(--ink-3); }
header.site nav a { color: var(--ink-3); margin-left: 1rem; }
h1 { font-size: 1.55rem; line-height: 1.45; margin: 0 0 .6rem; font-weight: 600; }
h2 { font-size: 1.12rem; margin: 2.6rem 0 .9rem; padding-top: 1.4rem;
     border-top: 1px solid var(--rule); font-weight: 600; }
h3 { font-size: 1rem; margin: 1.8rem 0 .6rem; font-weight: 600; color: var(--ink-2); }
p { margin: 0 0 1.05rem; }
p.lead { color: var(--ink-2); }
blockquote {
  margin: 1.3rem 0; padding: .1rem 0 .1rem 1.1rem;
  border-left: 2px solid var(--rule-2); color: var(--ink-2);
}
blockquote p { margin: 0 0 .5rem; }
ul, ol { margin: 0 0 1.05rem 1.3rem; padding: 0; }
li { margin: .3rem 0; }
table { border-collapse: collapse; width: 100%; margin: 1.4rem 0; font-size: .9rem; }
th, td { border-bottom: 1px solid var(--rule); padding: .62rem .55rem; text-align: left;
         vertical-align: top; }
th { font-weight: 600; border-bottom: 1px solid var(--rule-2); color: var(--ink-2);
     font-size: .82rem; letter-spacing: .04em; }
td { color: var(--ink-2); }
code { font-family: "Noto Sans Mono CJK SC", ui-monospace, monospace; font-size: .86em;
       padding: 0 .12em; color: var(--ink-2); }
hr { border: 0; border-top: 1px solid var(--rule); margin: 2.4rem 0; }
.small { font-size: .82rem; color: var(--ink-3); }
.center { text-align: center; }

/* 目录 */
.toc h2 { border-top: 0; padding-top: 0; margin-top: 2rem;
          font-size: .82rem; letter-spacing: .12em; color: var(--ink-3); font-weight: 400; }
.toc ol { list-style: none; margin: 0; padding: 0; }
.toc li { border-bottom: 1px solid var(--rule); padding: .62rem 0;
          display: flex; gap: .9rem; align-items: baseline; }
.toc li a { color: var(--ink); }
.toc li .no { color: var(--ink-3); font-size: .8rem; min-width: 3.4rem;
              font-variant-numeric: tabular-nums; }
.toc li .t { flex: 1; }

/* 篇目页 */
.piece .codex { font-size: .8rem; letter-spacing: .12em; color: var(--ink-3);
                margin-bottom: .5rem; }
.piece h1 { margin-bottom: 1.4rem; }
.piece h2 { margin-top: 2.4rem; }

/* 题解 / 译文 / 注释：小标签 + 题解底线，三段界线分明 */
.piece .summary { margin: 0 0 2.6rem; padding: 0 0 1.7rem;
                  border-bottom: 1px solid var(--rule-2);
                  color: var(--ink-2); font-size: .95rem; }
.piece .summary p { margin-bottom: .85rem; }
.piece .summary p:last-child { margin-bottom: 0; }
.piece .verse p { text-indent: 1.6em; }
.piece .verse p:last-child { margin-bottom: 1.6rem; }
.piece .notes { margin-top: 1.2rem; }
.piece .notes p { font-size: .9rem; color: var(--ink-2); text-indent: 0; }
.piece .notes .footnote > hr { display: none; }
/* 放在正文规则之后，压过 .verse p / .notes p 的缩进与字号 */
.piece p.block-label { margin: 0 0 .7rem; font-size: .78rem; letter-spacing: .18em;
                       color: var(--ink-3); font-weight: 400; text-indent: 0; }
nav.pager { margin: 3rem 0 1rem; padding-top: 1.2rem; border-top: 1px solid var(--rule);
            display: flex; justify-content: space-between; font-size: .88rem; }
nav.pager a { color: var(--ink-3); }
footer.site { border-top: 1px solid var(--rule); margin-top: 3rem; padding: 1.2rem 0 2rem;
              font-size: .8rem; color: var(--ink-3); }
footer.site .wrap { display: flex; justify-content: space-between; gap: 1rem; flex-wrap: wrap; }
"""



REPO = "https://github.com/aqssxlzc/nag-hammadi-zh/blob/master"


def fix_links(html_text: str) -> str:
    """把文档里的 .md 相对链接转成站点链接；无对应页面的转 GitHub。"""
    site_pages = {
        "glossary.md": "glossary.html",
        "../glossary.md": "glossary.html",
        "guide.md": "guide.html",
        "../guide.md": "guide.html",
        "term-index.md": "term-index.html",
        "../term-index.md": "term-index.html",
        "variants-and-fragments.md": "variants.html",
        "../variants-and-fragments.md": "variants.html",
        "docs/guide.md": "guide.html",
        "docs/term-index.md": "term-index.html",
        "docs/variants-and-fragments.md": "variants.html",
    }
    for md, web in site_pages.items():
        html_text = html_text.replace(f'href="{md}"', f'href="{web}"')
    for md in ["guide-history.md", "guide-deep-read.md", "guide-scholarship.md"]:
        html_text = html_text.replace(f'href="../{md}"', f'href="{REPO}/docs/{md}"')
        html_text = html_text.replace(f'href="{md}"', f'href="{REPO}/docs/{md}"')
    return html_text

def md_to_html(text: str) -> str:
    return markdown.markdown(text, extensions=MD_EXT)


def page(title: str, body: str, prefix: str = "") -> str:
    return f"""<!doctype html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<link rel="stylesheet" href="{prefix}style.css">
</head>
<body>
<header class="site"><div class="wrap">
  <a class="brand" href="{prefix}index.html">{TITLE}</a>
  <nav>
    <a href="{prefix}index.html">目录</a>
    <a href="{prefix}guide.html">导读</a>
    <a href="{prefix}glossary.html">译名</a>
  </nav>
</div></header>
<main class="wrap">
{body}
</main>
<footer class="site"><div class="wrap">
  <span>{TITLE} · {SUBTITLE} · 五十篇全译</span>
  <span>底本：Marcion 科普特语转写 · 经文语体</span>
</div></footer>
</body>
</html>
"""


def collect():
    pieces = []
    for p in sorted(ZH.glob("NHC-*.md")):
        m = re.match(r"NHC-([IVX]+)-(\d+)\.md", p.name)
        if not m:
            continue
        pieces.append({
            "codex": m.group(1),
            "ord": int(m.group(2)),
            "path": p,
            "stem": p.stem,
            "text": p.read_text(encoding="utf-8"),
        })
    pieces.sort(key=lambda x: (CODEX_ORDER.index(x["codex"]), x["ord"]))
    for i, pc in enumerate(pieces, 1):
        pc["no"] = i
        m = re.match(r"#\s*(.+?)\s*$", pc["text"], flags=re.M)
        pc["name"] = m.group(1) if m else pc["stem"]
    return pieces


def split_piece(text: str):
    """拆出题解 / 译文 / 注释三段。"""
    t = re.sub(r"^#\s*.+?$", "", text, count=1, flags=re.M)
    t = re.sub(r"^>[^\n]*$", "", t, flags=re.M)  # 去掉底本说明引文
    parts = re.split(r"^##\s*(题解|译文|注释)\s*$", t, flags=re.M)
    out = {}
    for i in range(1, len(parts), 2):
        out[parts[i]] = parts[i + 1]
    # 译文末尾的分节线由页面排版负责，不留在正文里
    if "译文" in out:
        out["译文"] = re.sub(r"\s*\n-{3,}\s*$", "\n", out["译文"])
    return out


def build():
    SITE.mkdir(exist_ok=True)
    (SITE / "texts").mkdir(exist_ok=True)
    (SITE / "style.css").write_text(CSS, encoding="utf-8")

    pieces = collect()

    # —— 首页：目录 ——
    by_codex = {}
    for pc in pieces:
        by_codex.setdefault(pc["codex"], []).append(pc)

    toc_html = []
    for codex in CODEX_ORDER:
        if codex not in by_codex:
            continue
        toc_html.append(f'<h2>{CODEX_NAME[codex]} · Codex {codex}</h2><ol>')
        for pc in by_codex[codex]:
            toc_html.append(
                f'<li><span class="no">第 {pc["no"]} 篇</span>'
                f'<a class="t" href="texts/{pc["stem"]}.html">{html.escape(pc["name"])}</a></li>'
            )
        toc_html.append("</ol>")

    index_body = f"""
<div class="toc">
<h1>{TITLE}</h1>
<p class="lead">{SUBTITLE}。拿戈玛第抄本五十九个篇目中的五十篇全译，按抄本一至十三编排，每篇附题解与注释。</p>
<p class="small">底本：Marcion 科普特语转写（GPL v2）。译文为经文语体。抄本中重复的版本与残片不另译，见文末说明。</p>
{''.join(toc_html)}
<h2>附录</h2>
<ol>
<li><span class="no">甲</span><a class="t" href="glossary.html">统一译名表</a></li>
<li><span class="no">乙</span><a class="t" href="variants.html">重复版本与残片说明</a></li>
<li><span class="no">丙</span><a class="t" href="term-index.html">术语与篇目索引</a></li>
</ol>
</div>
"""
    (SITE / "index.html").write_text(page(f"{TITLE} · {SUBTITLE}", index_body), encoding="utf-8")

    # —— 导读 ——
    g = DOCS / "guide.md"
    if g.exists():
        txt = re.sub(r"^#\s*.+?$", "", g.read_text(encoding="utf-8"), count=1, flags=re.M)
        (SITE / "guide.html").write_text(page(f"导读 · {TITLE}", fix_links(md_to_html(txt))), encoding="utf-8")

    # —— 每篇 ——
    for i, pc in enumerate(pieces):
        parts = split_piece(pc["text"])
        prev = pieces[i - 1] if i > 0 else None
        nxt = pieces[i + 1] if i + 1 < len(pieces) else None

        def pager(p, label):
            if not p:
                return "<span></span>"
            return (f'<a href="{p["stem"]}.html">← 第 {p["no"]} 篇 · '
                    f'{html.escape(p["name"])}</a>') if label == "prev" else \
                   (f'<a href="{p["stem"]}.html">第 {p["no"]} 篇 · '
                    f'{html.escape(p["name"])} →</a>')

        body = [f'<div class="piece">',
                f'<div class="codex">{CODEX_NAME[pc["codex"]]} · 第 {pc["no"]} 篇</div>',
                f'<h1>{html.escape(pc["name"])}</h1>']
        if parts.get("题解"):
            body.append('<div class="summary"><p class="block-label">题解</p>'
                        + md_to_html(parts["题解"]) + '</div>')
        if parts.get("译文"):
            body.append('<div class="verse"><p class="block-label">译文</p>'
                        + md_to_html(parts["译文"]) + '</div>')
        if parts.get("注释"):
            body.append('<div class="notes"><p class="block-label">注释</p>'
                        + md_to_html(parts["注释"]) + '</div>')
        body.append(f'<nav class="pager">{pager(prev,"prev")}<a href="../index.html">目录</a>{pager(nxt,"next")}</nav>')
        body.append("</div>")
        (SITE / "texts" / f'{pc["stem"]}.html').write_text(
            page(f'{pc["name"]} · {TITLE}', "".join(body), prefix="../"), encoding="utf-8")

    # —— 附录 ——
    for src, dst, title in [
        (ROOT / "glossary.md", "glossary.html", "统一译名表"),
        (DOCS / "variants-and-fragments.md", "variants.html", "重复版本与残片说明"),
        (DOCS / "term-index.md", "term-index.html", "术语与篇目索引"),
    ]:
        if src.exists():
            txt = re.sub(r"^#\s*.+?$", "", src.read_text(encoding="utf-8"), count=1, flags=re.M)
            (SITE / dst).write_text(page(f"{title} · {TITLE}", fix_links(md_to_html(txt))), encoding="utf-8")

    return len(pieces)


if __name__ == "__main__":
    n = build()
    files = len(list(SITE.rglob("*.html")))
    print(f"已生成 site/：{n} 篇 + 目录/导读/附录，共 {files} 个 HTML")
