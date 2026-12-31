# 两晋十六国南北朝形势图

[![中文](https://img.shields.io/badge/lang-%E4%B8%AD%E6%96%87-red.svg)](README.md) [![English](https://img.shields.io/badge/lang-English-blue.svg)](README.en.md)

280—581 年，从西晋灭吴统一到隋文帝代周，122 个时间节点：八王之乱、永嘉之乱、五胡十六国、东晋与南朝宋齐梁陈、北魏统一北方、东西魏与北齐北周，直到隋朝建立。视野西至东罗马与萨珊波斯，北至漠北草原，南至狮子国与南海诸国，凡与华夏有往来的都画在图上。含方镇着色、17 条行军与行程路线（祖逖北伐、法显西行、刘裕北伐、侯景之乱等）、古今地名对照、年表与对照表，中英双语。单文件网页，无外部依赖。

本图与《汉末三国形势图》《隋至盛唐形势图》首尾相接：280 年节点照搬《汉末三国形势图》末节点的疆域、颜色与国名，581 年节点照搬《隋至盛唐形势图》首节点，三卷连起来看不出换了图（见第五节「两端衔接」）。

## 一、直接看

单仓根目录构建后打开 **`docs/liangjin-nanbeichao/index.html`**：页面由单仓 `core/web/` 统一生成，数据、样式、脚本全部内嵌，不联网、不需要服务器。右上角「中 | EN」切换中英文。

- **时间轴**：每个节点一格，格下写当年的晋、南朝年号，北方诸国年号写在说明栏开头；刻度圆点虚线圈为西晋、实线圈为东晋十六国、方点为南北朝。▶ 播放，旁边的「1× / 2×」切换倍速；键盘 ← → 逐个节点走。
- **着色**：「政权」按政权分色；「方镇」把西晋诸王、东晋南朝的方镇、北魏末年的尔朱氏与高欢等单独着色。斜线为名义臣属、实则自立；虚线疆域为部族。
- **视野**：下拉框里有 23 个视野，从「八王·永嘉」「十六国·北方」「南北对峙」到「萨珊·东罗马」「天竺·狮子国」「南海诸国」。
- 战役与事件只显示当前节点所涵盖的时段（上一节点之后至本节点）；建成后一直在的（石窟、寺院、碑，如云冈石窟、好太王碑），以后各期画空心三角。行军路线本期走过的一段画实线带箭头，此前走过的画虚线；沿途没有城点的地方画小点、写地名。点击任何疆域、城邑、战役、山川都有说明。

## 二、线上地址

https://jackyijun.github.io/lidai-yutu/liangjin-nanbeichao/

旧版（原仓库 `Jackyijun/liangjin-nanbeichao-map` 发布的页面）：https://jackyijun.github.io/liangjin-nanbeichao-map/

## 三、本地构建

在单仓根目录构建（Python 版本与依赖见单仓 README）：

```bash
python run.py liangjin-nanbeichao  # 本卷第 1 段 → 统一引擎重算疆域（engine.json）→ v1 数据 → docs/liangjin-nanbeichao/index.html
python run.py --web                # 不重算，只由各卷的 source.json、engine.json 重建 v1 数据与页面
```

本目录的 `run.py` 是第 1 段：由 `content/` 的史料与 `geodata/` 的底图写出 **`source.json`**（节点归属、文字、条目与底图，不含疆域与配色，入库），单仓由它转成 v1 数据。疆域由统一疆域引擎（单仓 `core/engine/`）按各节点的归属推算，结果存在本目录的 `engine.json`（入库）；颜色由单仓 `global/palette.toml` 定；页面由单仓 `core/web/` 生成。

| 命令（本目录） | 作用 |
|---|---|
| `python run.py` | 检查底图 → 底图（`build/geo_base.json`）→ 各节点归属与条目 → 汇编 `source.json` |
| `python run.py --html` | 已有底图就不重做，只重新汇编（只改了 `content/` 的归属或文字时用） |
| `python run.py --draft` | 英文有缺译或过期时也照常汇编（缺译处显示中文）；默认严格，会停下 |

改了 `content/` 以后，从单仓根目录 `python run.py liangjin-nanbeichao` 重建这一卷（第 1 段、疆域、页面一次做完）。只在本目录跑 `run.py` 不会更新 `engine.json` 和页面；归属变了而疆域没重算时，单仓 `python run.py --web` 发现引擎输入的指纹对不上，会停下。

同一份输入，`source.json` 逐字节一致，可以用 git 追踪改动。

## 四、目录结构

```
eras/liangjin-nanbeichao/
├── run.py              第 1 段构建入口：→ source.json
├── era.toml            卷的基本信息（卷次、首屏、统一引擎的设置、衔接、页面文字）
├── source.json         ★ 第 1 段的产物（入库）：节点归属、文字、条目与底图，单仓的 v1 数据由它转出
├── engine.json         统一疆域引擎算出的各节点疆域（入库；单仓 python run.py liangjin-nanbeichao 时重算）
├── short.tsv           时间轴短标题
├── README.md           说明（中文）
├── README.en.md        英文说明，与 README.md 一一对应
├── content/            史料（手写）
│   ├── seeds.py        601 个归属点：郡县治所 193、城邑 136（显示），仅参与分区的辅助点 272；含今地
│   ├── names.tsv       名称沿革：显示的 329 个点哪年叫什么、是哪个州哪个郡的治所、哪年才有这座城，附出处
│   ├── bianjie.py      边地辅助点的归属：随附近的州镇（锚点）走，在各节点的归属定好以后套用
│   ├── groups.py       归属点分组（#关中、#河西、#淮南……），写节点时用
│   ├── units.py        219 个单位：政权 131、方镇 44、部族 44；名称、按语
│   ├── snaps.py        时间节点的写法与汇总；节点本身分写在下面四个文件
│   ├── snaps_xijin.py  西晋 280—316（20 个节点）
│   ├── snaps_dongjin.py 东晋十六国前期 318—383（27 个）
│   ├── snaps_shiliu.py 十六国后期 384—439（32 个）
│   ├── snaps_nanbei.py 南北朝 442—581（43 个）
│   ├── items.py        关隘、山脉、河湖、运河、荒漠的按语（沿用唐宋图几何，按本期改写）
│   ├── items_hist.py   都城 85、战役 108、事件 65、诸族 27、行军与行程路线 17
│   ├── falls.tsv      灭国表：年份、亡国（地图上的国名）、经过与英文，各卷同一写法（见 core/web/README.md「灭国表」）
│   ├── frontier.py     全图外缘（东段、北段沿用隋唐图，向西、向南放宽；统一引擎按它定推算范围）
│   ├── junction.py     280、581 两个衔接节点上，邻卷范围以内各点的归属（照邻卷定，逐点写明）
│   └── en/             英文译文（units、labels、seeds、items、snaps、misc 六个 json）、zh.lock.json 指纹与 GLOSSARY.md 译名体例
├── src/
│   ├── config.py       路径与底图范围
│   ├── fetch_data.py   校验 geodata/，缺失时从 GitHub 下载固定版本
│   ├── build.py        底图与汇编，输出 build/*.json
│   ├── basemap.py      底图：陆地、湖泊、河流、运河、荒漠、今国界、今省界
│   ├── compile_data.py 各节点归属（衔接节点在邻卷范围以内取 content/junction.py）、底图、条目 → GEO / DATA
│   ├── items_build.py  条目汇编：都城、战役、事件、山川、路线、诸族
│   ├── i18n.py         英文版：检查缺译与过期、把译文并入数据
│   └── assemble.py     并入英文、检查缺译，汇编成 source.json
├── geodata/            底图，随仓库附带，离线可构建
├── tools/
│   └── i18n.py         英文维护：status / todo / lock / table
└── build/              中间产物
```

## 五、工作原理

**第 1 段**：`build.py` 检查底图 → `basemap.py` 出底图 → `compile_data.py` 按 `content/snaps_*.py` 定各节点的归属（衔接节点照搬邻卷，见下）→ `items_build.py` 汇编条目 → `assemble.py` 并入英文，写成 `source.json`。

**逐节点的归属**：每个节点在上一节点的归属上改动（`own` 覆盖、`move` 整体改归）。高句丽、柔然、高车起初按部族画，后来在节点里写 `kd` 改按政权画（高句丽 313 年、柔然 402 年、高车 494 年起）。

**疆域**：统一疆域引擎（单仓 `core/engine/`）从各归属点出发，把陆地分给走过去最近的点，结果存在本目录的 `engine.json`。外缘是手绘的，写在 `content/frontier.py`（`era.toml` 的 `[engine]` 写 `outer = "frontier"`）：东段、北段同隋唐卷；西至爱琴海，收入东罗马的小亚细亚、叙利亚、埃及，萨珊全境，高加索与阿拉伯半岛，黑海、里海以北草原；南至狮子国、马来半岛、苏门答腊、爪哇。

**颜色与页面**：颜色在单仓 `global/palette.toml`，页面由单仓 `core/web/` 出，本卷不同的文字与开关写在 `era.toml` 的 `[web]`。

**两端衔接**：两个衔接节点的疆域由单仓 `core/v1/engine_geom.py` 照搬邻卷的 `engine.json`，581 年在隋唐卷的手绘外缘以内，280 年在汉末卷的推算范围以内，邻卷没有的政权照本卷画；本卷第 1 段按 `content/junction.py` 逐点写明的归属，定这两年邻卷范围以内各点的归属；页面上这两个节点显示的归属，再由单仓按照搬来的疆域对齐（`core/v1/engine_geom.py` 的 `align_own`：点落在画出来的哪个单位里就归哪个，压在界线上的归最近的一块，落在空白处的不归）。581 年这条衔接在 `global/junctions.toml` 里写 `trim = true`：本卷的单位越过隋唐卷推算范围、与照搬部分不相连的碎块不要（波斯在里海东岸的一条），隔海的阿曼写在 `trim_keep` 里照留。

- **280 年**：汉末卷没有的政权（天竺、乌孙、挹娄、苏毗、扶南、倭等）照本图画；两卷都有的（晋、鲜卑、羌等）只照汉末卷，它留白的地方也留白。它的推算范围以外由本图推算。280 年到下一节点（289 年）之间，西北、东北的界线改按本图的归属点推算，有一次小幅跳变。
- **581 年**：点名从这一年起改用隋唐卷的开皇州名、郡名，城名后面不再加括号，隋、高句丽、倭、高昌、吐蕃、羊同的都城名与隋唐卷一致，节点概述也取自隋唐卷。
- `content/junction.py` 是冻结的：邻卷改了衔接节点，这里的归属不会跟着变；页面上显示的归属另由单仓对齐（见上）。

## 六、常见修改

- **改某个节点的归属**：编辑 `content/snaps_*.py` 里该节点的 `own`（单位 → 归属点列表，`#关中` 之类是 `groups.py` 里的分组），然后在单仓根目录 `python run.py liangjin-nanbeichao`（疆域要重算）。同一节点里后写的单位优先；组里个别城和整组不是一家的，另写在 `but` 里。
- **加一个郡县或辅助点**：在 `content/seeds.py` 加一行（`键|名|今地|经度|纬度|类型|区域`，类型 z 郡治、c 城邑、r 仅参与分区），z、c 两类另在 `content/names.tsv` 加一行，再在节点里分配归属，然后在单仓根目录 `python run.py liangjin-nanbeichao`（疆域要重算）。边外的辅助点（区域 `BJ`）和莫贺延碛、居延、阿拉善、河套、漠南、武都、阴平、伊吾等点的归属写在 `content/bianjie.py`：`'点 点': [(起年, 规则), …]`，规则写锚点名就是随那个州镇走，`'=单位'` 就是归这个单位，`None` 就是从此照节点里的写法；它在 `own`、`move` 之后套用，节点里再写这些点不起作用。只用到某一年以前的辅助点，另在同一文件的 `UNTIL` 写从哪一年起不再参与分区。
- **改城名、州治、郡治的沿革**：在 `content/names.tsv` 改那一点的一行，写法见表头。「城名」写哪年叫什么，「州治」「郡治」写哪年是哪个州、哪个郡国的治所，「起显」写哪年才有这座城；每个名字的英文写进 `content/en/seeds.json` 那一点的 `n`（城名）、`zn`（州名）、`jn`（郡名），中文名作键。地图上写城名，是州治的后面括注州名，不是州治、是郡治的括注郡名，旁边没有空地的只写城名。节点、`content/en/` 和全局表都按点的 ID 认，改名不改 ID。280 年的城名要和汉末卷的 `content/names.tsv` 一致，581 年的点名要和隋唐卷一致。
- **改按语、战役、事件、都城、路线**：编辑 `content/items_hist.py`、`items.py` 或 `units.py`，本目录 `python run.py --html`，再在单仓根目录 `python run.py --web`。路线的点写成（经度, 纬度, 年 + 月/12, 地名），只为画出弯折的点地名写空；事件持续多年的写止年 `y1`，建成后一直在的（如云冈石窟）再写 `last=True`。
- **改外缘**：编辑 `content/frontier.py`，然后在单仓根目录 `python run.py liangjin-nanbeichao`（统一引擎按它定推算范围）。
- **改样式或交互**：页面模板在单仓 `core/web/`（各卷共用，各卷不同的文字与开关写在 `era.toml` 的 `[web]`），改后在单仓根目录 `python run.py --web`。
- **改颜色**：在单仓 `global/palette.toml` 里改这个政权（按全局 ID，见 `global/polities.jsonl`）的浅、深两色，再在单仓根目录 `python run.py --web`；同一政权在各卷同色。
- **改了中文文字**：先在本目录 `python run.py --html`，把新中文读进中间产物（它会报「过期」停下，不要紧）；改好对应的英文，`python tools/i18n.py lock`，再 `python run.py --html`，最后在单仓根目录 `python run.py --web`。

## 七、英文版

页面右上角「中 | EN」切换，默认中文；网址加 `#en` 直接打开英文，选择记在本机（localStorage 键 `lidai-yutu:lang`，各卷与首页共用）。英文模式下地图只标英文，悬停说明、索引、年表、对照表在英文名后附汉字原名；北方年号、两端衔接说明、视野名与图例脚注都有英文。

- **译文**：写在 `content/en/`——`units.json` 政权、方镇、部族（全称、地图短名、说明），`labels.json` 节点里的当年别名，`seeds.json` 郡县城邑（今地 `mod`、各时期城名 `n`、所治的州 `zn`、所治的郡 `jn`），`items.json` 条目（键为「类别:古名」，同名的加 @政权 或 @今地；路线各点地名记在 p 下），`snaps.json` 节点（年号、北方年号、标题、概述），`misc.json` 今省名。构建时由 `src/i18n.py` 并入。
- **防过期**：`content/en/zh.lock.json` 记下每条英文所据中文的指纹（sha1 前 10 位）。中文一改、英文没跟着改，构建就报「过期」停下；`python run.py --html --draft` 可先出草稿。
- **维护**：`python tools/i18n.py status` 查缺译、过期条数；`todo` 列出待译中文；`lock` 在改完英文后登记指纹；`table` 导出中英对照表 `build/i18n-review.tsv`。
- **体例**：见 `content/en/GLOSSARY.md`。与汉末三国、隋至盛唐两卷同名同译；州作政区译 X Province，作州治地名、括注在城名后面和写在提示框州治里的，照隋唐卷连写（Yongzhou）；农历月照写（3rd month, 383），不换算公历；同名战役补年份。

## 八、调参

疆域的推算参数不在本卷：统一引擎的通用参数在单仓 `core/engine/config.toml`，本卷的外缘是手绘的，外缘以内就是推算范围，写在 `content/frontier.py`（`era.toml` 的 `[engine]` 写 `outer = "frontier"`）；颜色在单仓 `global/palette.toml`。

本卷 `src/config.py` 里只有路径与底图范围。

## 九、资料与可靠程度

疆域据《晋书》、南北八史（《宋书》《南齐书》《梁书》《陈书》《魏书》《北齐书》《周书》《南史》《北史》）、《资治通鉴》、《十六国春秋》辑本及谭其骧《中国历史地图集》第三、四册大意推定，以郡县为单位、沿山川划界，仅为示意。十六国更迭频繁，一年之内数易其主的地方按年末形势画；只占一两座城的地方势力，占到年末的也单独上色，史书没写谁占着的地方按前后记载推定；名义臣属、实则自立的方镇与附庸画斜线；草原、高原诸部并无确切界线。萨珊、罗马、天竺、南海诸国只画大势，据通行的世界史地图集。今地取遗址或所在城市。

底图：Natural Earth 5.1.2（陆地、湖泊、河流、今国界），河湖运河、今省界与部分山川关隘沿用《唐宋之际形势图》。
