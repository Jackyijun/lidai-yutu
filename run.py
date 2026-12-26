# -*- coding: utf-8 -*-
"""历代舆图 · 单仓构建入口。

  python run.py                    各卷全部构建：各卷第 1 段 → 统一引擎推算疆域 → v1 数据 → 新页面，再更新首页；产物收进 docs/
  python run.py zhanguo songyuan   只构建这几卷（短名见 python run.py --list）；照搬它们衔接节点的卷也一并重出 v1 与页面，
                                   第 1 段读它们整套归属的卷（战国卷、汉末卷 → 秦汉卷；宋元卷 → 元明卷 → 清卷）连第 1 段、疆域一起重算
  python run.py --html             各卷第 1 段只重新汇编、不重算疆域（须先完整构建过一次）
  python run.py --draft            英文有缺译或过期时也照常生成（缺译处显示中文），只供预览
  python run.py --web              不重算各卷，只由 eras/<短名>/source.json 与 engine.json 重建全局表、v1 数据和新页面
  python run.py --v1               只重建全局表（global/）与各卷 v1 数据包（build/v1/），不出页面
  python run.py --geo              重新生成地形晕渲与全球底图（geodata/relief/、geodata/world/），再出新页面；
                                   改了 core/geo/config.toml 里投影、分档、底图的参数后用。第一次运行会下载晕渲原图（约 42 MB）
  python run.py --hub              只更新首页：照 hub/thumbs.toml 由 docs/ 里的各卷页面重出缩略图、贴进 hub/index.html，再复制到 docs/index.html
  python run.py --check            不构建，只核对 docs/、各卷 v1 数据（所依据的 source.json 等）、engine.json、首页与首页缩略图是否最新
  python run.py --list             列出各卷短名

构建分三段（《规范-数据与构建》第一节）：
  1. 各卷自己的构建脚本 eras/<短名>/run.py 出归属、文字、条目与底图，存为 eras/<短名>/source.json（入库，是数据来源；
     不含疆域与配色）；
  2. core/v1/registry.py 由各卷 source.json 重建全局表，core/v1/build.py 转成 v1 数据包并套用第 3 步的改正（build/v1/，不入库）；
  3. core/web/assemble.py 由 v1 数据生成新页面 docs/<短名>/index.html（共用时间轴、深链接等，见 core/web/）；
     统一投影、全球底图、地形晕渲（第 4 步）由 core/geo/ 预先生成到 geodata/relief/、geodata/world/（入库），出页面时并入。
疆域由统一疆域引擎（core/engine/）按 v1 数据里的归属推算：各卷的 era.toml [engine] 都写 geometry = "engine"，结果存为
eras/<短名>/engine.json（入库），第 2 段生成 v1 时换进去（core/v1/engine_geom.py；衔接节点按 global/junctions.toml 照搬为准的一卷，
为准一卷的一块对上本卷几个单位时照搬外廓、内部按本卷单位细分）。秦汉卷 2026-11 起不再两遍构建。
颜色由 global/palette.toml 定（core/v1/overlay.py）。各卷原来的疆域计算与旧版页面 2026-11 架构整理第三批起退役。
"""
import argparse, hashlib, shutil, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DOCS = ROOT / "docs"

# (短名, 图名, 起止)；顺序即卷次
ERAS = [
    ("shiqian",             "史前文化分布图",             "约前3500—约前2070"),
    ("xiashang-xizhou",     "夏商西周形势图",             "约前2070—前772"),
    ("chunqiu",             "春秋列国形势图",             "前770—前476"),
    ("zhanguo",             "战国列国形势图",             "前475—前212"),
    ("qinhan",              "秦汉形势图",                 "前212—184"),
    ("hanmosanguo",         "汉末三国形势图",             "184—280"),
    ("liangjin-nanbeichao", "两晋十六国南北朝形势图",     "280—581"),
    ("suitang",             "隋至盛唐形势图",             "581—755"),
    ("tangsong",            "唐宋之际形势图",             "755—979"),
    ("songyuan",            "宋辽夏金元形势图",           "979—1279"),
    ("yuanming",            "元明形势图",                 "1279—1644"),
    ("qing",                "清代形势图",                 "1644—1911"),
    ("minguo-xinzhongguo",  "民国至新中国初期形势图",     "1911—1954"),
]
SLUGS = [e[0] for e in ERAS]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None


# 第 1 段要读邻卷的卷写在各卷 era.toml 的 [reads]（秦汉卷读战国、汉末两卷的文字、汉末卷的点与战国卷的秦郡表；元明卷读宋元卷的点与 1279 年节点；清卷读
# 元明卷（连同它读的宋元卷）的点与 1644 年节点、民国卷 1842 年起的点与 1910 年 8 月节点），这里由它得出：
#   READS       读者 → 所读的卷（放在所读的卷之后构建）
#   RERUN_WITH  所读的卷重建时第 1 段跟着重跑的卷（rerun = true）
#   STALE       stale_reader 核对的读卷：读者 → (所读的卷, 衔接年份, 只比读者推算范围以内的点、按 ID 对)
#   LATE        stale_late 核对的读卷：读者 → 1842 年起读其点的卷（清卷读民国卷）
_READS = None


def reads():
    global _READS
    if _READS is None:
        import tomllib
        cfg = {s: tomllib.loads((ROOT / "eras" / s / "era.toml").read_text(encoding="utf8")).get("reads") for s in SLUGS}
        cfg = {s: c for s, c in cfg.items() if c}
        KEYS, CK = {"eras", "rerun", "seeds", "check", "late", "physical", "points"}, {"era", "year", "by_id"}   # physical：core/v1/registry.py 读；points：core/v1/legacy.seeds_txt 读
        for s, c in cfg.items():
            w = f"eras/{s}/era.toml [reads]"
            if set(c) - KEYS:
                sys.exit(f"{w}：不认得 {'、'.join(sorted(set(c) - KEYS))}")
            if not isinstance(c.get("eras"), list) or not c["eras"]:
                sys.exit(f"{w}：eras 要写成不空的卷名列表")
            if not isinstance(c.get("seeds", []), list):
                sys.exit(f"{w}：seeds 要写成卷名列表")
            ck = c.get("check")
            if ck is not None and (not isinstance(ck, dict) or set(ck) - CK or not {"era", "year"} <= set(ck)):
                sys.exit(f"{w}：check 要写 era、year（可加 by_id）")
            pts = c.get("points", [])
            if not isinstance(pts, list) or any(not isinstance(q, dict) or "era" not in q or len({"to", "from"} & set(q)) != 1
                                                or set(q) - {"era", "to", "from", "since"} or ("since" in q and "from" not in q)
                                                or not all(isinstance(v, int) for k, v in q.items() if k != "era") for q in pts) \
                    or sum("to" in q for q in pts) > 1 or sum("from" in q for q in pts) > 1:
                sys.exit(f"{w}：points 要写成 [{{ era = …, to = 年 }}, {{ era = …, from = 年, since = 年 }}]（to、from 各最多一项，年份为整数）")
            if any(q["era"] not in c["eras"] for q in pts):
                sys.exit(f"{w}：points 里的卷要是 eras 里的卷")
            bad = [x for x in c["eras"] + c.get("seeds", []) + [(ck or {}).get("era"), c.get("late"), c.get("physical")] if x is not None and x not in SLUGS]
            if bad:
                sys.exit(f"{w}：{'、'.join(map(str, bad))} 不是卷的短名")
            if (ck and ck["era"] not in c["eras"]) or (c.get("late") and c["late"] not in c["eras"]) or (c.get("physical") and c["physical"] not in c["eras"]):
                sys.exit(f"{w}：check 的 era、late 与 physical 要是 eras 里的卷")
        _READS = ({s: tuple(c["eras"]) for s, c in cfg.items()},
                  tuple(s for s, c in cfg.items() if c.get("rerun")),
                  {s: (c["check"]["era"], c["check"]["year"], c["check"].get("by_id", False)) for s, c in cfg.items() if "check" in c},
                  {s: c["late"] for s, c in cfg.items() if "late" in c})
    return _READS


def build_order(slugs):
    """要构建的卷：补上跟着重跑的卷（按 READS 传递），排成所读的卷在前（拓扑序，同层按卷序）"""
    READS, RERUN_WITH, _, _ = reads()
    todo = list(slugs)
    changed = True
    while changed:
        changed = False
        for r in RERUN_WITH:
            if r not in todo and set(READS[r]) & set(todo):
                todo.append(r); changed = True
    out, left = [], set(todo)
    while left:
        ready = sorted((s for s in left if not set(READS.get(s, ())) & left), key=SLUGS.index)
        if not ready:
            sys.exit("各卷 era.toml 的 [reads] 有循环依赖：" + "、".join(sorted(left)))
        out += ready
        left -= set(ready)
    return out


STALE_ZH = {"songyuan": "宋元", "yuanming": "元明", "qing": "清", "minguo-xinzhongguo": "民国"}


def stale_reader(slug):
    """元明卷第 1 段读宋元卷、清卷读元明卷：所读的卷的归属点、衔接节点（归属、所属政权、别名、治所、斜线、标题、概述）与本卷
    首节点对不上的（所读的卷改了，本卷第 1 段没重跑），返回说明；对得上返回 None。清卷只取它推算范围以内的点，按点 ID 对"""
    STALE = reads()[2]
    if slug not in STALE:
        return None
    src, year, by_id = STALE[slug]
    zs, zr = STALE_ZH.get(src, src), STALE_ZH.get(slug, slug)
    if not all((ROOT / "eras" / s / "source.json").exists() for s in (src, slug)):
        return None
    import json
    sy, ym = (json.loads((ROOT / "eras" / s / "source.json").read_text(encoding="utf8")) for s in (src, slug))
    a, b = sy["geo"]["snaps"][-1], ym["geo"]["snaps"][0]
    ka, kb = [u["k"] for u in sy["data"]["units"]], [u["k"] for u in ym["data"]["units"]]
    sa, sb = sy["data"]["seeds"], ym["data"]["seeds"]
    def early(x):                                 # 衔接年份以前的名称沿革（读者的 names.txt 只在其后接写）
        nm, nme = x.get("nm") or [[0, x["n"]]], x.get("nme") or [x.get("ne")]
        k = len([n for n in nm if n[0] <= year])
        return nm[:k], nme[:k]
    def pt(x):                                    # 区域辅助点（r）只当治所时显示，英文可由读者一卷补上（元明卷补了宋元卷几个），不比英文
        if x.get("t") == "r":
            return (x["id"], x["lon"], x["lat"], x["t"], x.get("mod"), early(x)[0])
        return (x["id"], x["lon"], x["lat"], x.get("t"), x.get("mod"), x.get("mode"), x.get("ne"), early(x))
    own = [l.split()[0] for l in (ROOT / "eras" / slug / "content" / "seeds.txt").read_text(encoding="utf8").splitlines()
           if l.strip() and not l.lstrip().startswith("#")]
    ib = {x["id"]: i for i, x in enumerate(sb)}
    if by_id:                                     # 清卷：元明卷的点里本卷推算范围以内的（同第 1 段 src/build.py 的 REGION），依次排在本卷前面
        import tomllib
        from shapely.geometry import Point, Polygon, box
        from shapely.ops import unary_union
        E = tomllib.loads((ROOT / "eras" / slug / "era.toml").read_text(encoding="utf8"))["engine"]
        x0, x1, y0, y1 = E["box"]
        reg = box(x0, y0, x1, y1)
        if E.get("exclude"):
            reg = reg.difference(unary_union([Polygon(q) for q in E["exclude"]]))
        keep = [i for i, x in enumerate(sa) if reg.contains(Point(x["lon"], x["lat"]))]
        n = len(keep)
        if [pt(sa[i]) for i in keep] != [pt(x) for x in sb[:n]] or [x["id"] for x in sb[n:n + len(own)]] != own:   # 其后是清卷 1842 年起加入的民国卷的点
            return f"{zs}卷的归属点改了，{zr}卷第 1 段没重跑（python run.py {slug}）"
    else:
        keep = list(range(len(sa)))
        if [pt(x) for x in sa] != [pt(x) for x in sb[:len(sa)]] or [x["id"] for x in sb[len(sa):]] != own:
            return f"{zs}卷的归属点改了，{zr}卷第 1 段没重跑（python run.py {slug}）"
    units = {ka[a["own"][i]] for i in keep if a["own"][i] >= 0}   # 本卷范围以内占点的单位与它们的所属政权
    units |= {ka[v] for k, v in a["pol"].items() if ka[int(k)] in units}
    sub = lambda d, ks, f=lambda v: v: {ks[int(k)]: f(v) for k, v in d.items() if ks[int(k)] in units}
    seat_ok = lambda d, ks, ss: {ks[int(k)]: ss[v]["id"] for k, v in d.items() if ks[int(k)] in units and ss[v]["id"] in ib}
    same = ((a["y"], a.get("m")) == (b["y"], b.get("m")) == (year, None)
            and [ka[a["own"][i]] if a["own"][i] >= 0 else None for i in keep] == [kb[u] if u >= 0 else None for u in b["own"][:len(keep)]]
            and sub(a["pol"], ka, lambda v: ka[v]) == sub(b["pol"], kb, lambda v: kb[v])
            and sub(a["lab"], ka) == sub(b["lab"], kb) and sub(a.get("labe", {}), ka) == sub(b.get("labe", {}), kb)
            and seat_ok(a["seat"], ka, sa) == seat_ok(b["seat"], kb, sb)
            and {ka[i] for i in a["h"] if ka[i] in units} == {kb[i] for i in b["h"] if kb[i] in units}
            and all(a.get(k) == b.get(k) for k in ("t", "d", "te", "de")))
    return None if same else f"{zs}卷 {year} 年节点改了，{zr}卷第 1 段没重跑（python run.py {slug}）"


def stale_late(slug):
    """清卷第 1 段读民国卷：1842 年起的点与 1910 年 8 月节点。民国卷改了而清卷第 1 段没重跑的，返回说明，否则 None。
    比的是：清卷末节点参与分区的点，除去民国卷没有对应的（content/late.txt 的「+ 点 ~年」），点数与民国卷相同；民国卷每个点在清卷都有同一政权的点：
    late.txt 写「甲 = 乙」的看乙，其余的在 5 km 以内找（清卷接着用本卷原有点的，坐标取本卷的；两卷键不同的同一政权照 global/decisions.toml 的 [polities] merge，见 core/v1/same.py），新加入的点（build/late_ids.json）坐标、今地、类型与民国卷逐项相同，末节点的标题、概述与
    民国卷首节点相同。民国卷的点名、英文与照搬的租界、铁路不在此比（改了要手动重跑清卷）"""
    LATE = reads()[3]
    if slug not in LATE:
        return None
    import json, math
    src, me = (ROOT / "eras" / s / "source.json" for s in (LATE[slug], slug))
    if not (src.exists() and me.exists()):
        return None
    mg, q = (json.loads(p.read_text(encoding="utf8")) for p in (src, me))
    a, b = mg["geo"]["snaps"][0], q["geo"]["snaps"][-1]
    msg = (f"{STALE_ZH.get(LATE[slug], LATE[slug])}卷首节点或归属点改了，{STALE_ZH.get(slug, slug)}卷第 1 段没重跑"
           f"（python run.py {slug}）")
    if (a["y"], a.get("m"), a.get("ti"), a["d"], a.get("te"), a.get("de")) != (b["y"], b.get("m"), b.get("t"), b["d"], b.get("te"), b.get("de")):
        return msg
    ka, kb = [u["k"] for u in mg["data"]["units"]], [u["k"] for u in q["data"]["units"]]
    sys.path.insert(0, str(ROOT / "core" / "v1"))
    import same as _same                                # global/decisions.toml [polities] merge（清卷第 1 段同用）
    xk = _same.cross_keys(slug, LATE[slug])
    same = {k: min(v) for k, v in xk.items() if len(v) == 1}
    pol = lambda sn, ks, u: (lambda p: same.get(p, p))(ks[int(sn["pol"][str(u)])]) if u >= 0 else None
    lid = ROOT / "eras" / slug / "build" / "late_ids.json"          # 1842 年起新加入的点：本卷 ID → 民国卷 ID，坐标、今地、类型逐项比
    if lid.exists():
        mgs = {x["id"]: x for x in mg["data"]["seeds"]}
        qs = {x["id"]: x for x in q["data"]["seeds"]}
        for qi, mi in json.loads(lid.read_text(encoding="utf8")).items():
            x, m = qs.get(qi), mgs.get(mi)
            if x is None or m is None or (x["lon"], x["lat"], x["mod"], x["t"]) != (m["lon"], m["lat"], m["mod"], m["t"]):
                return msg
    live = [(x, pol(b, kb, u)) for x, u in zip(q["data"]["seeds"], b["own"])
            if not x.get("a") or ((x["a"][0] is None or b["y"] >= x["a"][0]) and (x["a"][1] is None or b["y"] < x["a"][1]))]
    late = [l.split() for l in (ROOT / "eras" / slug / "content" / "late.txt").read_text(encoding="utf8").splitlines()
            if l.strip() and not l.lstrip().startswith("#")]
    eq = {t[0]: t[2] for t in late if len(t) > 2 and t[1] == "="}   # 民国卷的点 → 接着用的本卷原有的点
    own = {t[1] for t in late if t[0] == "+"}                       # 民国卷没有对应的点，本卷照旧用的
    if sum(x["id"] not in own for x, _ in live) != len(mg["data"]["seeds"]):
        return msg
    at = {x["id"]: (p,) for x, p in live}
    grid = {}
    for x, p in live:
        grid.setdefault((round(x["lon"]), round(x["lat"])), []).append((x, p))
    km = lambda x, y: math.hypot((x["lon"] - y["lon"]) * math.cos(math.radians((x["lat"] + y["lat"]) / 2)), x["lat"] - y["lat"]) * 111.2
    for m, u in zip(mg["data"]["seeds"], a["own"]):
        if m["id"] in eq:
            if at.get(eq[m["id"]]) != (pol(a, ka, u),):
                return msg
            continue
        near = [c for dx in (-1, 0, 1) for dy in (-1, 0, 1) for c in grid.get((round(m["lon"]) + dx, round(m["lat"]) + dy), [])]
        if not any(km(m, x) <= 5 and p == pol(a, ka, u) for x, p in near):
            return msg
    return None


def build_era(slug, html=False, draft=False):
    """第 1 段：各卷自己的构建脚本 → eras/<短名>/source.json"""
    d = ROOT / "eras" / slug
    (d / "build").mkdir(exist_ok=True)   # 有的卷（如唐宋）默认 build/ 已存在，全新克隆时没有
    args = [sys.executable, "run.py"] + (["--html"] if html else []) + (["--draft"] if draft else [])
    print(f"\n==== {slug} ====", flush=True)
    t0 = time.time()
    r = subprocess.run(args, cwd=d)
    if r.returncode != 0:
        sys.exit(f"失败：{slug}")
    print(f"==== {slug} 完成（{time.time() - t0:.0f}s）→ eras/{slug}/source.json", flush=True)


def run_core(eras, web=True, geo=False, lenient=False, draft=False):
    """第 2、3 段：全局表 → v1 数据 →（地形晕渲与全球底图）→ 新页面。
    lenient：已换到引擎的卷 engine.json 过期或缺了，这一遍先不带疆域（重算疆域之前出 v1、供引擎读归属用）"""
    steps = [("v1/registry.py", ["--lenient"] if lenient else []), ("v1/build.py", eras + (["--lenient"] if lenient else []))]
    if geo: steps += [("geo/relief.py", eras), ("geo/world.py", eras)]
    if web: steps += [("web/assemble.py", eras + (["--draft"] if draft else []))]
    for script, extra in steps:
        r = subprocess.run([sys.executable, str(ROOT / "core" / script)] + extra, cwd=ROOT)
        if r.returncode != 0:
            sys.exit(f"失败：core/{script}")


def migrated_eras():
    """疆域取统一引擎结果的卷（era.toml [engine] geometry = "engine"；2026-11 起各卷都是）"""
    try:
        import tomllib
    except ImportError:
        import tomli as tomllib
    return [s for s in SLUGS if tomllib.loads((ROOT / "eras" / s / "era.toml").read_text(encoding="utf8")).get("engine", {}).get("geometry") == "engine"]


def engine_pages(slugs, html=False):
    """按刚出的归属重算疆域 → eras/<短名>/engine.json（入库），第 2 段生成 v1 时换进去"""
    todo = [s for s in slugs if s in migrated_eras()]
    if not todo or html:
        return
    run_core([], web=False, lenient=True)
    for slug in todo:
        r = subprocess.run([sys.executable, str(ROOT / "core" / "engine" / "build.py"), slug], cwd=ROOT)
        if r.returncode != 0:
            sys.exit(f"失败：core/engine/build.py {slug}")
        shutil.copyfile(ROOT / "build" / "engine" / f"{slug}.json", ROOT / "eras" / slug / "engine.json")
        print(f"==== {slug} 疆域 → eras/{slug}/engine.json", flush=True)


def dependents(slugs):
    """以这几卷为准、照搬它们衔接节点的另一卷（global/junctions.toml 里 kind = "shared" 的）：为准的一卷重算了疆域，
    照搬它的卷 v1 与页面也要重出，否则 --check 查不出（它只比各卷自己的输入）"""
    try:
        import tomllib
    except ImportError:
        import tomli as tomllib
    t = tomllib.loads((ROOT / "global" / "junctions.toml").read_text(encoding="utf8"))
    out = []
    for j in t.get("junction", []):
        if j.get("kind") == "shared" and j.get("owner") in slugs:
            other = j["to"] if j["owner"] == j["from"] else j["from"]
            if other not in slugs and other not in out:
                out.append(other)
    return out


def hub_thumbs():
    """首页源文件与照 hub/thumbs.toml 重出缩略图以后的文字：（现在的，重出的，缩略图变了的卷，说明文字与节点标题对不上的卷）"""
    sys.path.insert(0, str(ROOT / "tools"))
    import thumbs
    text = (ROOT / "hub" / "index.html").read_text(encoding="utf8")
    return text, *thumbs.hub_redraw(text, ROOT)


def build_hub(draft=False):
    if not draft:   # 草稿页面只供预览，不拿来重出缩略图、改首页源文件
        old, new, stale, caps = hub_thumbs()
        if new != old:
            (ROOT / "hub" / "index.html").write_text(new, encoding="utf8", newline="\n")
            print(f"首页缩略图重出：{'、'.join(stale)}")
        if caps:
            print(f"注意：首页缩略图的说明文字与节点标题不同：{'、'.join(caps)}（改 hub/index.html 的 thumb-cap）")
    shutil.copyfile(ROOT / "hub" / "index.html", DOCS / "index.html")
    print("首页 → docs/index.html")


def check():
    sys.path.insert(0, str(ROOT / "core" / "web"))
    sys.path.insert(0, str(ROOT / "core" / "v1"))
    sys.path.insert(0, str(ROOT / "core" / "engine"))
    import importlib.util, json
    import assemble
    import falls
    import data as DA
    spec = importlib.util.spec_from_file_location("v1build", ROOT / "core" / "v1" / "build.py")   # core/engine 也有 build.py
    V1 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(V1)
    bad = 0
    for slug, title, years in ERAS:
        src, pub = ROOT / "eras" / slug / "source.json", DOCS / slug / "index.html"
        v1 = ROOT / "build" / "v1" / f"{slug}.json"
        notes = []
        if not src.exists():
            notes.append("缺 source.json"); bad += 1
        if not pub.exists():
            notes.append("docs/ 里缺这一卷"); bad += 1
        elif not v1.exists():
            notes.append("还没生成 v1 数据（无从比对新页面）")
        else:
            b = json.loads(v1.read_text(encoding="utf8"))
            st = V1.stale_inputs(slug, b)
            if st is None:
                notes.append("build/v1 是旧版构建的、没有输入记录（python run.py --web）"); bad += 1
            elif st:
                notes.append(f"v1 生成以后改过：{'、'.join(st[:3])}{' 等' if len(st) > 3 else ''}（python run.py --web）"); bad += 1
            if assemble.render(slug, b) != pub.read_text(encoding="utf8"):
                notes.append("docs/ 不是由当前 v1 数据生成的"); bad += 1
            if slug in migrated_eras():
                eng = ROOT / "eras" / slug / "engine.json"
                if not eng.exists() or json.loads(eng.read_text(encoding="utf8"))["meta"].get("input") != DA.fingerprint(slug, b):
                    notes.append("engine.json 不是按当前归属算的（python run.py " + slug + " 重算）"); bad += 1
        if src.exists() and (msg := stale_reader(slug) or stale_late(slug)):
            notes.append(msg); bad += 1
        if fst := falls.stale(slug):
            notes.append(f"灭国表 {len(fst)} 行英文没按当前中文登记（python core/web/falls.py lock {slug}）"); bad += 1
        print(f"  {slug:20s} {title}（{years}）  {'；'.join(notes) or '一致'}")
    notes = []
    if sha(DOCS / "index.html") != sha(ROOT / "hub" / "index.html"):
        notes.append("docs/index.html 与 hub/index.html 不同（python run.py --hub）")
    try:
        _, _, stale, caps = hub_thumbs()
        if stale:
            notes.append(f"缩略图过期：{'、'.join(stale)}（python run.py --hub）")
        if caps:
            notes.append(f"缩略图的说明文字与节点标题不同：{'、'.join(caps)}（改 hub/index.html 的 thumb-cap）")
    except SystemExit as e:
        notes.append(str(e))
    bad += len(notes)
    print(f"  {'hub':20s} 历代舆图首页  {'；'.join(notes) or '一致'}")
    return bad


def main():
    ap = argparse.ArgumentParser(description="历代舆图单仓构建")
    ap.add_argument("eras", nargs="*", metavar="短名", help="只构建这几卷；不写则全部")
    ap.add_argument("--html", action="store_true", help="各卷第 1 段只重新汇编、不重算疆域")
    ap.add_argument("--draft", action="store_true", help="英文缺译时也照常生成")
    ap.add_argument("--web", action="store_true", help="不重算各卷，只重建全局表、v1 数据和新页面")
    ap.add_argument("--v1", action="store_true", help="只重建全局表与 v1 数据包")
    ap.add_argument("--geo", action="store_true", help="重新生成地形晕渲与全球底图，再出新页面")
    ap.add_argument("--hub", action="store_true", help="只更新首页（连缩略图）")
    ap.add_argument("--check", action="store_true", help="只核对 docs/、各卷 v1 数据、engine.json 与首页（连缩略图）是否最新")
    ap.add_argument("--list", action="store_true", help="列出各卷短名")
    a = ap.parse_args()
    if a.list:
        for slug, title, years in ERAS:
            print(f"{slug:20s} {title}（{years}）")
        return
    if a.check:
        sys.exit(1 if check() else 0)
    unknown = [e for e in a.eras if e not in SLUGS]
    if unknown:
        sys.exit(f"没有这一卷：{'、'.join(unknown)}（python run.py --list 查看）")
    if a.v1 or a.web or a.geo:
        run_core(a.eras, web=a.web or a.geo, geo=a.geo, draft=a.draft)
        return
    DOCS.mkdir(exist_ok=True)
    (DOCS / ".nojekyll").touch()
    if not a.hub:
        todo = build_order(a.eras or SLUGS)
        for slug in todo:
            build_era(slug, a.html, a.draft)
        engine_pages(todo, a.html)
        run_core(todo + [d for d in dependents(todo) if d not in todo] if a.eras else [], draft=a.draft)
    build_hub(a.draft)


if __name__ == "__main__":
    main()
