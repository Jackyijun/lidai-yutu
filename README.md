# 历代舆图

[![中文](https://img.shields.io/badge/lang-%E4%B8%AD%E6%96%87-red.svg)](README.md) [![English](https://img.shields.io/badge/lang-English-blue.svg)](README.en.md)

从史前到 1954 年的十三卷交互历史地图。每一卷是一个网页：点时间轴上的节点看疆域怎么变，点一座城看它当年叫什么、属于谁。都城、战役、行军路线、关隘、山川都在图上。中英双语，深浅色跟随系统。

线上地址：https://jackyijun.github.io/lidai-yutu/

疆域界线是按各地的归属推算出来的示意线，不是考证出的历史边界。每一卷依据什么、有哪些局限，写在那一卷说明的最后一节。

## 各卷

图名链到那一卷的说明；「旧版」是各卷原来的仓库发布的页面，保持原样。

| 卷次 | 图 | 地址 | 旧版 |
| --- | --- | --- | --- |
| 卷一 | [史前文化分布图](eras/shiqian/README.md)（约前3500 — 约前2070） | https://jackyijun.github.io/lidai-yutu/shiqian/ | — |
| 卷二 | [夏商西周形势图](eras/xiashang-xizhou/README.md)（约前2070 — 前772） | https://jackyijun.github.io/lidai-yutu/xiashang-xizhou/ | — |
| 卷三 | [春秋列国形势图](eras/chunqiu/README.md)（前770 — 前476） | https://jackyijun.github.io/lidai-yutu/chunqiu/ | https://jackyijun.github.io/chunqiu-map/ |
| 卷四 | [战国列国形势图](eras/zhanguo/README.md)（前475 — 前212） | https://jackyijun.github.io/lidai-yutu/zhanguo/ | https://jackyijun.github.io/zhanguo-map/ |
| 卷五 | [秦汉形势图](eras/qinhan/README.md)（前212 — 184） | https://jackyijun.github.io/lidai-yutu/qinhan/ | — |
| 卷六 | [汉末三国形势图](eras/hanmosanguo/README.md)（184 — 280） | https://jackyijun.github.io/lidai-yutu/hanmosanguo/ | https://jackyijun.github.io/hanmosanguo-map/ |
| 卷七 | [两晋十六国南北朝形势图](eras/liangjin-nanbeichao/README.md)（280 — 581） | https://jackyijun.github.io/lidai-yutu/liangjin-nanbeichao/ | https://jackyijun.github.io/liangjin-nanbeichao-map/ |
| 卷八 | [隋至盛唐形势图](eras/suitang/README.md)（581 — 755） | https://jackyijun.github.io/lidai-yutu/suitang/ | https://jackyijun.github.io/suitang-map/ |
| 卷九 | [唐末五代形势图](eras/tangsong/README.md)（755 — 979；地图本身题「唐宋之际形势图」） | https://jackyijun.github.io/lidai-yutu/tangsong/ | https://jackyijun.github.io/tangsong-map/ |
| 卷十 | [宋辽夏金元形势图](eras/songyuan/README.md)（979 — 1279） | https://jackyijun.github.io/lidai-yutu/songyuan/ | https://jackyijun.github.io/songyuan-map/ |
| 卷十一 | [元明形势图](eras/yuanming/README.md)（1279 — 1644） | https://jackyijun.github.io/lidai-yutu/yuanming/ | — |
| 卷十二 | [清代形势图](eras/qing/README.md)（1644 — 1911） | https://jackyijun.github.io/lidai-yutu/qing/ | — |
| 卷十三 | [民国至新中国初期形势图](eras/minguo-xinzhongguo/README.md)（1911 — 1954） | https://jackyijun.github.io/lidai-yutu/minguo-xinzhongguo/ | https://jackyijun.github.io/minguo-xinzhongguo-map/ |

相邻两卷首尾相接：衔接的那一年，两卷都画到的地方疆域和配色一致。各处衔接以哪一卷为准，写在 [`global/junctions.toml`](global/junctions.toml)。

## 本地构建

只看成品不用构建，发布的页面就在 `docs/` 里，每一页都是自包含的，用浏览器打开就行。要改内容才需要构建，Python 要 3.11 以上。

几个词先说明：**节点**是时间轴上的一格，画那一年年末（按月的画那个月末）的形势；**归属点**是史料里说得清归谁的城镇、据点；**条目**是都城、战役、关隘、山川这些标在图上的东西；**衔接节点**是相邻两卷共用的那个节点；**第 1 段**是各卷自己的 `run.py`，由史料写出 `source.json`；**v1** 是各卷共用的数据格式。

```bash
pip install -r requirements.txt
python run.py                    # 各卷全部构建，再更新首页（十几到三十分钟）
python run.py zhanguo songyuan   # 只构建这几卷，连同读它们史料的卷（如宋元 → 元明 → 清）；照搬它们衔接节点的卷也重出页面
python run.py --web              # 不重算疆域，只由各卷 source.json、engine.json 重出全局表、v1 数据和页面（几分钟）
python run.py --html             # 各卷第 1 段只重新汇编、不重算疆域（须先完整构建过一次）
python run.py --draft            # 英文有缺译或过期时也照常出，只供预览
python run.py --v1               # 只重建全局表与各卷 v1 数据包（build/v1/，不入库）
python run.py --geo              # 重新生成地形晕渲与全球底图，再出页面（第一次会下载晕渲原图约 42 MB）
python run.py --hub              # 只更新首页：重出缩略图、贴进 hub/index.html，再复制到 docs/
python run.py --check            # 核对 docs/、各卷 engine.json、首页缩略图是不是按当前数据构建的
python run.py --list             # 列出各卷短名
```

| 改了什么 | 跑什么 |
| --- | --- |
| 某一卷 `content/` 里的归属、坐标、节点、条目、文字 | `python run.py <短名>` |
| `short.tsv`、配色、`era.toml` 里 `[web]` 的文字、`global/` 里的译名与定组 | `python run.py --web`；配色变了再跑 `--hub` |
| `global/` 里的城址、国界墙、山脉画法 | 要重算疆域：牵动哪几卷，就按卷构建哪几卷 |
| `core/geo/config.toml` 里的投影、底图、晕渲分档 | `python run.py --geo` |
| 大漠、沙地的范围 | 先 `python tools/damo.py` 或 `python tools/sands.py`，再 `python run.py --web` |
| 首页的文字、缩略图的参数 | `python run.py --hub` |
| 都改完，提交以前 | `python run.py --check`，各卷与首页都应「一致」 |

- `--web` 只读各卷的 `source.json`、`engine.json`，不读 `content/`。归属、条目改了却没有按卷构建，出来的还是旧的，不停也不报；`--check` 只看得出 `seeds.txt` 改过，别的看不出。先秦四卷的 `seeds.txt` 例外：转 v1 时直接读它，疆域没有照它重算就会停下。
- 城址、国界墙改了，`--web` 会发现疆域不是按现在的输入算的而停下；山脉画法改了不会停，要记得自己重算。
- 增减了节点、条目，或换了打开时停的节点，要同步改那一卷 `era.toml` 的 `nodes`、`[layers]`、`first`（构建时核对，对不上会停下）；各卷说明开头写的条数没有自动核对，也要跟着改。
- 先秦四卷和秦汉卷没有 `short.tsv`，时间轴短标题写在 `content/` 里，改了要按卷构建。
- 刚克隆下来还没有 `build/v1/`，直接 `--check` 会报「还没生成 v1 数据」（退出码仍是 0，别当成通过），先跑一次 `--v1`。
- 各卷更细的「改什么、跑什么」，见那一卷说明的「常见修改」。
- 界线的推算对 numpy、scipy、shapely 的版本敏感，版本不同会有约 0.01° 的末位差。要与线上逐字节相同，用 Python 3.13 和 `requirements-lock.txt` 里的版本。
- GitHub Pages 从 `main` 分支的 `/docs` 发布。

## 目录结构

```
lidai-yutu/
├── run.py                 构建入口
├── requirements.txt       各卷共用的依赖；requirements-lock.txt 是能逐字节重现线上版本的那组版本
├── hub/                   首页：index.html 源文件，thumbs.toml 十三幅缩略图的参数
├── eras/<短名>/           各卷：content/ 史料，src/ 第 1 段构建代码，tools/，run.py；era.toml 卷的基本信息与页面文字；
│                          source.json 第 1 段的产物（数据来源）；engine.json 引擎算出的疆域；short.tsv 时间轴短标题
├── core/v1/               统一数据格式 v1：格式转换、全局表归并、改正、衔接
├── core/web/              统一前端：各卷共用的页面模板、时间轴、深链接、灭国表
├── core/geo/              统一投影、全球底图、地形晕渲
├── core/engine/           统一疆域引擎
├── global/                全局表：地点、政权、山川、译名；palette.toml 配色；walls.toml 国界墙；junctions.toml 衔接；
│                          decisions.toml 人工决定；corrections.toml 内容改正；review/ 待审定的清单
├── geodata/               底图只存一份：ne/、etopo20/、prov/、resolve/、derived/（各卷 geodata/ 里多是指向这里的符号链接，秦汉、汉末另有自己的 base.json）；
│                          relief/<短名>/ 晕渲图，world/<短名>.json 各卷范围以外的陆地
├── tools/                 单独跑的小工具：thumbs.py 缩略图，palette.py 新政权选色，colorcheck.py 相邻色差，
│                          pointcheck.py 核对每个点都落在自己那一方的疆域里（改了点或归属、构建以后跑），
│                          damo.py 大漠范围，sands.py 沙地范围
└── docs/                  GitHub Pages 发布的页面：index.html 是首页，<短名>/index.html 是各卷
```

## 构建怎么走

构建分三段：

1. 第 1 段：各卷自己的 `eras/<短名>/run.py` 由史料写出 `source.json`：各点在各个节点的归属、文字、条目与底图，不含疆域和颜色。先秦四卷的 `source.json` 里没有归属，第 2 段转 v1 时直接读 `content/seeds.txt`。
2. `core/v1/` 把各卷的地点、政权、山川、译名归并成全局表，转成同一种数据格式（v1），套用改正与配色，换进 `engine.json` 里的疆域。
3. `core/web/` 由 v1 生成 `docs/<短名>/index.html`，同时并入预先生成的地形晕渲与全球底图。

**疆域**由统一引擎推算。史料里只写「哪个点在哪年属谁」，引擎从各点出发，按地形上的通行代价把陆地分给走过去最近的点，界线因此多落在山脊和大河上。结果存为 `engine.json`，和 `source.json` 一起入库，所以 `--web` 不用重算。两卷共用一个衔接节点时，照搬为准那一卷的疆域。

**颜色**都在 [`global/palette.toml`](global/palette.toml)，同一政权在各卷同色。主朝取所尚之色，低饱和：三代照《礼记·檀弓上》，夏青黑、商银灰、周赤；秦以后照五德，秦青黑，两汉、隋、宋赤，新、曹魏、唐黄，晋银灰；明尚赤。依据写在文件开头。其余政权按邻接避让，相邻的两块不撞色。每个政权都要在表里有颜色，缺了构建就停下：运行 `python tools/palette.py --write` 选色，再 `python run.py --web`。改过配色先 `python run.py --web`，再用 `python tools/colorcheck.py` 复查。

**大漠与沙地**的范围不用底图数据里现成的，另行改绘。大漠由 [`tools/damo.py`](tools/damo.py) 取 RESOLVE 生态区（2017）的三个戈壁生态区，扣去漠南草原、河西走廊与居延绿洲（数据见 [`geodata/resolve/`](geodata/resolve/README.md)，CC-BY 4.0）；毛乌素、科尔沁、库布齐三处随时代变化的沙地按卷手绘在 [`tools/sands.py`](tools/sands.py)，依据写在文件开头。

## 各部分的说明

| 想知道 | 看 |
| --- | --- |
| 某一卷的史料、写法、常见修改、可靠程度 | `eras/<短名>/README.md` |
| 数据格式、全局 ID、衔接、改正 | [`core/v1/FORMAT.md`](core/v1/FORMAT.md) |
| 页面模板、`[web]` 的各项开关、灭国表、深链接 | [`core/web/README.md`](core/web/README.md) |
| 疆域怎么算、参数在哪 | [`core/engine/README.md`](core/engine/README.md) |
| 投影、全球底图、地形晕渲 | [`core/geo/README.md`](core/geo/README.md) |
| 首页的双语写法、在首页加一卷、缩略图 | [`hub/README.md`](hub/README.md) |

说明和代码注释里提到的《规范-…》《各卷》是另存的工作文档，不在这个仓库里。
