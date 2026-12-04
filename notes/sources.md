# 底本与校勘说明

## 主底本

**Marcion（Milan Konvicka），*NagHammadi.msql***，GPL v2，随 Marcion 1.8 发布。

这是目前唯一可自由使用的、覆盖整个拿戈玛第文库的科普特语数字转写。原始文件是 MySQL 转储，本项目保存为 `src/NagHammadi.msql.bz2`（450 KB，解压约 4 MB），并拆为 `src/texts/NHC-*.coptic.txt`。

### 转写体系

Marcion 使用一套自定的 ASCII 转写，不是 Unicode 科普特文。主要对应：

| Marcion | Unicode 科普特 | 说明 |
|---|---|---|
| `j` | ϫ | janja |
| `S` | ϣ | shai |
| `s` | ⲥ / ϣ？（按词） | 视语境 |
| `h` | ϩ | hori |
| `H` | ϩ（强调） | |
| `Q` | ⲑ | theta |
| `c` | ϭ | cheima |
| `f` | ϥ | fai（「他」） |
| `k` | ⲕ | kapa（「你」） |
| `N` | ⲛ | ne |
| `M` | ⲙ | me |
| `T` | ⲧ | tau |
| `P` | ⲡ | pi |
| `O` | ⲟ | o |
| `A` | ⲁ | alpha |
| `E` | ⲉ | ei |
| `I` | ⲓ | iota |
| `U` | ⲩ | ua |
| `W` | ⲱ | omega |

转写中的大写表示字母本身，小写多为词法标记（如 `f` = 「他」的后缀）。不做逐字母 Unicode 转换是本项目的取舍：Marcion 的转写与词典检索体系配套，转换后反而不便对校。

### 文本标记

| 标记 | 含义 |
|---|---|
| `[page:line]` | 抄本页码与行号（如 `[32:10]` = 第 32 页第 10 行） |
| `/` | 该行在此结束 |
| `-` | 跨行连写 |
| `?` | 编辑者存疑的字母 |
| `[...]` | 校补（editorial supplement） |
| `<...>` | 抄本缩写（如 `<IS>` = 耶稣） |
| `%` | 版面残留，不译 |

## 校勘参照

**《多马福音》**另有 Coptic SCRIPTORIUM 的独立校勘本（Paul Dilley、Lydia Bremer-McCollum、Caroline T. Schroeder、Amir Zeldes 编，`urn:cts:copticLit:nh.thomas.NHAM02:0-114`，v6.2.0，2025-11-25，CC BY 4.0）。本项目用它核对 114 则的分则边界，并存于 `src/ref/thomas_gospel_CS.xml`。

两者字句高度一致，个别差异（如 `ENTA<IS>` 与 `ⲉⲛⲧⲁⲓ︤ⲥ︥`）属转写体系不同，不是异文。

## 已知局限

1. **转写非校勘本。** Marcion 的文本以可检索为目标，未逐字复核抄本照片。遇到疑难处（尤其抄本 XI、XIII 的残页），译文宁可留「……」，不据他本补足。
2. **断句与分段为译者所加。** 科普特抄本几乎没有标点，现有分段依据语义与通行校本的惯例。
3. **未与希腊语残片对校。** 《多马福音》有部分希腊语俄克喜林库斯残片，本项目暂未纳入校勘。
4. **柏林抄本未收。** 《玛利亚福音》等四篇不在 Marcion 的 NHC 数据内，列入后续计划。

## 引用与核对

正文的 `[page:line]` 标记可直接回查抄本照片（Claremont Colleges Digital Library 的 Nag Hammadi Archive 提供全彩影像）。引用某句时，建议同时给出则号与页码行号，例如：多马福音第 2 则（NHC II, 32.15–32.19）。
