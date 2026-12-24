# Historical Atlas of China

[![中文](https://img.shields.io/badge/lang-%E4%B8%AD%E6%96%87-red.svg)](README.md) [![English](https://img.shields.io/badge/lang-English-blue.svg)](README.en.md)

Thirteen volumes of interactive historical maps, from prehistory to 1954. Each volume is a web page: click through the snapshots on the timeline to watch territories change, or click a town to see what it was called at the time and who held it. Capitals, battles, campaign routes, passes, mountains and rivers are all on the map. The pages are in Chinese and English and follow the system's light or dark setting.

Home page (the "hub" below): https://jackyijun.github.io/lidai-yutu/

The borders are schematic: they are computed from who held each place, not established as historical boundaries. What each volume is based on, and what its limitations are, is set out in the last section of that volume's README.

## Volumes

Each title links to that volume's README. "Old version" is the page published from the volume's original repository, kept as it was.

| Volume | Map | Address | Old version |
| --- | --- | --- | --- |
| I | [Prehistoric Cultures](eras/shiqian/README.en.md) (c. 3500–2070 BC) | https://jackyijun.github.io/lidai-yutu/shiqian/ | — |
| II | [Xia, Shang and Western Zhou](eras/xiashang-xizhou/README.en.md) (c. 2070–772 BC) | https://jackyijun.github.io/lidai-yutu/xiashang-xizhou/ | — |
| III | [The Spring and Autumn Period](eras/chunqiu/README.en.md) (770–476 BC) | https://jackyijun.github.io/lidai-yutu/chunqiu/ | https://jackyijun.github.io/chunqiu-map/ |
| IV | [The Warring States](eras/zhanguo/README.en.md) (475–212 BC) | https://jackyijun.github.io/lidai-yutu/zhanguo/ | https://jackyijun.github.io/zhanguo-map/ |
| V | [Qin and Han](eras/qinhan/README.en.md) (212 BC–AD 184) | https://jackyijun.github.io/lidai-yutu/qinhan/ | — |
| VI | [Late Han and the Three Kingdoms](eras/hanmosanguo/README.en.md) (184–280) | https://jackyijun.github.io/lidai-yutu/hanmosanguo/ | https://jackyijun.github.io/hanmosanguo-map/ |
| VII | [Jin, Sixteen Kingdoms and Northern and Southern Dynasties](eras/liangjin-nanbeichao/README.en.md) (280–581) | https://jackyijun.github.io/lidai-yutu/liangjin-nanbeichao/ | https://jackyijun.github.io/liangjin-nanbeichao-map/ |
| VIII | [Sui to the High Tang](eras/suitang/README.en.md) (581–755) | https://jackyijun.github.io/lidai-yutu/suitang/ | https://jackyijun.github.io/suitang-map/ |
| IX | [Late Tang and the Five Dynasties](eras/tangsong/README.en.md) (755–979; the map itself is titled Between Tang and Song) | https://jackyijun.github.io/lidai-yutu/tangsong/ | https://jackyijun.github.io/tangsong-map/ |
| X | [Song · Liao · Xia · Jin · Yuan](eras/songyuan/README.en.md) (979–1279) | https://jackyijun.github.io/lidai-yutu/songyuan/ | https://jackyijun.github.io/songyuan-map/ |
| XI | [Yuan and Ming](eras/yuanming/README.en.md) (1279–1644) | https://jackyijun.github.io/lidai-yutu/yuanming/ | — |
| XII | [Qing](eras/qing/README.en.md) (1644–1911) | https://jackyijun.github.io/lidai-yutu/qing/ | — |
| XIII | [Republican China to the Early PRC](eras/minguo-xinzhongguo/README.en.md) (1911–1954) | https://jackyijun.github.io/lidai-yutu/minguo-xinzhongguo/ | https://jackyijun.github.io/minguo-xinzhongguo-map/ |

Neighbouring volumes join up: at the year where they meet, both draw the same territories in the same colours wherever their maps overlap. Which volume is authoritative at each junction is recorded in [`global/junctions.toml`](global/junctions.toml).

## Building locally

You do not need to build anything to view the maps: the published pages are in `docs/`, and each is self-contained and opens in a browser. Building is only needed to change something. It requires Python 3.11 or later.

A few terms: a **snapshot** is one step on the timeline and shows the situation at the end of that year (or month); an **ownership point** is a town or strongpoint whose holder the sources make clear; an **entry** is anything marked on the map, such as a capital, battle, pass, mountain range or river; a **junction snapshot** is the one two neighbouring volumes share; **stage 1** is each volume's own `run.py`, which writes `source.json` from the historical sources; **v1** is the data format all volumes share.

```bash
pip install -r requirements.txt
python run.py                    # build all volumes, then update the hub (roughly 15 to 30 minutes)
python run.py zhanguo songyuan   # build only these volumes, plus those that read their sources (e.g. Song–Yuan → Yuan–Ming → Qing); volumes that copy a junction snapshot from them get new pages too
python run.py --web              # no territory computation: rebuild the global tables, v1 data and pages from each volume's source.json and engine.json (a few minutes)
python run.py --html             # stage 1 of each volume only reassembles source.json; territories are not recomputed (needs one full build first)
python run.py --draft            # build even if English is missing or out of date; for preview only
python run.py --v1               # only rebuild the global tables and each volume's v1 bundle (build/v1/, not tracked)
python run.py --geo              # regenerate the terrain relief and world base map, then the pages (the first run downloads the relief source, about 42 MB)
python run.py --hub              # only update the hub: redraw the thumbnails into hub/index.html, then copy it to docs/
python run.py --check            # check that docs/, each volume's engine.json and the hub thumbnails were built from the current data
python run.py --list             # list the volume slugs
```

| What you changed | What to run |
| --- | --- |
| Ownership, coordinates, snapshots, entries or text in a volume's `content/` | `python run.py <slug>` |
| `short.tsv`, colours, the `[web]` text in `era.toml`, translations and groupings in `global/` | `python run.py --web`; if colours changed, `--hub` as well |
| Town sites, border walls or the course of mountain ranges in `global/` | Territories must be recomputed: build each volume affected by its slug |
| Projection, base map or relief tiers in `core/geo/config.toml` | `python run.py --geo` |
| The extent of the Great Desert or the sandy lands | `python tools/damo.py` or `python tools/sands.py`, then `python run.py --web` |
| Hub text or thumbnail settings | `python run.py --hub` |
| Everything done, before committing | `python run.py --check`; every volume and the hub should report 「一致」 (consistent) |

- `--web` reads each volume's `source.json` and `engine.json`, not `content/`. If ownership or entries have changed and the volume has not been built by its slug, the pages stay as they were, with no warning; `--check` notices only a changed `seeds.txt`. The exception is `seeds.txt` in the four pre-Qin volumes: it is read directly when the v1 data is generated, and the build stops if the territories have not been recomputed from it.
- If a town's site or a border wall has changed, `--web` notices that the territories were not computed from the current input and stops. A change to mountain ranges does not stop it, so remember to recompute.
- If you add or remove snapshots or entries, or change the snapshot a page opens on, update `nodes`, `[layers]` and `first` in that volume's `era.toml` too (the build checks them and stops if they do not match). The counts at the top of each volume's README are not checked automatically, so update them as well.
- The four pre-Qin volumes and Qin–Han have no `short.tsv`; their short timeline titles are in `content/`, so build the volume after changing them.
- A fresh clone has no `build/v1/` yet, so `--check` will report that the v1 data have not been generated (it still exits with 0, so do not take that as a pass). Run `--v1` once first.
- Each volume's README has a more detailed list of what to run for each change, under "Common changes".
- The border computation is sensitive to the versions of numpy, scipy and shapely: a different version can shift borders by about 0.01°. To match the published pages byte for byte, use Python 3.13 and the versions in `requirements-lock.txt`.
- GitHub Pages publishes from the `/docs` folder of the `main` branch.

## Layout

```
lidai-yutu/
├── run.py                 build entry point
├── requirements.txt       dependencies shared by all volumes; requirements-lock.txt has the versions that reproduce the published pages byte for byte
├── hub/                   the hub page: index.html is its source, thumbs.toml the settings for its thirteen thumbnails
├── eras/<slug>/           each volume: content/ sources, src/ stage-1 build code, tools/, run.py; era.toml describes the volume and holds its page text;
│                          source.json the stage-1 output (the data source); engine.json the territory from the engine; short.tsv timeline short titles
├── core/v1/               unified data format v1: conversion, global tables, corrections, junctions
├── core/web/              unified front end: the page template all volumes share, timeline, deep links, the table of fallen states
├── core/geo/              unified projection, world base map, terrain relief
├── core/engine/           unified territory engine
├── global/                global tables: places, polities, physical features, glossary; palette.toml colours; walls.toml border walls; junctions.toml junctions;
│                          decisions.toml manual decisions; corrections.toml content corrections; review/ lists awaiting a decision
├── geodata/               one copy of the base data: ne/, etopo20/, prov/, resolve/, derived/ (each volume's geodata/ mostly holds symlinks to it; Qin–Han and Late Han have a base.json of their own);
│                          relief/<slug>/ relief images, world/<slug>.json land outside each volume's extent
├── tools/                 small tools run on their own: thumbs.py thumbnails, palette.py colours for new polities, colorcheck.py colour difference between neighbours,
│                          pointcheck.py checks that every point lies inside its own side's territory (run it after changing points or ownership and building),
│                          damo.py extent of the Great Desert, sands.py extents of the sandy lands
└── docs/                  the pages GitHub Pages publishes: index.html is the hub, <slug>/index.html each volume
```

## How the build works

The build runs in three stages:

1. Stage 1: each volume's own `eras/<slug>/run.py` writes `source.json` from the sources: who held each point at each snapshot, plus text, entries and base map, without territory or colours. The four pre-Qin volumes are the exception: their `source.json` leaves out who held each point, and stage 2 reads that straight from `content/seeds.txt`.
2. `core/v1/` merges the volumes' places, polities, physical features and glossaries into the global tables, converts everything to one data format (v1), applies the corrections and colours, and adds the territory from `engine.json`.
3. `core/web/` generates `docs/<slug>/index.html` from v1, with the pre-generated terrain relief and world base map merged in.

**Territory** is computed by the unified engine. The sources only say which place belonged to whom in which year; the engine starts from those points and gives each patch of land to the point that is cheapest to reach over the terrain, so borders tend to fall on ridges and large rivers. The result is saved as `engine.json` and committed along with `source.json`, so `--web` does not have to recompute it. Where two volumes share a junction snapshot, the territory is copied from the authoritative one.

**Colours** are all in [`global/palette.toml`](global/palette.toml), and a polity has the same colour in every volume. The main dynasties take the colour each favoured, at low saturation. For the Three Dynasties this follows the "Tan Gong" chapter of the *Book of Rites*: Xia slate, Shang silver-grey, Zhou red. From the Qin on it follows the Five Phases, the theory that gave each dynasty an element and its colour: Qin slate; the two Han, Sui and Song red; Xin, Cao Wei and Tang yellow; Jin silver-grey; and the Ming, which favoured red, red. The basis is given at the top of the file. The other polities are coloured so that neighbouring territories do not clash. Every polity must have a colour in the file or the build stops: run `python tools/palette.py --write` to pick one, then `python run.py --web`. After changing colours, run `python run.py --web` and then check them with `python tools/colorcheck.py`.

**The Great Desert and the sandy lands** are not taken as they stand in the base data but redrawn. The desert comes from three Gobi ecoregions of RESOLVE Ecoregions 2017, less the steppe south of the desert, the Hexi Corridor and the Juyan oasis; see [`tools/damo.py`](tools/damo.py) (data in [`geodata/resolve/`](geodata/resolve/README.md), CC-BY 4.0). The Mu Us, Horqin and Kubuqi sandy lands, which changed over time, are drawn by hand for each volume in [`tools/sands.py`](tools/sands.py), with the sources given at the top of the file.

## Where to read more

The guides under `core/` and `hub/` are in Chinese.

| To find out about | See |
| --- | --- |
| A volume's sources, conventions, common changes and reliability | `eras/<slug>/README.en.md` |
| The data format, global IDs, junctions and corrections | [`core/v1/FORMAT.md`](core/v1/FORMAT.md) |
| The page template, the switches under `[web]`, the table of fallen states, deep links | [`core/web/README.md`](core/web/README.md) |
| How territory is computed, and where the parameters are | [`core/engine/README.md`](core/engine/README.md) |
| Projection, world base map and terrain relief | [`core/geo/README.md`](core/geo/README.md) |
| The hub: bilingual text, adding a volume to it, thumbnails | [`hub/README.md`](hub/README.md) |

The documents cited in the guides and code comments as 《规范-…》 and 《各卷》 are working documents kept elsewhere; they are not in this repository.
