# 汉末三国形势图

[![中文](https://img.shields.io/badge/lang-%E4%B8%AD%E6%96%87-red.svg)](README.md) [![English](https://img.shields.io/badge/lang-English-blue.svg)](README.en.md)

黄巾起事至三国归晋（184—280）的交互历史地图，中英双语，首节点与秦汉卷末节点相接。35 个时间节点的诸侯与政权疆域，208 个郡国城邑的古今地名对照，114 场战役、47 个事件、27 处关隘、12 处都城行在，外加州界、蜀道栈道、曹魏孙吴运河三个时代专属图层。

---

## 一、直接看

单仓根目录构建后打开 **`docs/hanmosanguo/index.html`**：页面由单仓 `core/web/` 统一生成，数据、样式、脚本全部内嵌，不联网、不需要服务器。

- 语言：地图右上角「中 | EN」切换（年表、对照表视图里在内容区右上角），选择会记在浏览器里；网址末尾加 `#en` 直接打开英文版。英文界面里地图只标英文，悬停说明、索引、年表、对照表在英文名后附注汉字原名；检索中英文都可以，英文不必打变音符号。

---

## 二、线上地址

https://jackyijun.github.io/lidai-yutu/hanmosanguo/

旧版（原仓库 `Jackyijun/hanmosanguo-map` 发布的页面）：https://jackyijun.github.io/hanmosanguo-map/

---

## 三、本地构建

在单仓根目录构建（Python 版本与依赖见单仓 README）：

```bash
python run.py hanmosanguo  # 本卷第 1 段 → 统一引擎重算疆域（engine.json）→ v1 数据 → docs/hanmosanguo/index.html
python run.py --web        # 不重算，只由各卷的 source.json、engine.json 重建 v1 数据与页面
```

本目录的 `run.py` 是第 1 段：由 `content/` 的史料与 `geodata/` 的底图写出 **`source.json`**（节点归属、文字、条目与底图，不含疆域与配色，入库），单仓由它转成 v1 数据。疆域由统一疆域引擎（单仓 `core/engine/`）按各节点的归属推算，结果存在本目录的 `engine.json`（入库）；颜色由单仓 `global/palette.toml` 定；页面由单仓 `core/web/` 生成。

| 命令（本目录） | 作用 |
|---|---|
| `python run.py` | 检查底图 → 各节点归属（连同各点的州块）、底图与条目 → 汇编 `source.json` |
| `python run.py --html` | 跳过前两步，只重新汇编（只改了英文译文时用） |
| `python run.py --draft` | 英文有缺译或过期时也照常汇编（缺译处临时显示中文）；不加时会报错停下 |
| `python tools/i18n.py status` | 英文版状态：缺译、过期、未登记指纹各多少条（详见第七节） |

改了 `content/` 以后，从单仓根目录 `python run.py hanmosanguo` 重建这一卷（第 1 段、疆域、页面一次做完）。只在本目录跑 `run.py` 不会更新 `engine.json` 和页面；归属变了而疆域没重算时，单仓 `python run.py --web` 发现引擎输入的指纹对不上，会停下。

同一份输入，`source.json` 逐字节一致，可以用 git 追踪改动。

底图（`geodata/base.json`）随项目附带，离线也能构建。

---

## 四、目录结构

```
eras/hanmosanguo/
├── run.py                 第 1 段构建入口：→ source.json
├── era.toml               卷的基本信息（卷次、首屏、统一引擎的设置、衔接、页面文字）
├── source.json            ★ 第 1 段的产物（入库）：节点归属、文字、条目与底图，单仓的 v1 数据由它转出
├── engine.json            统一疆域引擎算出的各节点疆域与州界（入库；单仓 python run.py hanmosanguo 时重算）
├── short.tsv              时间轴短标题
├── README.md              说明（中文）
├── README.en.md           说明（英文）
├── content/               ★ 史料内容（手写，主要改这里）
│   ├── seeds.py           921 个归属点（连同 hanxian.tsv 的三百多个）：东汉郡国治所、城邑、只参与分区的辅助点、部族分区点；各点的可达倍数、三国与晋所属的州
│   ├── names.tsv          名称沿革：各点的城名、哪年是哪个郡国的治所、哪年才有这座城，附出处
│   ├── hanxian.tsv        照《汉书·地理志》《续汉书·郡国志》的县表补的县点，画州界和各家的地盘用，不显示；秦汉卷也读这张表
│   ├── units.py           53 个政权、诸侯、部族与弃地：名称、介绍
│   ├── nodes.py           35 个时间节点：年号、标题、概述，以及当年哪些郡国换了主人
│   ├── items.py           都城、战役、关隘、事件、诸族、山脉与水系改名、运河、古道栈道
│   ├── falls.tsv          灭国表：年份、亡国（地图上的国名）、经过与英文，各卷同一写法（见 core/web/README.md「灭国表」）
│   └── en/                ★ 英文版：与上面各文件一一对应的译文（JSON）、zh.lock.json 中文指纹、GLOSSARY.md 译名体例
├── src/
│   ├── config.py          路径、首屏节点
│   ├── fetch_data.py      检查底图
│   ├── build.py           各节点归属与各点的州块、底图与条目，输出 build/geo.json、data.json
│   ├── assemble.py        并入英文、检查缺译，汇编成 source.json
│   └── i18n.py            英文版：列出需要翻译的条目、检查缺译与过期、把译文并入数据
├── geodata/
│   └── base.json          底图：陆地、湖泊、河流、今省界、今国界、荒漠、山脉脊线（已编码）
├── tools/
│   └── i18n.py            英文版维护：status / todo / lock / table
└── build/                 中间产物（可随时删除）
```

---

## 五、工作原理

```
content/*.py ─────┐
                  ├─► build.py ─► build/*.json ─► assemble.py ─► source.json ─► 单仓 core/：统一引擎疆域、v1、页面
geodata/ (底图) ───┘
```

### 1. 为什么疆域要“算”出来

汉末群雄没有现成的边界数据。史书能确定的大多是“某年某郡归某人”，而汉代郡界大体“随山川形便”。所以这里的做法是：

1. 只手写**郡国（城邑）→ 诸侯 → 政权**的归属及其变化年份（`nodes.py`）；
2. 用一张“通行代价”地图让计算机推出郡与郡之间的分界，让分界尽量落在山脊和大河上。

### 2. 从史料到页面

1. **归属与条目**（`build.py`）：由 `nodes.py` 得出每个节点各点归哪家诸侯、各诸侯属哪个政权；没有单写的城邑、县点随所属的郡国，写了 `sui` 的，写的那一点归谁它就归谁。各点在三国、晋所属的州写在 `content/seeds.py`（`wei`、`jin`、`wu`），这里逐节点算出各点的州块，写进节点的 `zn`。
2. **汇编**（`assemble.py`）：并入英文，查有没有缺译、过期，写出 `source.json`。
3. **疆域**：统一疆域引擎（单仓 `core/engine/`）从各归属点出发，把陆地分给走过去最近的点，结果存在本目录的 `engine.json`。外缘按可达代价定（`era.toml` 的 `[engine]` 写 `outer = "reach"`）：够不着的地方是无主地，如漠北深处、青藏腹地。推算范围是 72°—136°E、14°—55°N。各点够得着多远写在 `content/seeds.py` 的 `R=`，缺省按类型取 `REACH`。
4. **州界**：也由引擎描，照「诸侯 × 州」分块，州界与诸侯界重合的地方是同一条线。
5. **颜色与页面**：颜色在单仓 `global/palette.toml`，页面由单仓 `core/web/` 出，本卷不同的文字与开关写在 `era.toml` 的 `[web]`。

### 3. 本卷特有的画法

- 着色可在“诸侯”（实际控制）与“政权”（名义所属）间切换；公孙氏、士燮、张鲁、黑山加斜线表示名义臣属、实则自立。
- 弃地（北边羌胡杂居的诸郡、213 年曹操徙民后的江淮之间）和部族一样用淡色虚线，不算政权。
- 时代专属图层：州界（220 年前东汉十三州，三国按魏蜀吴各自的州，晋按太康十九州，其中秦、宁、平三州到置州那一年才有）、古道栈道（八条蜀道与卢龙道）、运河（按开凿年份出现）。

---

## 六、常见修改

**改某年某郡的归属**：在 `content/nodes.py` 对应节点的 `ops` 里加一项。每个节点继承上一节点的全部归属，只写变化的部分：

```python
("J", "南郡", "孙")        # 整个郡（含所属城邑）
("C", "柳城", "曹")        # 单个城邑或辅助点
("Z", "冀州", "曹")        # 整个州
("G", "乌桓", "鲜卑")      # 部族分区组
("ID", "黑山", "黑山")     # 以某前缀开头的所有点
("REPL", "孙", "晋")       # 整体替换
```

**新增一个城邑**：在 `content/seeds.py` 加一行 `C("名", "所属郡", 经度, 纬度, "今地", "按语")`，它会自动跟随所属郡的归属；需要单独易手时再在 `nodes.py` 里写；改过名的、当过郡治的、本卷中途才有的，在 `content/names.tsv` 里加一行；本卷中途才有的，秦汉卷的 `content/names.tsv` 也要加一行，写「不画」。只为画准界线补的点写成 `R("名", "所属郡", 经度, 纬度, loc=True)`，不标名，也不进全局地点表；所属的郡分在两家手里的，加 `sui=[(起年, "点的 ID")]`，从那年起那一点归谁它就归谁；只在几年里参与分区的，加 `a=(起年, 止年)`，到止年那年就退出。补的若是《汉书·地理志》《续汉书·郡国志》里有的县，就写进 `content/hanxian.tsv`，和秦汉卷共用，写法见表头，改了要 `python run.py hanmosanguo`（秦汉卷跟着重建）。`seeds.py` 里的三段补点（荆、扬、交三州交界，其余各州交界，汉水两岸）秦汉卷也在用，不取的写在 `eras/qinhan/content/seeds.py` 的 `DROP`；另有六点（同文件的 `SAME`）和秦汉卷自己的点同在一处，挪动要两卷一起改。挪动坐标，要连战国卷里同名的点一起改（在 `eras/zhanguo/era.toml` 的 `sub.extra`，或 `eras/zhanguo/content/seeds.txt`，后者春秋卷有相同的一份，两份同改；战国卷没有同名点的不用管），再 `python run.py zhanguo hanmosanguo`（动了 `seeds.txt` 的要加上 `chunqiu`）；改所属郡，要看 `eras/qinhan/content/seeds.py` 末段的西汉归属是否跟着变。

**改某郡在三国、晋所属的州**（州界按它分块）：在 `content/seeds.py` 那个郡国的一行写 `wei="…"`（魏）、`jin="…"`（晋，太康十九州）、`wu="…"`（吴）；中途才改属的写成 `[(起年, "…")]`，起年以前算没写（如 269 年才置的秦州，`jin=[(269, "秦州")]`）。晋没写 `jin` 的随 `wei`，都没写的用东汉的州（`j`）；城邑、辅助点没写的随所属郡国；郡治与属县后来不同州的（江夏郡、颍川郡、北海国、辽西郡），郡治的另写在 `here=dict(…)` 里；蜀汉境内一律算益州。

**改城名、郡名的沿革**：在 `content/names.tsv` 改那一点的一行，写法见表头。「城名」写哪年叫什么，「郡治」写哪年是哪个郡国的治所，「起显」写哪年才有这座城；每个名字的英文写进 `content/en/seeds.json` 那一点的 `n`（城名）、`jn`（郡名），中文名作键。地图上写城名，郡治的郡名括注在后面，旁边没有空地的只写城名；`era.toml` 的 `jun_tag_skip` 列的几处都城不注。`nodes.py`、`content/en/` 和全局表都按点的 ID 认，改名不改 ID。秦汉卷 184 年的城名跟着本卷，改了要 `python run.py hanmosanguo`（秦汉卷跟着重建）；它自己写了那一点沿革的，要和 `eras/qinhan/content/names.tsv` 一起改。

**改某点的外缘远近**：在 `content/seeds.py` 那一行写 `R=倍数`（缺省按类型见文件开头的 `REACH`），倍数越小，这个点的疆域伸得越短，更远处留作无主地。

**新增一场战役**：在 `content/items.py` 的 `BATTLES` 加一行（古名、今地、经纬度、年份、显示年代、胜负、主将、按语）。事件加在 `EVENTS`；持续多年的在 `EVENT_END` 写止年，建成后一直在的（如铜雀台）再列进 `EVENT_LAST`。

改完在单仓根目录 `python run.py hanmosanguo`（疆域要重算），打开 `docs/hanmosanguo/index.html` 检查。

**新增或改动了任何中文**（点、条目、单位、节点说明……）：同时补写或改写 `content/en/` 里的英文，否则严格构建会报缺译或过期，见第七节。

**改颜色**：在单仓 `global/palette.toml` 里改这个政权（按全局 ID，见 `global/polities.jsonl`）的浅、深两色，再在单仓根目录 `python run.py --web`；同一政权在各卷同色。

**改页面样式或交互**：页面模板在单仓 `core/web/`（各卷共用，各卷不同的文字与开关写在 `era.toml` 的 `[web]`），改后在单仓根目录 `python run.py --web`。

---

## 七、英文版

中文是源文本，英文按同样的键写在 `content/en/` 里：

| 文件 | 内容 | 键 |
|---|---|---|
| `units.json` | 政权、诸侯、部族：全称 `n`、地图短名 `s`（可省）、说明 `note` | 单位键（如 `曹`） |
| `labels.json` | 节点里的当年别名（如「魏王曹操」） | 中文别名 |
| `seeds.json` | 郡国城邑：今地 `mod`、按语 `note`、各时期名称 `n`、所治郡名 `jn` | 点的 ID |
| `items.json` | 条目：`old` `mod` `note` `yt` `sides` `cmd` | `类别:古名`（如 `battle:官渡之战`）；同名的加 `#2`、`#3` |
| `snaps.json` | 时间节点：年号 `era`、蜀吴年号 `era2`、标题 `t`、概述 `d` | 年份 |
| `misc.json` | 今省名 `prov`、州名 `zhou` | 中文名 |

`zh.lock.json` 记着每条英文写成时对应中文的指纹（sha1 前 10 位）。中文改了而英文没改，构建就报“过期”。译名与写法的规矩见 `content/en/GLOSSARY.md`（拼音、外国地名、农历月份、战役胜负的写法等）。

**改了中文之后**，先在本目录跑一遍 `python run.py`，把新中文读进中间产物（英文还没补，它会停在最后的汇编，不要紧）。然后：

1. `python tools/i18n.py status` 看有几条缺译、过期；
2. `python tools/i18n.py todo` 列出这些条目的中文，到对应 JSON 里补写或改写英文；
3. `python tools/i18n.py lock` 记下新的中文指纹；
4. `python run.py --html` 重新汇编 `source.json`（严格模式，缺译会报错），再在单仓根目录 `python run.py --web`。

`python tools/i18n.py table` 导出全部中英对照到 `build/i18n-review.tsv`，便于审校。

---

## 八、调参

疆域的推算参数不在本卷：统一引擎的通用参数在单仓 `core/engine/config.toml`，本卷的外缘、推算范围等写在 `era.toml` 的 `[engine]`；颜色在单仓 `global/palette.toml`。

本卷 `src/config.py` 里只有路径与首屏节点 `FIRST_YEAR`。各点的可达倍数（引擎按它定外缘）写在 `content/seeds.py`：`R=` 写在点上，缺省按类型取 `REACH`（郡国 0.759、城邑 0.467、辅助点 0.642）。

---

## 九、资料与可靠程度

- **疆域归属**：依据《后汉书》《三国志》《资治通鉴》《晋书》与谭其骧《中国历史地图集》第二、三册的大意推定，由 AI 协助编写，未逐条核对原文。大的格局和关键年份比较可靠；某郡某年的具体归属、边缘地区（西域、漠北、南中、辽东以东）的范围较粗略。
- **边界线**：完全是推算的示意线，只表示“这一带属于这一方”，不代表史书里有这样一条界线。
- **演义与正史**：《三国演义》的虚构情节（温酒斩华雄、三英战吕布、过五关、空城计、华容道义释等）不列为战役，只在相关条目按语里注明出入。
- **底图**：陆地、湖泊、河流、今国界来自 Natural Earth 1:10m（公有领域）；今省界与山脉脊线为手绘简化，沿用自《唐宋之际形势图》。
- **英文版**：据中文翻译，名称体例见 `content/en/GLOSSARY.md`；月份是农历月序，不换算公历。
