# Yuan and Ming

[![中文](https://img.shields.io/badge/lang-%E4%B8%AD%E6%96%87-red.svg)](README.md) [![English](https://img.shields.io/badge/lang-English-blue.svg)](README.en.md)

An interactive bilingual historical map from the Yuan unification to the fall of Beijing (1279–1644). It is being written in batches as step 8 of the project. Batch 1 (November 2026) covers the Yuan, with 11 snapshots from 1279 to 1368. The Ming, up to 1644, follows in batch 2, and this README will be rewritten then.

The map continues the *Song, Liao, Xia, Jin and Yuan* map (979–1279). Both maps share the 1279 snapshot, and the Song–Yuan map is authoritative for it. Within that map's computation area this map copies its territories. The allegiance points, each point's allegiance, and the snapshot's title and description also follow the Song–Yuan map. The era name is written here as Zhiyuan 16 (Song Xiangxing 2).

---

## Building

From the monorepo root, run `python run.py yuanming`. This first runs this directory's `run.py` (stage 1, which writes `source.json`). The unified territory engine then computes the territories (`engine.json`), and the v1 data and the new page `docs/yuanming/index.html` are generated. The Song–Yuan map must be built first, because this map reads its `content/seeds.txt` and `source.json`. Until the English notes are completed in batch 2, `DRAFT = True` in `src/config.py`, so untranslated text temporarily shows in Chinese.

## Layout

| Path | Contents |
|---|---|
| `content/seeds.txt` | Allegiance points added by this map (south of 10°N, southern India, Anatolia and elsewhere). The Song–Yuan map's ~790 points are read directly from `eras/songyuan/content/seeds.txt` and not copied |
| `content/names.txt` | Renamings after 1280 of the Song–Yuan map's points (Yuan circuit names and renamings by the late-Yuan contenders) |
| `content/units.py` | States and subdivisions: the Yuan provinces, the lands of the Xuanzheng Yuan, the late-Yuan contenders, the Mongol khanates and the neighboring states |
| `content/snaps.txt` | Snapshots and the changes of allegiance at each one, in the same format as the Song–Yuan map; for 1279 only this map's added points are assigned |
| `content/items.py`, `items_geo.py` | Capitals, battles, passes, events and peoples; mountains, rivers, canals (the Jizhou, Huitong and Tonghui canals carry the year they were dug), deserts, sea names and campaign routes |
| `content/falls.tsv` | Table of fallen states |
| `content/en/` | English text (structure in `src/i18n.py`); naming conventions in `content/en/GLOSSARY.md` |
| `short.tsv` | Short timeline titles |
| `src/` | Stage-1 build scripts, modeled on the Song–Yuan map's |
