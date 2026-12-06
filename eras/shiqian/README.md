# 史前文化分布图

[![中文](https://img.shields.io/badge/lang-%E4%B8%AD%E6%96%87-red.svg)](README.md) [![English](https://img.shields.io/badge/lang-English-blue.svg)](README.en.md)

约前3500—约前2070 的交互历史地图，中英双语，历代舆图卷一：8 个时间节点的考古学文化分布（33 种文化，由 115 个遗址与区域辅助点推算），88 处重要遗址与 12 处都邑性遗址的古今地名对照，另有 6 项事件、8 处传说地望（黄帝、炎帝、颛顼、尧、舜、禹与三苗）、10 处旧石器时代遗址、24 条山脉与 51 条河湖。本卷不画政权：虚线范围是考古学文化，一个文化是一个单位。

下接《夏商西周形势图》（卷二，约前2070—前772）：约前2070 节点两卷共用，以本卷为准；夏商西周卷直接读本卷的归属点（只参与到约前2070），衔接处逐单位比对完全一致。山脉、河流的几何与阻隔沿用春秋卷（读 `eras/chunqiu/content/features.py`），按语改写为本卷的说法。

---

## 一、直接看

单仓根目录构建后打开 **`docs/shiqian/index.html`**：页面由单仓 `core/web/` 统一生成，数据、样式、脚本全部内嵌，不联网、不需要服务器。本卷从一开始就由单仓出页面，没有旧版。

- 时间轴：点刻度跳转，左侧 ▶ 播放，下方 1× / 2× 切换倍速；键盘 ← → 逐节点。节点为约前3500、3300、3000、2700、2500、2300、2200、2070，年份一律加「约」，刻度用点线圆点表示约年。
- 着色：只有一种（按考古学文化），不出切换按钮。文化画法照部族：淡填色、虚线边，不描粗边；顶栏写「约前2300 年 · 15 种文化 · 视野内 15 处」。
- 视野：顶栏下拉框有全域、中原、海岱、江汉、太湖、北方、甘青、成都平原；打开时停在约前2300（陶寺石峁·双城并峙）的全域视野。
- 图层：都邑性遗址（良渚、石峁、陶寺、石家河等，当都城画）、重要遗址、事件（城址始建、水利一类，只显示本期）、传说地望（涿鹿、有熊、姜水、帝丘、平阳、蒲坂、涂山、三苗，只在龙山时代的节点出现，与遗址的对应都标「一说」）、旧石器遗址（元谋、周口店等，不随节点变化）、山脉、水系、今省界。
- 语言：地图右上角「中 | EN」切换，选择会记在浏览器里；网址末尾加 `#en` 直接打开英文版。

---

## 二、线上地址

https://jackyijun.github.io/lidai-yutu/shiqian/

---

## 三、本地构建

在单仓根目录构建（Python 版本与依赖见单仓 README）：

```bash
python run.py shiqian   # 本卷第 1 段 → 统一引擎重算疆域（engine.json）→ v1 数据 → docs/shiqian/index.html
python run.py --web     # 不重算，只由各卷的 source.json、engine.json 重建 v1 数据与新页面
```

本目录的 `run.py` 是第 1 段：由 `content/` 的史料与 `geodata/` 的底图写出 **`source.json`**（节点归属、文字、条目与底图，不含疆域与配色，入库），单仓由它转成 v1 数据。疆域由统一疆域引擎（单仓 `core/engine/`）按各节点的归属推算，结果存在本目录的 `engine.json`（入库）；颜色由单仓 `global/palette.toml` 定；页面由单仓 `core/web/` 生成。

本卷读春秋卷的山脉、河流（`eras/chunqiu/content/features.py`），所以春秋卷改了山川要重建本卷；夏商西周卷读本卷的 `content/seeds.txt`，单仓重建本卷时它的第 1 段跟着重跑（夏商西周卷 `era.toml` 的 `[reads] rerun`），改了本卷约前2070 的归属，要连夏商西周卷一起重建（`python run.py shiqian xiashang-xizhou`）。

| 命令（本目录） | 作用 |
|---|---|
| `python run.py` | 底图缺失则下载 → 底图与点要素归属（`build/geo.json`）→ 汇编 `source.json` |
| `python run.py --html` | 跳过底图与归属，只重新汇编（只改了 `content/features.py` 里的文字或 `content/en/` 的英文时用） |
| `python run.py --draft` | 英文有缺译时也照样汇编（缺译处留空，不填中文），只供预览；不加时构建会停下并列出缺译 |
| `python tools/i18n.py status` | 英文版状态：缺译、过期、未登记指纹各多少条（详见第七节） |

改了 `content/` 以后，从单仓根目录 `python run.py shiqian` 重建这一卷（第 1 段、疆域、页面一次做完）。只在本目录跑 `run.py` 不会更新 `engine.json` 和页面；归属变了而疆域没重算时，单仓 `python run.py --web` 发现引擎输入的指纹对不上，会停下。

同一份输入，`source.json` 逐字节一致，可以用 git 追踪改动。底图数据（`geodata/ne/`）随仓库附带，离线也能构建；文件缺了，`run.py` 会从 GitHub 下载固定版本（Natural Earth v5.1.2）。

---

## 四、目录结构

```
eras/shiqian/
├── run.py                 第 1 段构建入口：→ source.json
├── era.toml               卷的基本信息（卷次、首屏、统一引擎的设置、衔接、所读的卷）与页面的文字、开关（[web]）
├── source.json            ★ 第 1 段的产物（入库）：节点归属、文字、条目与底图，单仓的 v1 数据由它转出
├── engine.json            统一疆域引擎算出的各节点文化分布（入库；单仓 python run.py shiqian 时重算）
├── README.md · README.en.md   中文说明 · 英文说明
├── content/               ★ 史料内容（手写，主要改这里）
│   ├── seeds.txt          115 个归属点：遗址与区域辅助点（名称带「区」字，只为让范围成形，页面不标），哪年归哪种文化
│   ├── links.txt          点要素（遗址、事件、传说地望……）各落在哪个归属点，归属沿革由此推出
│   ├── features.py        33 种考古学文化的介绍；8 个时间节点与时间轴短名；都邑性遗址、重要遗址、旧石器遗址、
│   │                      事件、传说地望；山脉、水系照搬春秋卷的几何，按语改写
│   ├── falls.tsv          灭国表（本卷不用，只有表头）
│   └── en/                英文译文：items.json、snaps.json、misc.json、zh.lock.json（中文指纹）、GLOSSARY.md（译名体例）
├── src/
│   ├── config.py          路径、底图来源与范围
│   ├── fetch_data.py      下载 Natural Earth 底图
│   ├── build.py           底图与点要素归属，输出 build/geo.json
│   ├── assemble.py        并入英文、检查缺译，汇编成 source.json
│   └── i18n.py            英文版的公共部分：待译字段清单、指纹
├── geodata/               指向单仓 geodata/ 的符号链接（prov.json 今省界、ne/ Natural Earth 1:10m）
├── tools/
│   └── i18n.py            英文维护：status · todo · lock · table
└── build/                 中间产物（可随时删除）
```

`src/` 由春秋卷的同名文件改出，写法照春秋卷（点 → 单位 → 政权）：单位是考古学文化（单位种类 `culture`），政权一层就是文化本身。

---

## 五、工作原理

```
content/seeds.txt ──┐
content/links.txt ──┤
content/features.py ┼─► build.py ─► build/geo.json ─► assemble.py ─► source.json ─► 单仓 core/：统一引擎疆域、v1、新页面
eras/chunqiu/content/features.py（山川）┤
geodata/ (底图) ────┘
```

史前没有疆域可言，能确定的是“某处遗址在某个年代属某种文化”。所以这里只手写**遗址 → 文化**的归属及其变化年份（`seeds.txt`），再由单仓的统一疆域引擎按“通行代价”推出各文化的分布范围，让分界尽量落在山脊和大河上。范围只是示意：考古学文化的边缘本来就是渐变的，遗址稀疏的地方尤其粗略。

1. **归属点**（`seeds.txt`）：每行 `名称 经度 纬度 初始归属 [年份归属 ...] [^年份] [~年份]`，归属写 `features.py` 的 `STATES` 键，`·` 为不属本图画出的任何文化（空白，或尚无可归的文化）；`-2900庙底沟二期` 表示约前2900 起属庙底沟二期文化。归属变更的年份只是把文化的更替落到节点之间，本身也是约数。可达代价统一写在 `era.toml` 的 `[engine] reach`（45，约合平地 290 km），这里不写 `R=`。
2. **推算范围**：`era.toml` 的 `[engine]` 写 `outer = "reach"`：从各点出发，可达代价以内的陆地归最近的点，够不着的地方留白（文化之间、遗址稀疏处多是空白）；推算范围 72°—136°E、17°—54°N。
3. **点要素**：遗址、事件、传说地望各落在哪个归属点写在 `links.txt`，提示框里的「属某文化」由此推出；新加的点要在表里写上（构建时检查）。
4. **衔接**：约前2070 节点与夏商西周卷首节点共用，以本卷为准（单仓 `global/junctions.toml`：`exact`、逐单位比）。
5. **年代**：主要据中国社会科学院考古研究所《中国考古学·新石器时代卷》、中华文明探源工程的分期（古国时代三阶段：距今约5800—5200、5200—4300、4300—3800 年）与各遗址的发掘报告、简报；「距今」换算公元前取到百年（碳十四的「距今」以 1950 年为准，差几十年，在约数以内）。
6. **疆域、配色、页面**：统一引擎推算范围；颜色在单仓 `global/palette.toml`（新文化的颜色由单仓 `tools/palette.py` 按邻接选，同一节点不相邻的文化也要求有色差）；页面模板在单仓 `core/web/`，本卷不同的文字与开关写在 `era.toml` 的 `[web]`（`approx_before` 让节点年份都写「约」，`count_soft` 让顶栏计数写「N 种文化」，`cmodes = false` 不出着色按钮等）。

---

## 六、常见修改

| 想改的 | 改哪里 | 之后 |
|---|---|---|
| 某遗址某时的文化归属 | `content/seeds.txt` 对应一行 | 单仓根目录 `python run.py shiqian xiashang-xizhou`（约前2070 节点两卷共用） |
| 加一个遗址或区域辅助点 | `seeds.txt` 加一行；要在图上标出的，在 `features.py` 的 `CITIES` 或 `CAPITALS` 加一条，并在 `links.txt` 写它落在哪个归属点 | 同上 |
| 加一种文化 | `features.py` 的 `STATES` 加一条（键、名称、年代、简介），在 `seeds.txt` 里使用它的键；颜色用单仓 `python tools/palette.py --write` 选 | 同上 |
| 加一个时间节点 | `SNAPS` 加一行（年份、标题、概述），`SNAP_SHORT` 加短名 | 单仓根目录 `python run.py shiqian` |
| 加事件、传说地望、旧石器遗址 | `features.py` 的 `CULTURE`、`PEOPLES`、`PASSES` | 同上 |
| 改颜色 | 单仓 `global/palette.toml`（按全局 ID，见 `global/polities.jsonl`） | 单仓根目录 `python run.py --web` |

**新增或改动了任何中文**：同时补写或改写 `content/en/` 里的英文，否则严格构建会报缺译或过期，见第七节。

---

## 七、英文版

中文是源文本，英文按同样的键写在 `content/en/` 里：`items.json`（条目与文化：古名 `old`、今地 `mod`、按语 `note`、年代 `yt` 等）、`snaps.json`（时间节点的标题 `t`、短名 `s`、概述 `d`）、`misc.json`（今省名等）。`zh.lock.json` 记着每条英文写成时对应中文的指纹（sha1 前 10 位），中文改了而英文没改，构建就报“过期”。译名与写法的规矩见 `content/en/GLOSSARY.md`（文化作「拼音 + culture」，遗址名照拼音连写，古国时代 the age of early states 等）。与春秋卷共用的山川英文照全局统一的写法。

**改了中文之后**：`python tools/i18n.py status` 看缺译、过期；`python tools/i18n.py todo` 列出待译的中文；补好英文后 `python tools/i18n.py lock` 记下新的中文指纹；`python run.py --html` 重新汇编（严格模式）。`python tools/i18n.py table` 导出全部中英对照，便于审校。

---

## 八、调参

疆域的推算参数不在本卷：统一引擎的通用参数在单仓 `core/engine/config.toml`，本卷的外缘、可达代价、推算范围、简化容差写在 `era.toml` 的 `[engine]`；颜色在单仓 `global/palette.toml`。本卷 `src/config.py` 里有路径、底图来源与范围。汇编时有缺译或过期就报错停下（临时看图用 `python run.py --draft`）。

---

## 九、资料与可靠程度

- **底图**：[Natural Earth](https://www.naturalearthdata.com/) 1:10m 矢量数据（公有领域）；地形晕渲与全球底图由单仓 `core/geo/` 统一生成。黄河下游照春秋卷借《禹贡》所载的北流古河道示意（谭其骧《中国历史地图集》第一册；史前的实际河道无从确考）。
- **史料**：中国社会科学院考古研究所《中国考古学·新石器时代卷》，谭其骧《中国历史地图集》第一册原始社会遗址图，中华文明探源工程的分期，各遗址的发掘报告与简报；良渚、石峁、陶寺、南佐等的测年取通行的发表结果，有新测年修订的（如良渚的上下限）两说都写。
- **局限**：
  - 文化分布是由遗址推算的示意范围，不是考古学文化的实际分布图；遗址稀疏处（甘青西部、成都平原以外的西南、岭南、东北北部）尤其粗略，没有可靠文化可归的地方留白。
  - 年代都是约数；同一文化在各地的起止不一，节点之间的更替图上不画。
  - 传说地望都是传说，与遗址的对应（如尧都平阳与陶寺、禹都阳城与王城岗）都是一说；伏羲、女娲等更早的神话人物本图不标。
  - 文化名称、分期依通行的说法，学界另有分法的写在文化的说明里。
  - 英文据中文翻译，名称体例见 `content/en/GLOSSARY.md`。
