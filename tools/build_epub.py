#!/usr/bin/env python3
"""把 50 篇译文、导读与附录编成一部 EPUB。

用法：python -I -X utf8 tools/build_epub.py
输出：dist/nag-hammadi-zh.epub
"""
import re
import sys
from pathlib import Path

import markdown
from ebooklib import epub

ROOT = Path(__file__).resolve().parent.parent
ZH = ROOT / "zh"
DOCS = ROOT / "docs"
DIST = ROOT / "dist"

TITLE = "拿戈玛第文库：科普特语文献汉译"
AUTHOR = "本项目译者"
LANG = "zh-Hant"

# 抄本编排顺序
CODEX_ORDER = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII"]
CODEX_NAME = {
    "I": "抄本一", "II": "抄本二", "III": "抄本三", "IV": "抄本四",
    "V": "抄本五", "VI": "抄本六", "VII": "抄本七", "VIII": "抄本八",
    "IX": "抄本九", "X": "抄本十", "XI": "抄本十一", "XII": "抄本十二",
    "XIII": "抄本十三",
}

MD_EXTENSIONS = ["extra", "toc", "sane_lists", "footnotes"]

CSS = """
body { font-family: "Noto Serif CJK SC", "Source Han Serif SC", serif;
       line-height: 1.9; letter-spacing: .01em; margin: 0 1em; }
h1 { font-size: 1.6em; margin: 1.6em 0 .8em; border-bottom: 2px solid #444;
     padding-bottom: .3em; }
h2 { font-size: 1.3em; margin: 1.4em 0 .6em; }
h3 { font-size: 1.1em; margin: 1.2em 0 .5em; font-weight: 600; }
p { margin: 0 0 1em; text-indent: 2em; }
blockquote { margin: 1em 1.5em; padding-left: 1em;
             border-left: 3px solid #999; color: #444; }
blockquote p { text-indent: 0; }
ul, ol { margin: 0 0 1em 2em; }
li { margin: .3em 0; }
table { border-collapse: collapse; margin: 1em 0; font-size: .9em; width: 100%; }
th, td { border-bottom: 1px solid #ccc; padding: .5em .6em; text-align: left; }
th { font-weight: 600; border-bottom: 2px solid #666; }
code { font-family: "Noto Sans Mono CJK SC", monospace; font-size: .9em;
       padding: 0 .12em; }
hr { border: none; border-top: 1px solid #ccc; margin: 2em 0; }
.footnote { font-size: .85em; color: #444; }
.titlepage { text-align: center; margin-top: 30%; }
.titlepage h1 { border: none; font-size: 2em; }
.titlepage p { text-indent: 0; }
.toc { line-height: 1.8; }
.zhengwen h2 { border-top: 1px solid #ddd; padding-top: 1em; }
"""


def md_to_html(text: str, demote: bool = False) -> str:
    """Markdown → HTML；demote=True 时把一级标题降为二级。"""
    if demote:
        # 篇目文件的第一个 # 标题降为 h2，避免与抄本分卷 h1 冲突
        text = re.sub(r"^# ", "## ", text, count=1, flags=re.M)
        text = re.sub(r"^(#{2,}) ", lambda m: "#" + m.group(1) + " ", text, flags=re.M)
    html = markdown.markdown(text, extensions=MD_EXTENSIONS)
    return html


def collect_pieces():
    """按抄本顺序收集篇目文件。"""
    pieces = []
    for p in sorted(ZH.glob("NHC-*.md")):
        m = re.match(r"NHC-([IVX]+)-(\d+)\.md", p.name)
        if not m:
            continue
        codex, num = m.group(1), int(m.group(2))
        pieces.append((CODEX_ORDER.index(codex), num, codex, p))
    pieces.sort(key=lambda x: (x[0], x[1]))
    return pieces


def strip_first_h1(text: str) -> str:
    """取第一个 # 标题作为篇名，其余正文留在原处。"""
    m = re.match(r"#\s*(.+?)\s*$", text, flags=re.M)
    return m.group(1) if m else ""



def make_cover(path: Path):
    """生成简洁封面：深底、书名、副题。"""
    from PIL import Image, ImageDraw, ImageFont

    W, H = 1200, 1800
    img = Image.new("RGB", (W, H), (28, 30, 34))
    d = ImageDraw.Draw(img)

    # 细边框
    d.rectangle([60, 60, W - 60, H - 60], outline=(200, 190, 170), width=2)

    def font(size, bold=False):
        for cand in [
            "C:/Windows/Fonts/simsun.ttc",
            "C:/Windows/Fonts/serif.ttc",
            "C:/Windows/Fonts/msyh.ttc",
        ]:
            if Path(cand).exists():
                try:
                    return ImageFont.truetype(cand, size)
                except Exception:
                    continue
        return ImageFont.load_default()

    f_title = font(76)
    f_sub = font(30)
    f_small = font(24)

    def center(text, y, f, fill=(232, 226, 210)):
        w = d.textlength(text, font=f)
        d.text(((W - w) / 2, y), text, font=f, fill=fill)

    center("拿戈玛第文库", 560, f_title)
    center("科普特语文献汉译", 680, f_title)
    center("五十篇全译 · 附导读与术语", 860, f_sub, (190, 184, 168))
    center("Codex I–XIII", 1560, f_small, (140, 136, 126))

    img.save(path, "PNG")


def build():
    book = epub.EpubBook()
    book.set_identifier("nag-hammadi-zh-2026")
    book.set_title(TITLE)
    book.set_language(LANG)
    book.add_author(AUTHOR)
    book.add_metadata("DC", "description", "拿戈玛第文库五十篇科普特语文献的完整汉译，含导读、术语与附录。")

    css_item = epub.EpubItem(
        uid="style", file_name="style/main.css",
        media_type="text/css", content=CSS.encode("utf-8"),
    )
    book.add_item(css_item)

    DIST.mkdir(exist_ok=True)
    cover_path = DIST / "cover.png"
    if not cover_path.exists():
        try:
            make_cover(cover_path)
        except Exception as e:
            print("封面生成失败：", e)
            cover_path = None
    cover_item = None
    if cover_path and cover_path.exists():
        cover_item = epub.EpubItem(
            uid="cover-image", file_name="cover.png",
            media_type="image/png", content=cover_path.read_bytes(),
        )
        book.add_item(cover_item)
        book.add_metadata(None, "meta", "", {"name": "cover", "content": "cover-image"})

    spine = []
    toc = []
    chapters: list[epub.EpubHtml] = []

    # 1. 书名页
    title_html = f"""
<div class="titlepage">
  <h1>{TITLE}</h1>
  <p>五十九个篇目，五十篇全译</p>
  <p>经文语体 · 逐篇直译 · 附题解与注释</p>
</div>
"""
    c = epub.EpubHtml(title="书名", file_name="title.xhtml", lang=LANG)
    img = '<div style="text-align:center;margin-top:2em"><img src="cover.png" alt="封面" style="max-width:100%"/></div>' if cover_item else ''
    c.content = f"<html><head></head><body>{img}{title_html}</body></html>"
    c.add_item(css_item)
    book.add_item(c)
    spine.append(c)
    chapters.append(c)

    # 2. 导读
    guide = DOCS / "guide.md"
    if guide.exists():
        txt = guide.read_text(encoding="utf-8")
        txt = re.sub(r"^# ", "## ", txt, count=1, flags=re.M)
        c = epub.EpubHtml(title="导读", file_name="guide.xhtml", lang=LANG)
        c.content = f"<html><head></head><body>{md_to_html(txt)}</body></html>"
        c.add_item(css_item)
        book.add_item(c)
        spine.append(c)
        chapters.append(c)
        toc.append(c)

    # 3. 正文，按抄本分卷
    pieces = collect_pieces()
    current_codex = None
    codex_children: list[epub.EpubHtml] = []
    for _, num, codex, path in pieces:
        if codex != current_codex:
            if current_codex is not None:
                toc.append((epub.Section(f"{CODEX_NAME[current_codex]}（Codex {current_codex}）"), codex_children))
            current_codex = codex
            codex_children = []

        txt = path.read_text(encoding="utf-8")
        name = strip_first_h1(txt) or path.stem
        body = md_to_html(txt, demote=True)
        c = epub.EpubHtml(title=name, file_name=f"{path.stem}.xhtml", lang=LANG)
        c.content = f'<html><head></head><body><div class="zhengwen">{body}</div></body></html>'
        c.add_item(css_item)
        book.add_item(c)
        spine.append(c)
        codex_children.append(c)
    if current_codex is not None:
        toc.append((epub.Section(f"{CODEX_NAME[current_codex]}（Codex {current_codex}）"), codex_children))

    # 4. 附录
    appendix = [
        ("附录甲：统一译名表", DOCS.parent / "glossary.md"),
        ("附录乙：重复版本与残片说明", DOCS / "variants-and-fragments.md"),
        ("附录丙：术语与篇目索引", DOCS / "term-index.md"),
    ]
    app_children = []
    for title, path in appendix:
        if not path.exists():
            continue
        txt = path.read_text(encoding="utf-8")
        txt = re.sub(r"^# ", "## ", txt, count=1, flags=re.M)
        c = epub.EpubHtml(title=title, file_name=f"app-{path.stem}.xhtml", lang=LANG)
        c.content = f"<html><head></head><body>{md_to_html(txt)}</body></html>"
        c.add_item(css_item)
        book.add_item(c)
        spine.append(c)
        app_children.append(c)
    if app_children:
        toc.append((epub.Section("附录"), app_children))

    spine.append("nav")  # 目录放最后，翻开先见封面
    book.toc = toc
    book.spine = spine
    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())

    out = DIST / "nag-hammadi-zh.epub"
    epub.write_epub(str(out), book)
    return out, len(pieces)


if __name__ == "__main__":
    out, n = build()
    size = out.stat().st_size / 1024
    print(f"已生成 {out}（{n} 篇，{size:.0f} KB）")
