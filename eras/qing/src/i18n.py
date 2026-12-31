# -*- coding: utf-8 -*-
"""英文版：把 content/en/ 下的译文（共用点、别名以元明卷的为底，见 BASE）并入构建结果，并检查缺译与过期。

中文是源文本。每一条要显示的中文都有一个“键/字段”，英文按同样的键写在 content/en/*.json 里：

  units.json    政权、路、汗国、部族     {"宋": {"n": 全称, "s": 地图短名（可省）, "note": 说明}}
  labels.json   节点里的当年别名         {"南宋": "Southern Song"}
  seeds.json    州府城邑                 {"开封府": {"mod": 今地, "n": {"开封府": …, "汴州": …}}}
  items.json    条目（键为 类别:古名）    {"battle:高梁河之战": {"old", "mod", "note", "yt", "sides", "cmd", "tag", "g": {分区名: …}, "p": {路线地名: …}}}
  snaps.json    时间节点（键为年份；按月的节点为「年份.月」，如 1910.8）  {"1645": {"era": 年号, "era2": 括注的并行年号（可省）, "t": 标题, "d": 说明}}
  misc.json     海名与今省名              {"sea": {"南海": …}, "prov": {"河南": …}}

zh.lock.json 记着每条英文写成时对应中文的指纹。中文改了而英文没改，就是“过期”。
改完英文后运行 `python tools/i18n.py lock` 更新指纹。
"""
import hashlib, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EN = ROOT / "content" / "en"
FILES = ["units", "labels", "seeds", "items", "snaps", "misc"]
LOCK = EN / "zh.lock.json"
ITEM_FIELDS = ("old", "mod", "note", "yt", "sides", "cmd", "tag")


def fp(zh):
    return hashlib.sha1(zh.encode("utf8")).hexdigest()[:10]


# 明清共用的点（元明卷的 content/en/seeds.json，含它照抄的宋元卷各点）与当年别名（labels.json）的英文只存一份：本卷读元明卷的
# 为底，本卷的 seeds.json 只写本卷补的点与共用点 1645 年以后的新名，labels.json 只写元明卷没有的别名。底里已有的键本卷不许改写
# （改共用点的英文去改元明卷）；指纹也照元明卷的 zh.lock.json，本卷的 zh.lock.json 只记本卷写的
BASE = ROOT.parent / "yuanming" / "content" / "en"
BASE_FILES = ("seeds", "labels")
# 1842 年起新加入的点（民国卷的点，content/late.txt）：今地与民国卷 1910 年的名称以民国卷的英文为底，指纹照民国卷的 zh.lock.json；
# 本卷 seeds.json 写这些点在本卷的清代名称（late.txt 的 N=），也可改写民国卷的今地与名称的英文（本卷体例不同的：西藏作 Tibet，
# 科布多、乌里雅苏台、江孜、日喀则作 Khovd、Uliastai、Gyantse、Shigatse），改写的指纹记在本卷；与民国卷相同的不必写（写了就停下）。
# 今地的指纹随中文今地变，民国卷改了中文今地，本卷照样报过期；名称的指纹就是名称本身，民国卷以后改了名称的英文，改写过的
# 要手动跟进（两卷各用各的写法记在 global/decisions.toml 的 [glossary] by_era）。本卷 ID → 民国卷 ID 由 src/build.py
# 写在 build/late_ids.json
MG_EN = ROOT.parent / "minguo-xinzhongguo" / "content" / "en"


def late_ids():
    p = ROOT / "build" / "late_ids.json"
    if not p.exists():                       # 全新克隆、还没构建：不能当作没有新加入的点，否则会误报“写了共用点的英文”
        sys.exit("缺 eras/qing/build/late_ids.json：先运行 python3 src/build.py（或 python3 run.py qing）")
    return json.load(open(p, encoding="utf8"))


def late_names():
    """late.txt 的 N= 名称：民国卷 ID → 本卷写的名称集合"""
    out = {}
    for l in open(ROOT / "content" / "late.txt", encoding="utf8"):
        t = l.split()
        if not t or t[0].startswith("#"): continue
        for x in t[1:]:
            if x.startswith("N="):
                out[t[0]] = {part.split(":", 1)[1] for part in x[2:].split(",")}
    return out


def _read(d, f):
    p = d / f"{f}.json"
    return json.load(open(p, encoding="utf8")) if p.exists() else {}


def base_en():
    out = {f: _read(BASE, f) for f in BASE_FILES}
    mg = _read(MG_EN, "seeds")
    for q, m in late_ids().items():
        if m in mg:
            out["seeds"][q] = mg[m]
    return out


def own_seeds():
    """本卷补的点（content/seeds.txt）的 ID，与共用点在本卷接写的改名（content/names.txt：ID → 新名）"""
    content = ROOT / "content"
    ids = {l.split()[0] for l in open(content / "seeds.txt", encoding="utf8") if l.strip() and not l.startswith("#")}
    ln = late_names()
    names = {q: ln[m] for q, m in late_ids().items() if m in ln}    # 1842 年起新加入的点的清代名称
    for l in open(content / "names.txt", encoding="utf8"):
        if l.strip() and not l.startswith("#"):
            sid, body = l.split(None, 1)
            if body.startswith("随="): continue            # 归属跟着另一点走，不是改名
            names[sid] = {part.split(":", 1)[1] for part in body.strip().removeprefix("N=").split(",")}
    return ids, names


def load_en():
    out = {f: _read(EN, f) for f in FILES}
    base = base_en()
    own, renamed = own_seeds()
    late = late_ids()
    clash = [k for k, v in out["labels"].items() if k in base["labels"]]
    for k, v in out["seeds"].items():
        if k in own: continue
        if k in late:                        # 1842 年起新加入的点：可改写民国卷的今地与名称（名称只限民国卷有的与 late.txt 的 N=）
            b = base["seeds"].get(k, {})
            clash += [f"{k} 的名称 {n}" for n in (v.get("n") or {}) if n not in renamed.get(k, set()) | set(b.get("n") or {})]
            same = (["今地"] if v.get("mod") is not None and v.get("mod") == b.get("mod") else []) + \
                   [f"名称 {n}" for n, e in (v.get("n") or {}).items() if (b.get("n") or {}).get(n) == e]
            clash += [f"{k} 的{x}与民国卷相同、不必写" for x in same]
            continue
        # 共用点：本卷只写 names.txt 里接写的新名（今地、1644 年以前的名称，连同区域辅助点的英文，都写在元明卷）
        if "mod" in v: clash.append(f"{k} 的 mod")
        clash += [f"{k} 的名称 {n}" for n in (v.get("n") or {}) if n not in renamed.get(k, set())]
    if clash:
        raise SystemExit("content/en/ 里写了共用点、元明卷别名的英文，或民国卷的点没有的名称（只许写本卷补的点、names.txt 接写的新名、"
                         "1842 年起新加入的点的今地与名称；其余去改 eras/yuanming/content/en/）：" + "、".join(clash[:10]))
    labels = dict(base["labels"]); labels.update(out["labels"])
    seeds = {k: dict(v, n=dict(v.get("n") or {})) for k, v in base["seeds"].items()}
    for k, v in out["seeds"].items():
        d = seeds.setdefault(k, {"n": {}})
        if "mod" in v: d["mod"] = v["mod"]
        d["n"].update(v.get("n") or {})
    out["labels"], out["seeds"] = labels, seeds
    return out


def base_lock():
    p = BASE / "zh.lock.json"
    lk = json.load(open(p, encoding="utf8")) if p.exists() else {}
    out = {k: v for k, v in lk.items() if k.split("/")[0] in BASE_FILES}
    p = MG_EN / "zh.lock.json"
    mg = json.load(open(p, encoding="utf8")) if p.exists() else {}
    by = {}
    for k, v in mg.items():
        parts = k.split("/")
        if parts[0] == "seeds" and len(parts) > 2:
            by.setdefault(parts[1], []).append(("/".join(parts[2:]), v))
    for q, m in late_ids().items():
        for rest, v in by.get(m, []):
            out[f"seeds/{q}/{rest}"] = v
    return out


def base_keys():
    """取自元明卷、民国卷的英文的指纹键（tools/i18n.py lock 不记进本卷）；本卷 seeds.json 也写了的键（1842 年起新加入的点的改写、
    late.txt 与 names.txt 的新名）指纹记在本卷"""
    base = base_en(); mine = _read(EN, "seeds"); out = set()
    for k in base["labels"]: out.add(lock_key("labels", (k,)))
    for k, v in base["seeds"].items():
        m = mine.get(k, {})
        if "mod" in v and "mod" not in m: out.add(lock_key("seeds", (k, "mod")))
        for n in (v.get("n") or {}):
            if n not in (m.get("n") or {}): out.add(lock_key("seeds", (k, "n", n)))
    return out


def load_lock():
    own = json.load(open(LOCK, encoding="utf8")) if LOCK.exists() else {}
    lk = base_lock(); lk.update(own)
    return lk


def snap_key(s):
    return f"{s['y']}.{s['m']}" if s.get("m") else str(s["y"])


def item_key(it):
    return f"{it['c']}:{it['old']}"


def required(geo, data):
    """列出全部需要英文的 (文件, 路径, 中文)。路径是键名组成的元组。"""
    req = []
    for u in data["units"]:
        req.append(("units", (u["k"], "n"), u["n"]))
        if u.get("note"): req.append(("units", (u["k"], "note"), u["note"]))
    labs = sorted({v for s in geo["snaps"] for v in s["lab"].values()})
    for v in labs: req.append(("labels", (v,), v))
    for s in data["seeds"]:
        if s["t"] == "r": continue
        if s.get("mod"): req.append(("seeds", (s["id"], "mod"), s["mod"]))
        names = [s["n"]] + [n for _, n in (s.get("nm") or [])]
        for n in dict.fromkeys(names): req.append(("seeds", (s["id"], "n", n), n))
    for it in data["items"]:
        k = item_key(it)
        for f in ITEM_FIELDS:
            if it.get(f): req.append(("items", (k, f), it[f]))
    for R in geo.get("regions", []):
        k = item_key(data["items"][R["it"]])
        for g in R["groups"]: req.append(("items", (k, "g", g["n"]), g["n"]))
    for R in geo.get("routes", []):
        k = item_key(data["items"][R["it"]])
        for p in dict.fromkeys(p[3] for p in R["pts"] if p[3]): req.append(("items", (k, "p", p), p))
    for s in geo["snaps"]:
        y = snap_key(s)
        for f in ("era", "era2", "t", "d"):
            if s.get(f): req.append(("snaps", (y, f), s[f]))
    for n, *_ in geo.get("seas", []): req.append(("misc", ("sea", n), n))
    for p in geo.get("prov", []): req.append(("misc", ("prov", p["n"]), p["n"]))
    return req


def get(en, f, path):
    v = en.get(f, {})
    for k in path:
        if not isinstance(v, dict) or k not in v: return None
        v = v[k]
    return v if isinstance(v, str) and v.strip() else None


def lock_key(f, path):
    return f + "/" + "/".join(path)


def check(geo, data, en=None, lock=None):
    en = en if en is not None else load_en()
    lock = lock if lock is not None else load_lock()
    missing, stale, unlocked = [], [], []
    for f, path, zh in required(geo, data):
        if get(en, f, path) is None: missing.append((f, path, zh)); continue
        lk = lock.get(lock_key(f, path))
        if lk is None: unlocked.append((f, path, zh))
        elif lk != fp(zh): stale.append((f, path, zh))
    return missing, stale, unlocked


def attach(geo, data, en=None):
    """把英文写进 geo/data（缺译时退回中文），返回 (geo, data)。"""
    en = en if en is not None else load_en()
    g = lambda f, *path: get(en, f, path)
    for u in data["units"]:
        u["ne"] = g("units", u["k"], "n") or u["n"]
        s = g("units", u["k"], "s")
        if s: u["se"] = s
        u["notee"] = g("units", u["k"], "note") or u.get("note", "")
    for s in data["seeds"]:
        if s["t"] == "r" and s["id"] not in en.get("seeds", {}): continue   # 区域辅助点不显示，只有当治所的写了英文（鄂尔多斯东）
        s["ne"] = g("seeds", s["id"], "n", s["n"]) or s["n"]
        if s.get("nm"): s["nme"] = [g("seeds", s["id"], "n", n) or n for _, n in s["nm"]]
        s["mode"] = g("seeds", s["id"], "mod") or s.get("mod", "")
    for it in data["items"]:
        k = item_key(it)
        it["e"] = {f: (g("items", k, f) or it[f]) for f in ITEM_FIELDS if it.get(f)}
    for R in geo.get("regions", []):
        k = item_key(data["items"][R["it"]])
        for gr in R["groups"]: gr["ne"] = g("items", k, "g", gr["n"]) or gr["n"]
    for R in geo.get("routes", []):
        k = item_key(data["items"][R["it"]])
        R["pe"] = [p[3] and (g("items", k, "p", p[3]) or p[3]) for p in R["pts"]]
    for s in geo["snaps"]:
        y = snap_key(s)
        s["erae"] = g("snaps", y, "era") or s.get("era", "")
        if s.get("era2"): s["era2e"] = g("snaps", y, "era2") or s["era2"]
        s["te"] = g("snaps", y, "t") or s["t"]
        s["de"] = g("snaps", y, "d") or s.get("d", "")
        s["labe"] = {u: (g("labels", v) or v) for u, v in s["lab"].items()}
    geo["seas"] = [[n, lo, la, lv, g("misc", "sea", n) or n] for n, lo, la, lv, *_ in geo.get("seas", [])]
    for p in geo.get("prov", []): p["ne"] = g("misc", "prov", p["n"]) or p["n"]
    return geo, data
