# Qin and Han

[![中文](https://img.shields.io/badge/lang-%E4%B8%AD%E6%96%87-red.svg)](README.md) [![English](https://img.shields.io/badge/lang-English-blue.svg)](README.en.md)

An interactive historical map from the Qin empire to the Yellow Turbans (212 BC–AD 184), in Chinese and English; Volume V of the Historical Atlas of China. It has 57 snapshots, 16 of them, covering the fall of Qin and the Chu–Han contention (209–202 BC), month by month. The first snapshot joins the last snapshot of the Warring States volume and the last joins the first snapshot of the Late Han and the Three Kingdoms volume, with identical territory and colors at both junctions. The allegiance of 171 commanderies and kingdoms (the Qin commanderies, the Western Han commanderies and kingdoms of AD 2, and those of the Eastern Han) is recorded at every snapshot, and the map can be colored by state or by commandery. There are also 87 states and tribal peoples, 26 capitals, 50 battles, 37 events, 32 passes and 16 peoples on the frontiers, and three layers: commandery boundaries, long walls and roads, and campaign routes (31, advancing snapshot by snapshot: the stretch covered by the current snapshot is drawn solid with arrows, earlier stretches dashed). In the commanderies view the Xiongnu are divided according to the *Shiji*, the *Han shu* and the *Hou Han shu* (the chanyu's own domain, the Wise Kings of the Left and Right, the Hunye and Xiutu kings and others). North of the Gobi the map marks Mount Langjuxu, Mount Guyan, the Hanhai (following the Lake Baikal view) and Mount Yanran (where the Yanran inscription was found in 2017), and places Zhao Xin's fort, whose site is disputed, approximately at the southern foot of the Khangai Mountains; the Honggou canal follows the same course as in the Warring States volume and is drawn above the imperial highway. The Mu Us sands are not drawn, since open drifting sand appeared there only in the later Tang. The view reaches west to eastern Parthia (55°E).

---

## 1. Viewing

- Online: https://jackyijun.github.io/lidai-yutu/qinhan/
- Locally: build from the repository root and open `docs/qinhan/index.html` (data, styles and script are all embedded; no network needed).
- Deep links: after `#` the address bar records the current snapshot, selection, view, coloring, zoom and language, e.g. `#y=-206.2&sel=polity:西楚&lang=en`. Monthly snapshots are written as year.month in the *Zizhi tongjian* reckoning: `-206.2` is the 2nd month of Han year 1 (the Eighteen Kings enfeoffed).

## 2. Building

From the repository root:

```bash
python run.py qinhan        # full build (see below)
python run.py --web         # no territory computation: rebuild the global tables, v1 data and pages from each volume's source.json and engine.json
```

The territory comes from the unified engine (`core/engine/`), as in the other volumes:

1. `eras/qinhan/src/build.py` turns the source material into ownership data, text and entries, and `src/assemble.py` assembles them into `source.json` (no territory; tracked);
2. this is converted to a v1 bundle, and `core/engine/build.py qinhan` computes the commanderies' territory at every snapshot; the result is copied to `eras/qinhan/engine.json` (tracked);
3. when the repository generates the v1 data (`core/v1/engine_geom.py`), the territory is merged in: the junction snapshots at either end copy their territory from the neighboring volumes (see "Computation and junctions" below), and the commandery boundaries and names (`zb` and `zl` in the v1 snapshot's `ext`) are derived from the commanderies as finally drawn (`unit_lines` and `unit_label_min` under `[engine]` in `era.toml`); then the page is made.

When working inside this folder only:

```bash
cd eras/qinhan
python run.py               # source → ownership, text and entries → source.json
python run.py --html        # only reassemble source.json (when build/ already holds the results of an earlier run)
python run.py --base        # first regenerate the base map geodata/base.json (after changing src/basemap.py)
```

After changing ownership (`content/seeds.py`, `nodes*.py`, `yange.tsv`, or `content/hanxian.tsv` in the Late Han volume), run the full build from the repository root; otherwise the territory stays as it was after the last full build. After changing only text, `python run.py` here followed by `python run.py --web` at the root is enough.

## 3. Dates

Years follow the *Zizhi tongjian*: before the Taichu calendar reform (104 BC) the year began in the 10th month, so the 10th to 12th months belong to the new year. The Battle of Gaixia, for example, in the 12th month of Han year 5, is dated 202 BC, month 12, which comes before month 1 of the same year.

- The source material always gives the reckoned year and month (`node(key, year, month)` in `content/nodes.py`, and the years of entries).
- The build converts them into a month index in true order, t = (calendar year) × 12 + month − 1 (`nodes.t_of`): before Taichu, the 10th to 12th months take the previous year. Yearly snapshots give no month and take the 9th month (the end of the year) before Taichu and the 12th after it.
- The page converts back to the reckoned year for display (`yParts` / `yTxt` / `sLab` in the template); positions on the timeline follow the true order.

## 4. Where the territory comes from

### Ownership points (`content/seeds.py`)

- The commandery seats, towns and reference points of the Late Han volume (coordinates copied, with the town's name of AD 184 and its English, e.g. Moling, not Jianye; notes not copied);
- the Qin commandery seats of the Warring States volume (used only for the partition, not labeled);
- about a hundred points borrowed from the Warring States volume to draw the Qin commandery boundaries (`ZGP`): some Qin counties have no point of this volume nearby and would otherwise fall into a neighboring commandery. The borrowed points take their coordinates and Qin commanderies from that volume (`content/seeds.txt`, and `sub.fixed` and `sub.extra` in `era.toml`). Those not marked `None` take part in the partition only at the snapshots of 212–180 BC, with two exceptions: Lishui stays through 154 BC as a reference point for Dong'ou, and Qian (now Huoshan) through AD 27, to separate Li Xian's Lujiang from Lu'an. The sixty or so points marked `None` (thirty-odd along the borders of the provinces of Jing, Yang and Jiao, and twenty-odd others, such as Xinyang, Suizhou, Lushi and Ye County) stay through AD 184, so that the commandery boundaries, and Han's borders with Nanyue and Minyue, are consistent from one snapshot to the next. The points marked `None` are in the Late Han volume too, and the build stops if the coordinates in the two volumes differ. Their Eastern Han commanderies are read from the Late Han volume; where the Western Han commandery was different, it is given in `XO`. The borrowed points are not shown and stay out of the global place table;
- the points the Late Han volume adds to get provincial and state borders right (those written with `loc=True`): these too are not shown and stay out of the global place table. The Qin commandery boundaries are already fixed by the points from the Warring States volume, so most of these points join the partition only from 164 BC, when the map changes over to Han commanderies and kingdoms, those in Lingnan, the southwest and southern Gansu only from 111 BC, and a few in central Gansu and southern Ningxia from 127 BC (`SINCE`, which also applies to about ten of the points marked `None` above). Where the Warring States volume has a point of the same name, the coordinates must match, or the build stops. Points not needed here are listed in `DROP`; a few that the Late Han volume added at the positions of this volume's own points (such as `延安` (Yan'an), which is this volume's `高奴` (Gaonu)) are not taken a second time and are listed in `SAME`;
- the Han county points (`content/hanxian.tsv` in the Late Han volume, four hundred of them, shared by the two volumes and named with the prefix `汉·`): every county of known location in the geographical treatises of the *Han shu* and the *Xu Han shu* was checked, and a point was added wherever one fell inside a neighboring commandery. Each row gives the commandery or kingdom the county belonged to under the Western and under the Eastern Han, and the year from which the point takes part in the partition; a county that was moved from one to another is written like `河间国>-126>勃海郡` (Kingdom of Hejian, then Bohai Commandery from 126 BC). The `汉末` (Late Han) column says how the Late Han volume uses the point. These too are not shown and stay out of the global place table;
- points added in this volume (`S()`): seats of commanderies that existed only under Western Han, the capitals of the Chu–Han kings, reference points in Lingnan, the lands of the Southwestern Yi, Korea, the Western Regions, the steppe and Central Asia, and the unowned islands of Japan, the Ryukyus, Taiwan and Jeju.

Points are labeled with the name the town had at the time; the commanderies and kingdoms are named separately, inside their boundaries. What a town was called when, and when it first existed, is written in `content/names.tsv` with the sources. A point without a row there has its name of AD 184 from the Late Han volume and is shown from the start; one with a year in the column `起显` is shown only from that year; before then it only takes part in the partition; six places that came into being only at the end of the Han (Gong'an, Xiakou, Shiyang, Baqiu, Lukou and Jian'an) are never shown. A point shown in both volumes must have the same name in 184 (only the bracketed part may differ), or the build stops. A point listed in `UNTIL` leaves the partition in that year and is no longer shown: Gaogouli in AD 107; Longyi and Linqiang take part only in AD 4–23, while Xihai Commandery existed. Feiqiu and Ju mark the same towns as the Late Han volume's points for You Fufeng and Beihai; Wangxian lay 8 km north of its point for Lelang (Chaoxian County), and the one town succeeded the other. In each of the three pairs one point takes over from the other, and the one that drops out leaves behind a point that only takes part in the partition (`废丘·后` and so on), so the boundaries do not move.

Each point has an ownership history `TL`: `[(year, owner)]`, where the owner is a state key, `@` (a commandery of the central dynasty) or `·` (no owner). For points owned by `@`, the snapshot's commandery system decides which commandery they belong to:

| System | Snapshots | Commandery of a point |
| --- | --- | --- |
| Q Qin commanderies | 212–180 BC | listed in `content/qinjun.py` (`QO` can override); borrowed points follow the tables in the Warring States volume |
| X Western Han units | 164 BC–AD 23 | converted from the Eastern Han unit by `jun.XH_OF_DH` (`XO` can override, also by period) |
| D Eastern Han units | AD 25–184 | the unit recorded in the Late Han volume (`DO` can override, also by period; a point with periods also needs its own `XO`); the ten kingdoms abolished only in AD 37 keep their Western Han counties until then (`SHENG` in `jun.py`); the Late Han volume does not draw the three dependent states of Qianwei, Guanghan and Shu separately; their seats are in `DONGHAN_EXTRA` in `jun.py` |

A point with no unit in a given system takes the unit of the nearest point that has one in that system.

### History of the commanderies and kingdoms (`content/yange.tsv`)

Once a point's commandery or kingdom is settled, this table converts it into whatever existed in the year of the snapshot. There is one row for each commandery or kingdom, giving the year it was founded, what its land belonged to before that, what it was called in which years, and the sources:

- `属陇西郡>-114>天水郡`: Tianshui was founded only in 114 BC and is drawn as part of Longxi before that;
- `属梁国>-144>济东国>-116>=大河郡>-52>东平国`: a name after `=` has no unit of its own on the map; the row's own unit is drawn and is simply labeled with the name it had that year (`lab` in the snapshot), with no new color;
- `在燕国>-154>辽东郡`: the commandery already existed but lay inside a kingdom, and is drawn as part of that kingdom.

Units not in the table either stay the same from 164 BC on or were founded in newly opened lands from Emperor Wu's reign on (the Hexi Corridor, Shuofang, Lingnan, the southwest, Korea, and the dependent states of the Eastern Han); the dates of the latter are in `TL`, `XO` and `DO` in `seeds.py`. Changes that began and ended between two snapshots cannot be seen on the map and are mostly left out. Where a commandery was formed from several others, the table names the largest contributor and the remaining points are written by period in `XO`, `DO` and the Late Han volume's `hanxian.tsv`. The "History" line in each unit's note is generated from this table. The build stops if a row names a unit that is not on the map, if its years are out of order, if it has the wrong number of columns, or if two units would carry the same name in one snapshot.

### Snapshots (`content/nodes.py`, `nodes_later.py`)

Each snapshot gives the commandery system `sys`, the central dynasty `cent`, the `groups` that merge commanderies into one unit (kingdoms, warlords), points changed only in that snapshot `ext`, which state the peoples and dependencies answer to `polmap`, names for the year `lab`, hatching `h` and capitals `seat`. From 164 BC on the vassal kingdoms are in `yange.tsv`, their extent approximated by the AD 2 units, and `groups` lists only the warlords.

### Computation and junctions

- The unified engine computes each unit's territory from the ownership points on the world-wide grid (outer edge by reach cost, `[engine]` in `era.toml`; each point's reach multiplier `R=` is set in `content/seeds.py`, and the engine reads the resulting `RM` table there directly).
- The 212 BC snapshot copies the last snapshot of the Warring States volume: the outlines of Qin and Wey and the boundaries of the 52 Qin commanderies, and the text as well. The outlines and commandery boundaries come from `eras/zhanguo/engine.json` (where the engine subdivides Qin into its commanderies), matching the Warring States page. There Qin is a single unit and here it is split into commanderies, so when the v1 data is generated Qin's outline is copied and its interior takes the Warring States volume's subdivisions, each matched one-to-one to the Qin commandery of the same name (`split_block` in `core/v1/engine_geom.py`; two blocks have different names in the two volumes, `四川` (Sichuan) and `临菑` (Linzi) there, `泗水郡` (Sishui) and `临淄郡` (Linzi) here, and are matched by the majority of this volume's ownership points inside them). Which Qin commandery each place belongs to (the Q system) is listed in `content/qinjun.py`. Every entry has been compared with the Qin map in Tan Qixiang's atlas, and where the two differ the evidence is noted at the end of the line (commanderies that only one of the two has are listed at the top of the file). The list rests on the same evidence as `sub.fixed` and `sub.extra` in the Warring States volume's `era.toml`, and the build stops if the two volumes put the same spot in different commanderies. A place missing from `qinjun.py` takes the commandery of the nearest place that has one. The colors of all commanderies and kingdoms are set in `global/palette.toml`.
- The AD 184 snapshot copies the first snapshot of the Late Han volume: within that volume's computed area its states are copied from `eras/hanmosanguo/engine.json`, matching the Late Han page. There Han is a single unit and here it is divided into nearly a hundred commanderies and kingdoms, so Han's outline is copied and the commanderies computed by this volume's engine are clipped to it, with any remaining gaps given to the commandery that shares the longest border with each (`split_block`). Outside the Late Han volume's computed area (72°–136°E, 14°–55°N) this volume's own territory is drawn, except for pieces that do not join the copied part (`trim = true` on this junction in `global/junctions.toml`: for example the stretches of Rinan beyond 14°N and of the Xianbei beyond 55°N). Both junctions set `split = true` (copy the outline, subdivide the interior).
- Both junctions are applied when the v1 data is generated, following `global/junctions.toml`, as in the other volumes, so when only a neighboring volume's territory has been recomputed, `python run.py --web` at the repository root is enough. Building the Warring States or the Late Han volume by name also rebuilds this one (`[reads]` in `era.toml`), because this volume takes its ownership points from the Late Han volume and its Qin commanderies from the Warring States volume.
- The allegiances shown on the page at the 212 BC and AD 184 snapshots are aligned with the copied territory when the repository generates the v1 data (`align_own` in `core/v1/engine_geom.py`): each point is given to the commandery, kingdom or state drawn around it, except that a point right beside a border (within 0.025° of the unit this volume assigns it to) keeps that unit. So on the page Fuhan belongs to Longxi Commandery in 212 BC, although this volume gives it to the Qiang. This volume's own allegiances are unchanged, and the engine still computes from them.
- Colors: all colors are set in the repository's `global/palette.toml` (by global polity ID; states shared with the Warring States and Late Han volumes have the same colors there).

## 5. Layout

```
eras/qinhan/
├── run.py                 stage-1 build entry point: → source.json
├── era.toml               basic facts (volume number, opening snapshot, coloring, engine settings, junctions)
├── source.json            ★ the stage-1 output (tracked, no territory), from which the repository's v1 data is converted
├── engine.json            the territory computed by the unified engine (tracked; recomputed by python run.py qinhan)
├── content/
│   ├── seeds.py           ownership points and their histories
│   ├── names.tsv          name histories: what each town was called when, and when it first existed, with sources
│   ├── yange.tsv          history of the Han commanderies and kingdoms: when each was founded, what it belonged to before, what it was called when
│   ├── jun.py             Qin commandery names, the 103 Western Han units, Eastern → Western Han conversion, English names of units
│   ├── qinjun.py          which Qin commandery each place belongs to
│   ├── nodes.py           snapshots of Qin, Chu–Han and early Han (Q system), and t_of
│   ├── nodes_later.py     snapshots of Western Han, Xin and Eastern Han (X / D systems)
│   ├── texts.py, texts2.py  snapshot titles, reign years and summaries (Chinese and English)
│   ├── units.py           notes on states and peoples (Chinese and English)
│   ├── items.py, items_data.py  capitals, battles, events, peoples, passes, long walls, roads, campaign routes
│   ├── falls.tsv          falls of states: year, the fallen state (its name on the map), what happened, and English; the same format in every volume (see the section 灭国表 in core/web/README.md, in Chinese)
│   └── en_names.py, en_names_data.py  English for place and commandery names (generated by tools/en_names.py, then edited by hand)
├── src/
│   ├── config.py          paths and constants (extent, Taichu, opening snapshot)
│   ├── basemap.py         base map: rivers, lakes and physical entries of the Late Han volume within its extent, Natural Earth outside it
│   ├── build.py           source → GEO / DATA (build/geo.json, data.json)
│   └── assemble.py        assembles source.json
├── geodata/base.json      base map (generated by src/basemap.py, tracked)
└── tools/en_names.py      generates content/en_names_data.py
```

## 6. Common changes

| To change | Edit | Then |
| --- | --- | --- |
| who held a point in a given year | `TL` in `content/seeds.py` | `python run.py qinhan` at the root |
| a Han county drawn inside a neighboring commandery | add a row to `content/hanxian.tsv` in the Late Han volume (the `汉末` column says how that volume uses the point) | `python run.py hanmosanguo` at the root (which rebuilds this volume too) |
| when a Han commandery or kingdom was founded, renamed or given to a king | `content/yange.tsv`; for commanderies in newly opened lands, `TL`, `XO` and `DO` in `content/seeds.py` | `python run.py qinhan` at the root |
| what a town was called when, and from when it is shown | `content/names.tsv` (for a point shown in both volumes, the name of AD 184 must match `content/names.tsv` in the Late Han volume); fix a wrong romanization at the end of `content/en_names_data.py` | `python run.py` here, `python run.py --web` at the root |
| the warlords in a snapshot, and the kingdoms of the Qin–Han transition and early Han | `groups`, `ext` in `content/nodes*.py` | the same |
| the seat of a commandery or kingdom | `content/jun.py` (`XIHAN`; `DH_ZHI` where it moved under the Eastern Han, `QIN_ZHI` where it was different under Qin) | `python run.py` here, `python run.py --web` at the root |
| snapshot titles and summaries | `content/texts*.py` (Chinese and English together) | `python run.py` here, `python run.py --web` at the root |
| capitals, battles, events and other entries | `content/items_data.py` (Chinese and English together); an event lasting several years gets its end year in `EVENT_END`, and anything that lasted once built is also listed in `EVENT_LAST` | the same |
| notes on states | `content/units.py` | the same |
| colors | the repository's `global/palette.toml` (by global polity ID) | `python run.py --web` at the root |
| English place names | the hand-edited block at the end of `content/en_names_data.py` | `python run.py` here, `python run.py --web` at the root |
| the interface | the repository's `core/web/` (shared by the volumes; this volume's own text and switches are under `[web]` in `era.toml`) | `python run.py --web` at the root |

The text of the junction snapshots (212 BC, AD 184) is copied from the neighboring volumes by `build.py`, and their territory is copied when the repository generates the v1 data; do not change either in this volume. When a neighboring volume's text changes, rebuild this one; when only its territory changes, `python run.py --web` at the repository root is enough.

## 7. Sources and reliability

Territories are inferred in outline from the *Shiji*, the *Han shu*, the *Hou Han shu*, the *Zizhi tongjian* and vol. 2 of Tan Qixiang's *Historical Atlas of China*, and computed by the unified territory engine from commandery seats and county towns, with borders following mountains and rivers; they are approximate. Commanderies and kingdoms follow the Treatise on Geography of the *Han shu* (AD 2) and the Treatise on Commanderies and Kingdoms of the *Xu Han shu*. Every county of known location in the two treatises was checked to see which commandery it falls in on the map. A few dozen still do not match: most are close to the boundary, but a few of them are more than ten kilometers off. Up to 180 BC the Qin commanderies are used, and `content/qinjun.py` and the Warring States volume record which commandery each county belongs to. The kingdoms of the Chu–Han years are drawn from the Qin commanderies they held. Where the sources disagree, the map follows one of them: Taiyuan Commandery, for example, is put in Dai, as in the *Shiji*'s monthly table of the Qin–Chu interregnum (the *Shiji*'s annals of Gaozu count it among the three commanderies taken from Wei). The years in which the Han commanderies and kingdoms were founded, renamed or given to kings have been checked one by one against the two treatises, the table of the kings in the *Shiji* and the annals and biographies (`content/yange.tsv`); where they disagree, the map follows one of them. The names Wang Mang gave the commanderies are not shown. The extent of the kingdoms is approximated by the AD 2 units, so the borders of the early Han kingdoms are rough. The ranges of the peoples of the steppe, the Western Regions and Central Asia are drawn roughly from reference points, with dates taken from the major events in the histories (such as the Xiongnu defeat of the Yuezhi in 176 BC, the founding of the Protectorate of the Western Regions in 60 BC, and the northern chanyu's flight west in AD 91). The Xiongnu divisions follow the *Shiji* (the kings of the left in the east, opposite Shanggu and beyond; the kings of the right in the west, opposite Shang Commandery and beyond; the chanyu's court opposite Dai and Yunzhong), the Treatise on Geography of the *Han shu*, which places the lands of the Xiutu and Hunye kings in Wuwei and Zhangye, and the Southern Xiongnu and Western Regions chapters of the *Hou Han shu*; the sources give no borders between them, so the borders on the map are only a sketch. From AD 50, when the Southern Xiongnu settled at Meiji in Xihe, they are shown as nominally submitted to Han (hatched). The stops and months of the campaign routes come from the annals and biographies of the *Shiji*, the *Han shu* and the *Hou Han shu* and from the *Zizhi tongjian*; the course between stops is often inferred. Mount Yanran is placed at the cliff inscription for the feng sacrifice on Mount Yanran identified by a joint Chinese–Mongolian survey at Delgerkhangai, Dundgovi Province, Mongolia, in 2017; Mount Langjuxu follows the Khentii identification and the Hanhai the Lake Baikal one, both disputed. The Mu Us sands are left off following historical-geography research since Hou Renzhi (Tongwan City in 413 "overlooked broad marshes"; sand "heaped as high as the battlements" at Xiazhou in 822). The volume was compiled with AI assistance and has not been checked line by line against the original texts.
