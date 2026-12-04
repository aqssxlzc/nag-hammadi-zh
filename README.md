# 《拿戈玛第经集》汉译

Nag Hammadi Library 科普特语文献的完整汉译项目。经文语体，逐篇直译，附题解与注释。

## 这是什么

1945 年，上埃及拿戈玛第附近的农民在陶罐里发现了十三册科普特语抄本，共 52 篇论文（含重复版本）。这些文本大多成书于二至四世纪，属诺斯替派、瓦伦廷派、塞特派等被正统教会判为异端的传统，其中包括最广为人知的《多马福音》《真理福音》《约翰密传》《腓力福音》。

本项目把它们全部译成中文。底本是科普特语原文，不是转译自英译本。

## 底本与许可

| 用途 | 来源 | 许可 |
|---|---|---|
| 主底本 | Marcion 项目（Milan Konvicka）的 Nag Hammadi 完整科普特语转写 | GPL v2 |
| 《多马福音》校勘与分则 | Coptic SCRIPTORIUM（Dilley、Bremer-McCollum、Schroeder、Zeldes 编，v6.2.0） | CC BY 4.0 |

科普特语古代文本本身无著作权；现代转写与校勘版有。本项目译文属 GPL v2 数据的衍生作品，故整体以 **GPL v2** 发布，见 [`LICENSE`](LICENSE)。

## 文风

**经文语体**：白话句法为骨，经文腔为神。

- 主干用现代汉语，不堆「之乎者也」。
- 允许并鼓励「凡……的」「……之时」「……必……」这类经文句式，但每段一两处即止。
- 保留原文的平行、重复、递进与悖论，不为了顺口而合并。
- 术语与中文圣经对位（国度、掌权者、肉体、灵、光），但不把诺斯替文本改写成正统基督教的口吻——两者的神学立场相反，译文必须让人读出差别。

完整规范见 [`BRIEF.md`](BRIEF.md)，统一译名见 [`glossary.md`](glossary.md)。

## 现况

| 项 | 数 |
|---|---|
| 抄本 | 13（Codex I–XIII）+ 柏林抄本 |
| 篇目 | 59 条（含残片与重复版本） |
| 已译 | 11 篇，34,115 汉字 |
| 底本字数 | 970,835 字符（科普特语转写） |

已完成的篇目：

- 《多马福音》（NHC II,2）——114 则，7,816 字
- 《真理福音》（NHC I,3）——7,359 字
- 《腓力福音》（NHC II,8）——11,692 字
- 《掌权者的本质》（NHC II,9）——4,098 字
- 《诺雷亚的思想》（NHC IX,2）——670 字
- 《感恩祈祷》（NHC VI,7）——709 字
- 《论膏抹》（NHC XI,2a）——342 字
- 《论洗礼 A》（NHC XI,2b）——496 字
- 《论洗礼 B》（NHC XI,2c）——491 字
- 《论圣餐 A》（NHC XI,2d）——232 字
- 《论圣餐 B》（NHC XI,2e）——210 字

逐篇进度以 `python -I tools/qa.py zh` 的输出为准，不以本表为准。

## 结构

```
src/
  NagHammadi.msql.bz2     Marcion 原始转储（GPL v2）
  texts/NHC-*.coptic.txt  按篇拆出的科普特语转写（含抄本页码行号）
  ref/                    校勘参照（CopticScriptorium《多马福音》TEI）
  index.json              59 条篇目清单
zh/
  NHC-I-1.md …            译文（与 src/texts 一一对应）
BRIEF.md                  译者须知：文风、体例、残缺处理
glossary.md               统一译名表（硬约束）
notes/                    抄本说明、底本说明
tools/                    导出、质检
```

## 使用

```bash
# 从原始转储重新导出全部篇目
python -I tools/export_coptic.py src/NagHammadi.msql.bz2 src/texts

# 质检：篇目覆盖、译文结构、则数
python -I tools/qa.py zh
```

## 引用

译文引用请注明篇目与则/段号，例如：

> 《多马福音》第 2 则，见《拿戈玛第经集》汉译（GPL v2）。

## 与已有中译的关系

本项目为独立翻译，从科普特语底本直接译出，不依据任何英译本或既有中译本。读者若需与英译对读，建议使用 Robinson 编 *The Nag Hammadi Library in English* 或 Meyer 编 *The Nag Hammadi Scriptures*；本项目不复制、不摘录这些译本。
