# 元明形势图

[![中文](https://img.shields.io/badge/lang-%E4%B8%AD%E6%96%87-red.svg)](README.md) [![English](https://img.shields.io/badge/lang-English-blue.svg)](README.en.md)

元一统至甲申之变（1279—1644）的交互历史地图，中英双语。第 8 步分批编写：第 1 批（2026-11）先出元代 1279—1368 年的 11 个时间节点，明代至 1644 年在第 2 批补齐，那时本说明一并重写。

上接《宋辽夏金元形势图》（979—1279）：1279 年节点两卷共用，以宋元卷为准，本卷在宋元卷的推算范围内照搬它的疆域，归属点、各点的归属与标题、概述都照宋元卷（年号本卷写「至元十六年（宋祥兴二年）」）。

---

## 构建

单仓根目录 `python run.py yuanming`：先跑本目录的 `run.py`（第 1 段，出 `source.json`），再由统一疆域引擎推算疆域（`engine.json`）、生成 v1 数据与新页面 `docs/yuanming/index.html`。宋元卷要先构建过（本卷读它的 `content/seeds.txt` 与 `source.json`）。第 2 批补齐英文按语以前，`src/config.py` 的 `DRAFT = True`，缺译处暂显中文。

## 目录

| 路径 | 内容 |
|---|---|
| `content/seeds.txt` | 本卷补的归属点（10°N 以南、南印度、小亚等）；宋元卷的约 790 个点直接读 `eras/songyuan/content/seeds.txt`，不另存 |
| `content/names.txt` | 宋元卷的点 1280 年以后的改名（元代路名、元末群雄的改名） |
| `content/units.py` | 政权与二级单位（元的行省、宣政院辖地、元末群雄、蒙古诸汗国与周边各国） |
| `content/snaps.txt` | 时间节点与各节点的归属增改（写法同宋元卷）；1279 年只给本卷补的点定归属 |
| `content/items.py`、`items_geo.py` | 都城、战役、关隘、事件、诸族；山川、运河（济州河、会通河、通惠河带开凿年份）、荒漠、海名、行军路线 |
| `content/falls.tsv` | 灭国表 |
| `content/en/` | 英文（结构见 `src/i18n.py`）；译名体例见 `content/en/GLOSSARY.md` |
| `short.tsv` | 时间轴短标题 |
| `src/` | 第 1 段构建脚本（写法照宋元卷） |
