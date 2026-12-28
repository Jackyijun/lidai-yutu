# -*- coding: utf-8 -*-
"""引擎的输入：一卷的 v1 数据包（归属点、节点）加上全局的山川、陆地，以及各卷 era.toml 的 [engine]。

  bundle(slug)            build/v1/<短名>.json
  view(slug)              归属点与各节点的「点 → 单位 → 政权」
  ranges()                全局山脉：每条取一种画法（global/decisions.toml 的 [physical.prefer]，其余取多数卷）
  rivers(b) / lakes(b)    界河与湖：取本卷画的（黄河、淮河等历代改道，各卷画的是本时代的河道）
  land(bbox)              Natural Earth 1:10m 陆地与小岛（经纬度多边形）
  ne_ranges()             Natural Earth 山地多边形
  frontier(slug)          手绘外缘（隋唐、两晋），没有则 None
  fingerprint(slug, b)    引擎输入的指纹（归属点、节点归属、引擎参数、外缘、可达倍数、国界墙、区划、重要地域）：eras/<短名>/engine.json 过期没有，靠它判断
  spec / region / reach_mult / walls    各卷的外缘设置、推算范围、各点可达倍数、国界墙（global/walls.toml）
  zones / sub             二级区划：按 v1 节点的 zone 分块（汉末卷的州）/ 按治所就近细分一个单位的格子（战国卷的秦郡）
  regions(b)              重要地域（唐宋、宋元的燕云十六州）：成员点与分区
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import shapely
from shapely.geometry import shape, box

ROOT = Path(__file__).resolve().parents[2]
V1 = ROOT / "build" / "v1"
NE = ROOT / "geodata" / "ne"
ERAS = ["shiqian", "xiashang-xizhou", "chunqiu", "zhanguo", "qinhan", "hanmosanguo", "liangjin-nanbeichao", "suitang", "tangsong", "songyuan", "yuanming", "qing", "minguo-xinzhongguo"]   # 同 core/v1/registry.py 的 ERAS（引擎不 import v1 的模块；加卷时两处同改，根 run.py 的 ERAS 另带图名）

try:
    import tomllib
except ImportError:
    import tomli as tomllib

_B = {}


def bundle(slug):
    if slug not in _B:
        p = V1 / f"{slug}.json"
        if not p.exists():
            sys.exit(f"缺 build/v1/{slug}.json，先运行 python run.py --v1")
        b = json.loads(p.read_text(encoding="utf8"))
        if b.get("v") != 2:
            sys.exit(f"build/v1/{slug}.json 是旧版格式（v {b.get('v')}），先运行 python run.py --v1")
        _B[slug] = b
    return _B[slug]


def dec(a):
    """v1 的整数差分序列 → [(经, 纬)]"""
    x = y = 0; out = []
    for i in range(0, len(a) - 1, 2):
        x += a[i]; y += a[i + 1]; out.append((x / 100, y / 100))
    return out


def view(slug, b=None):
    """引擎读入的「点 → 单位 → 政权」（《规范-数据与构建》第二节「统一数据格式 v1」），取 v1 的 places 与各节点的 own / pol：

      seeds  [(经, 纬, 键)]
      nodes  [(t, own, pol, active)]：own = 各点归哪个单位（polities 的序号，字符串；不属任何单位为 None），
             pol = {单位: 政权}，active = 各点这一节点是否参与分区（None 为全部参与）

    归属点写了 t1 的（春秋、战国为早期小国、戎狄补的点，seeds.txt 的 ~年份），t1 以后的节点不参与分区；
    写了 t0 的（seeds.txt 的 ^年份，如战国卷前280 起的下辨），t0 以前的节点不参与分区。
    衔接节点上 v1 的 own 已按照搬来的疆域对齐过的（core/v1/engine_geom.py 的 align_own），取本卷原来的归属 own_src；
    退出分区的点对齐后去掉了有名无地的单位的（align_retired），取原来的政权表 pol_src。"""
    b = b or bundle(slug)
    S = [(p["lon"], p["lat"], p["key"]) for p in b["places"]]
    ends = [p.get("t1") for p in b["places"]]
    starts = [p.get("t0") for p in b["places"]]
    some = any(e is not None for e in ends) or any(s is not None for s in starts)
    N = []
    for n in b["nodes"]:
        own = [None if v is None or v < 0 else str(v) for v in n.get("own_src", n["own"])]
        act = [(e is None or n["t"] <= e) and (s is None or n["t"] >= s) for e, s in zip(ends, starts)] if some else None
        N.append((n["t"], own, {k: str(v) for k, v in n.get("pol_src", n["pol"]).items()}, act))
    return S, N


# ---------------- 全局山脉 ----------------
def ranges():
    """[(全局 ID, 是否主干, [(经, 纬)])]，每个全局 ID 一条"""
    prefer = tomllib.loads((ROOT / "global" / "decisions.toml").read_text(encoding="utf8")).get("physical", {}).get("prefer", {})
    cand = defaultdict(list)                  # gid → [(卷, 主干, 几何)]
    for slug in ERAS:
        for it in bundle(slug)["items"]:
            if it["c"] == "range" and it.get("geo") and it.get("gid"):
                g = [tuple(p) for p in it["geo"]]
                cand[it["gid"]].append((slug, bool(it.get("major")), g))
    out = []
    for gid in sorted(cand):
        L = cand[gid]
        want = prefer.get(gid, {}).get("era")
        pick = [x for x in L if x[0] == want]
        if not pick:                          # 取画法相同的卷最多的一种；并列取卷次靠后的
            cnt = Counter(tuple(x[2]) for x in L)
            best = max(cnt.values())
            pick = [x for x in reversed(L) if cnt[tuple(x[2])] == best]
        slug, _, g = pick[0]
        major = any(x[1] for x in L if x[2] == g)
        out.append((gid, major, g))
    return out


# ---------------- 本卷的河湖 ----------------
def rivers(b, weights):
    """{全局 ID: [[(经, 纬)], …]}，只取 weights 里列出的界河"""
    its = {it["i"]: it for it in b["items"]}
    out = defaultdict(list)
    for r in b["base"]["rivers"]:
        it = its.get(r.get("it"))
        if r.get("ng"):                    # 只供显示、不作界河的段（清卷 1855 年以后的黄河新道：引擎不按年代取舍河道）
            continue
        if it and it.get("gid") in weights:
            out[it["gid"]].append(dec(r["p"]))
    return dict(out)


def lakes(b):
    out = []
    for lk in b["base"]["lakes"]:
        pts = dec(lk["r"])
        if len(pts) >= 4:
            out += [g for g in shapely.get_parts(shapely.make_valid(shapely.Polygon(pts))) if g.geom_type == "Polygon"]
    return out


# ---------------- 陆地 ----------------
_LAND = None


def land(bbox):
    """经纬度 bbox（西, 东, 南, 北）内的陆地多边形列表；东经可大于 180（接缝以东）；不含整块在南纬 60° 以南的（南极洲）"""
    global _LAND
    if _LAND is None:
        polys = []
        for nm in ("ne_10m_land", "ne_10m_minor_islands"):
            for f in json.loads((NE / f"{nm}.geojson").read_text(encoding="utf8"))["features"]:
                g = shape(f["geometry"])
                # 整块在南纬 60° 以南的（南极洲）不要，与全球底图（core/geo/config.toml 的 south）同界。元明卷的窗口南到 89°S，
                # 南极洲裁到窗口以后沿 89°S 的一边只剩首尾两点、横跨约 200 个经度，投影以后成了横穿窗口的一条直线，
                # 这块多边形盖住了窗口近一半，海面都算成了陆地（小修第 3 批）
                polys += [q for q in shapely.get_parts(g) if q.bounds[3] > -60]
        _LAND = polys
    W, E, S, N = bbox
    out = []
    for shift in (0, 360):                    # 接缝以东（东经 180 以东）的陆地平移 360°
        bb = box(W - shift, S, E - shift, N)
        for p in _LAND:
            if p.intersects(bb):
                q = p.intersection(bb)
                if shift:
                    q = shapely.transform(q, lambda a: a + [shift, 0])
                out += [g for g in shapely.get_parts(q) if g.geom_type == "Polygon"]
    return out


_NER = None


def ne_ranges():
    """Natural Earth 山地多边形（Range/mtn，面积 60 平方度以下）"""
    global _NER
    if _NER is None:
        _NER = []
        for f in json.loads((NE / "ne_10m_geography_regions_polys.geojson").read_text(encoding="utf8"))["features"]:
            p = f["properties"]
            if f["geometry"] and p.get("FEATURECLA") == "Range/mtn":
                g = shape(f["geometry"])
                if g.area < 60:
                    _NER.append(g if g.is_valid else shapely.make_valid(g))
    return _NER


# ---------------- 外缘 ----------------
def frontier(slug):
    """手绘外缘（经纬度点列），各卷 content/frontier.py 的 outer_lonlat()；没有则 None"""
    p = ROOT / "eras" / slug / "content" / "frontier.py"
    if not p.exists():
        return None
    return load_source(p, f"frontier_{slug.replace('-', '_')}").outer_lonlat()


# ---------------- 各卷的引擎设置（era.toml 的 [engine]） ----------------
def spec(slug):
    """era.toml 的 [engine]：
      outer = "frontier"   手绘外缘（content/frontier.py 的 outer_lonlat()）
      outer = "reach"      按可达代价定外缘；box = 推算范围 [西, 东, 南, 北]，exclude = 推算范围里剔除的多边形（民国卷的欧洲、非洲），
                           seeds = 写各点可达倍数的史料文件（文本里的 R=倍数，或 Python 文件里的 RM；也可以是几个文件的列表，见 reach_mult）
                           reach = 本卷的默认可达代价（不写取 config.toml [outer] reach 的 130；史前卷的文化分布是遗址周围的一片，写得小）
      outer = "box"        box 以内的陆地全部分给代价最近的点，不按可达代价截断；外缘由不属任何一方的点（·）定（春秋、战国）
      walls = true / prov_walls = true   烧国界墙（全局表 global/walls.toml）/ 今中国省界弱墙（民国）
      walls = "dated"      只烧注了起年、本遍有节点在起止之内的几段（条约早已划定的：额尔古纳河 1689 年、恰克图界 1727 年等），
                           其余今国界一概不用（清卷 1842 年以前的一遍）
      simplify = 0.25      覆盖简化容差（格），不写取 config.toml 的 [trace] simplify（0.06）；视野大、节点多的卷放宽，免得页面过大
      far_islands = true   远洋小岛也并入最近的一方（民国卷：殖民地、委任统治地的群岛多没有归属点）；缺省只认离有主地闭运算半径以内的
      zones = true         二级区划（汉末卷的州）：各点所在的区划块取 v1 节点的 zone（本卷第 1 段逐节点写出），
                           按「单位 × 区划」分块描界，另出区划界 zb 与区划名 zl（zone_label_min：标名的最小面积，平方度）
      label_at = {名 = [经, 纬]}   单位（按键，政权层同用）、区划的名字优先标在这里：那里到边界的距离不到最宽处八成的年份不用；labels = "zhanguo" 的卷只有政权层读
      labels = "zhanguo"   单位注记按战国式页面的写法（春秋、战国）：陆上最大的一块另加飞地，最多 3 处，面积按旧页面的格数
      sub.unit / sub.hosts / sub.near / sub.seats   一个单位的格子再按治所就近细分（战国卷的秦郡）：unit 是被细分的单位，
                           hosts 是治所须落在其疆域里的单位（near：离其疆域不到这么多格的也算），治所取 v1 里 seats 那一类条目
                           （键 k、经纬度、始置年）；另出各块的多边形 zp 与注记 zpl
      sub.fixed            [[归属点, 块], …]：这些归属点的势力格整块归某块，不按治所远近分（战国卷的下辨归陇西郡）；第一项可以写
                           空格隔开的几个点；块可以写几个，取那一年已有治所的第一个（战国卷的怀：河内郡未置时归三川郡）
      sub.extra            [[名, 经, 纬, 块], …]：只为细分补的点，不参与本卷的分区：连同当年的归属点再分一遍格子，补的点分到的那片
                           归那一块（战国卷的襄阳归南郡，同一格里的邓归南阳郡），可以跨几块势力格，也会从 sub.fixed 写定的格子里
                           分走；块的写法同 sub.fixed
      sub.seat_at          {块 = 归属点}：治所在不在 hosts 境内、离各处多远，按这个归属点算，不按治所自己的坐标（战国卷的上郡：
                           郡治肤施城落在另一个归属点的势力格里）
      pins = "active"      每个节点只护本节点参与分区的点（缺省 "all"：全卷参与过分区的点都当护点）；卷中改换一批归属点时用，
                           保此前节点的几何不变（隋唐卷 670 年起改用唐宋卷的点；宋元卷的辅助点；秦汉卷只画秦郡界的点；汉末卷黑山军的几点）。与重要地域同用时，
                           地域按起始节点的护点描，须与按全卷护点描的相同，否则停下
      align_retired = true 不归引擎：生成 v1 时，退出分区的点按画出来的疆域对齐归属，有名无地的单位从节点里去掉（core/v1/engine_geom）
      [[engine.pass]]      分段：from = "年.月" 起的节点另算一遍，本遍可改写 walls、prov_walls、far_islands、seeds、reach 几项，各遍的代价、
                           护点、位移场与可达倍数各算各的，只用本遍节点里参与过分区的点（清卷 1842 年起改用民国卷的点、照民国卷烧国界墙，
                           此前的节点逐字节不变）。不能与区划块、细分、重要地域同用
      geometry = "engine"  不归引擎：生成 v1 时疆域取 eras/<短名>/engine.json（各卷都写）
      unit_lines = true / unit_label_min   不归引擎：生成 v1 时按画出来的单位出单位界与单位名（秦汉卷的郡界，core/v1/engine_geom）
    引擎只读这里、v1 数据包、全局表（山川、国界墙）与各卷的两样史料：手绘外缘 content/frontier.py、写可达倍数的 seeds 文件"""
    t = tomllib.loads((ROOT / "eras" / slug / "era.toml").read_text(encoding="utf8"))
    s = t.get("engine")
    if not s:
        sys.exit(f"eras/{slug}/era.toml 没有 [engine]，这一卷还没接上统一引擎")
    if "reach" in s and s.get("outer") != "reach":
        sys.exit(f"eras/{slug}/era.toml [engine] 写了 reach，只有 outer = \"reach\" 的卷才用得上")
    return s


PASS_KEYS = ("walls", "prov_walls", "far_islands", "seeds", "reach")     # [[engine.pass]] 里可以改写的设置


def passes(slug, s, N):
    """[engine] 的分段（[[engine.pass]]）：[(本遍的设置, 节点序号列表)]，按时间先后。没写的卷只有一遍（设置照 [engine]）；
    写了的，from 以前的节点用 [engine] 的设置，from 起（含）到下一段的 from 以前用 [engine] 改写本段那几项后的设置"""
    base = {k: v for k, v in s.items() if k != "pass"}
    ps = s.get("pass") or []
    if not ps:
        return [(base, list(range(len(N))))]
    if not (isinstance(ps, list) and all(isinstance(p, dict) for p in ps)):
        sys.exit(f"eras/{slug}/era.toml 的分段要写成 [[engine.pass]]（两层方括号，每段一表）")
    cuts = []
    for p in ps:
        f = p.get("from")
        if not (isinstance(f, str) and len(f.split(".")) == 2 and all(x.lstrip("-").isdigit() for x in f.split("."))
                and 1 <= int(f.split(".")[1]) <= 12):
            sys.exit(f"eras/{slug}/era.toml [[engine.pass]] 的 from 要写成带引号的「年.月」（月 1—12），如 \"1842.01\"")
        bad = [k for k in p if k != "from" and k not in PASS_KEYS]
        if bad:
            sys.exit(f"eras/{slug}/era.toml [[engine.pass]] 只能改写 {'、'.join(PASS_KEYS)}，不能写 {'、'.join(bad)}")
        cuts.append(_month(f))
    if cuts != sorted(set(cuts)):
        sys.exit(f"eras/{slug}/era.toml [[engine.pass]] 的 from 须递增")
    out = []
    for k in range(len(ps) + 1):
        lo = cuts[k - 1] if k else -10 ** 9
        hi = cuts[k] if k < len(ps) else 10 ** 9
        idx = [j for j, n in enumerate(N) if lo <= n[0] < hi]
        if not idx:
            sys.exit(f"eras/{slug}/era.toml [[engine.pass]]：第 {k + 1} 遍没有节点")
        out.append((dict(base, **{q: v for q, v in ps[k - 1].items() if q != "from"}) if k else base, idx))
    return out


def load_source(p, name):
    """按源文件载入一个 Python 文件（不读 __pycache__：改了又改回、同一秒内大小不变时，按时间戳判断的字节码缓存会用错）"""
    import types
    m = types.ModuleType(name)
    m.__file__ = str(p)
    exec(compile(Path(p).read_text(encoding="utf8"), str(p), "exec"), m.__dict__)
    return m


def era_module(slug, rel):
    """载入一卷自己的 Python 史料文件（seeds 指向的 content/seeds.py），只读其中的常量"""
    p = ROOT / "eras" / slug / rel
    return load_source(p, f"cfg_{slug.replace('-', '_')}_{p.stem}")


def reach_mult(slug, s, prev=None):
    """各点可达代价倍数，{点 ID: 倍数}，没列的点取 1。seeds 指向本卷的史料：文本文件（或文件夹里的各个 .txt）里每行
    「点 经 纬 归属 …」后面的 R=倍数（唐宋、宋元、民国），或 Python 文件里的 RM 字典（汉末、秦汉）；也可以写成几个文件的列表
    （元明卷读宋元卷的 seeds.txt 加本卷的），路径相对本卷目录。不写 seeds、也没有 content/seeds.txt 的卷一律取 1。
    列表里文本文件的「甲 = 乙」「甲 > 乙」两种行（清卷 content/late.txt：1842 年起改用民国卷的点，同一处的接着用本卷的键，
    重名的改键）：此前各文件读到的甲的倍数（没有则 1）改记在乙名下（不读本文件前面各行改写过的）；同一文件的「+ 乙 ~年」行
    （本卷原有的点照旧用到那一年）要另写倍数的加 R=，不写的取 1；prev 是此前各文件读到的"""
    out = dict(prev or {})
    if isinstance(s.get("seeds"), list):           # 几个文件（元明卷：宋元卷的点 + 本卷补的点；清卷：宋元卷、元明卷的点 + 本卷补的点；各份不许重名，两卷第 1 段查过）
        for one in s["seeds"]:
            out = reach_mult(slug, dict(s, seeds=one), out)
        return out
    p = ROOT / "eras" / slug / s.get("seeds", "content/seeds.txt")
    if "seeds" not in s and not p.exists():
        return out
    if not p.exists():
        sys.exit(f"eras/{slug}/era.toml [engine] 的 seeds 指向的 {s['seeds']} 不存在")
    if p.suffix == ".py":
        rm = getattr(era_module(slug, s["seeds"]), "RM", None)
        if not isinstance(rm, dict):
            sys.exit(f"eras/{slug}/{s['seeds']}：era.toml [engine] 的 seeds 指向的 Python 文件里要有字典 RM（点 ID → 可达倍数）")
        return {**out, **{str(k): float(v) for k, v in rm.items()}}
    files = sorted(p.glob("*.txt")) if p.is_dir() else [p]
    for f in files:
        base = dict(out)                            # 「=」「>」读此前各文件的值，不读本文件前面各行改过的（甲可能正是更早一行的乙）
        for line in f.read_text(encoding="utf8").splitlines():
            t = line.split()
            if not t or t[0].startswith("#"):
                continue
            if len(t) >= 3 and t[1] in ("=", ">"):
                out[t[2]] = base.get(t[0], 1.0)
                continue
            k, rest = (t[1], t[3:]) if t[0] == "+" else (t[0], t[4:])
            if t[0] == "+":
                out.pop(k, None)
            for x in rest:
                if x.startswith("R="):
                    out[k] = float(x[2:])
    return out


def sub(slug, s, b=None):
    """[engine] sub：(被细分的单位, 治所须落在其中的单位, 容差格数, [(块键, 经, 纬, 始置年)], [(归属点键, (块键, …))], [(名, 经, 纬, (块键, …))])；
    没写 sub 的卷返回 None。era.toml 里 sub.unit、sub.hosts 写单位键（如「秦」），这里换成节点里的单位序号；治所取 v1 里
    sub.seats 那一类条目（战国卷的 jun：块键是条目的 k，始置年取条目的 t），sub.seat_at 里写了归属点的取那个点的坐标。
    sub.fixed 写 [[归属点键, 块键], …]：那些归属点（第一项可写空格隔开的几个）的势力格整块归这一块，不按治所远近分；块键可以写
    几个，取那一年治所已参与的第一个；归属点那年不参与分区、不属被细分的单位，或所写各块的治所都还没参与时，照常按治所分。
    sub.extra 写 [[名, 经, 纬, 块键], …]：只为细分补的点，同当年的归属点一起再分一遍格子，分到的那片归它的块（写定的格子里也会
    分走），块键的写法与取法同 sub.fixed"""
    if not s.get("sub"):
        return None
    c = s["sub"]
    where = f"eras/{slug}/era.toml [engine] "
    miss = [k for k in ("unit", "hosts", "seats") if k not in c] if isinstance(c, dict) else ["unit", "hosts", "seats"]
    if miss:
        sys.exit(f"{where}sub 要写 sub.unit、sub.hosts、sub.seats（缺 {'、'.join(miss)}；sub.near 可不写）")
    odd = sorted(set(c) - {"unit", "hosts", "seats", "near", "fixed", "extra", "seat_at"})
    if odd:
        sys.exit(f"{where}sub 里有不认得的键：{'、'.join(odd)}")
    b = b or bundle(slug)
    ix = {p["key"]: str(i) for i, p in enumerate(b["polities"])}
    if c["unit"] not in ix:
        sys.exit(f"{where}sub.unit：被细分的单位「{c['unit']}」不在本卷的政权表里")
    places = {p["key"]: (p["lon"], p["lat"]) for p in b["places"]}
    at = c.get("seat_at", {})
    if not isinstance(at, dict) or set(map(type, at.values())) - {str}:
        sys.exit(f"{where}sub.seat_at：要写成 {{ 块 = 归属点 }}（{at}）")
    seats = []
    for it in b["items"]:
        if it.get("c") == c["seats"]:
            k = str(it["k"])
            if k in at and at[k] not in places:
                sys.exit(f"{where}sub.seat_at：「{k}」写的归属点「{at[k]}」不在本卷")
            lon, lat = places[at[k]] if k in at else (float(it["lon"]), float(it["lat"]))
            seats.append((k, lon, lat, it["t"] // 12))
    if not seats:
        sys.exit(f"{where}sub.seats：本卷没有「{c['seats']}」类条目")
    keys = {k for k, _, _, _ in seats}
    if set(at) - keys:
        sys.exit(f"{where}sub.seat_at：没有这些块：{'、'.join(sorted(set(at) - keys))}")
    fixed = []
    for e in c.get("fixed", []):
        ok = isinstance(e, list) and len(e) >= 2 and all(isinstance(v, str) for v in e)
        if not ok or not e[0].split() or set(e[0].split()) - set(places) or set(e[1:]) - keys:
            sys.exit(f"{where}sub.fixed：每项写 [归属点键, 块键, …]，归属点（可写空格隔开的几个）须在本卷，块键须是已有的治所（{e}）")
        fixed += [(p, tuple(e[1:])) for p in e[0].split()]
    dup = sorted({p for p, _ in fixed if sum(q == p for q, _ in fixed) > 1})
    if dup:
        sys.exit(f"{where}sub.fixed：同一个归属点写了两遍：{'、'.join(dup)}")
    extra = []
    for e in c.get("extra", []):
        ok = isinstance(e, list) and len(e) >= 4 and isinstance(e[0], str) and all(type(v) in (int, float) for v in e[1:3])
        if not ok or set(map(str, e[3:])) - keys:
            sys.exit(f"{where}sub.extra：每项写 [名, 经, 纬, 块键, …]，块键须是已有的治所（{e}）")
        if "box" in s and not (s["box"][0] <= e[1] <= s["box"][1] and s["box"][2] <= e[2] <= s["box"][3]):
            sys.exit(f"{where}sub.extra：「{e[0]}」（{e[1]}, {e[2]}）在推算范围 box 以外（经、纬写反了？）")
        extra.append((e[0], float(e[1]), float(e[2]), tuple(e[3:])))
    dup = sorted({x[0] for x in extra if x[0] in places or sum(y[0] == x[0] for y in extra) > 1})
    if dup:
        sys.exit(f"{where}sub.extra：名字与本卷的归属点相同，或写了两遍：{'、'.join(dup)}")
    return (ix[c["unit"]], tuple(ix[h] for h in c["hosts"] if h in ix), float(c.get("near", 0)), seats, fixed, extra)


def zones(slug, s, b, N):
    """[engine] zones = true：各节点各点所在的区划块（与 N 等长，每项是各点的块键字符串，None 为不分块），取 v1 节点的 zone
    （汉末卷的州块「州|政权」，由本卷第 1 段逐节点写出）；没写 zones 的卷返回 None"""
    if not s.get("zones"):
        return None
    nodes = b["nodes"]
    if len(nodes) != len(N):
        sys.exit(f"{slug}：v1 节点数与引擎读入的节点数不同")
    out = []
    for n, (t, own, pol, act) in zip(nodes, N):
        z = n.get("zone")
        if z is None or len(z) != len(own):
            sys.exit(f"{slug}：era.toml [engine] 写了 zones，v1 节点 {t // 12} 年却没有（或长度不对的）zone；先运行 python run.py {slug}")
        out.append([None if u is None else z[i] for i, u in enumerate(own)])
    return out


def regions(b):
    """重要地域（v1 base.regions，唐宋、宋元的燕云十六州）：[(起年, 成员点序号, [(分区成员点序号, 画不画分界线)])]。
    成员点含 extra（雄州、霸州），由第 1 段构建（eras/<短名>/src/build.py）写进 m"""
    out = []
    for R in (b.get("base") or {}).get("regions", []):
        if "m" not in R or any("m" not in g for g in R.get("groups", [])):
            sys.exit(f"{b.get('era', '')}：v1 base.regions 第 {len(out) + 1} 个地域没写成员点 m（source.json 过期？先运行 python run.py {b.get('era', '<短名>')}）")
        out.append((R["y0"], list(R["m"]), [(list(g["m"]), bool(g.get("line"))) for g in R.get("groups", [])]))
    return out


def view_seeds(b):
    return [(p["lon"], p["lat"], p["key"]) for p in b["places"]]


def region(slug, s):
    """reach 卷的推算范围（经纬度多边形）：box 减去 era.toml [engine] 的 exclude"""
    W, E, S, N = s["box"]
    g = box(W, S, E, N)
    ex = s.get("exclude", [])
    if ex:
        g = g.difference(shapely.union_all([shapely.Polygon(p) for p in ex]))
    return g


def _month(s_):
    y, m = s_.split("."); return int(y) * 12 + int(m) - 1


def wall_table():
    """全局国界墙表 global/walls.toml：ne_skip（今国界里不用的框）、ne_var（有时效的今国界段）、manual（手画的历史界线）"""
    t = tomllib.loads((ROOT / "global" / "walls.toml").read_text(encoding="utf8"))
    bad = lambda msg: sys.exit("global/walls.toml：" + msg)
    names = [w["name"] for w in t.get("ne_skip", [])]
    if len(set(names)) != len(names):
        bad("ne_skip 里有重名的框")
    for k, need in (("ne_skip", ("name", "poly")), ("ne_var", ("name", "skip")), ("manual", ("name", "line"))):
        for w in t.get(k, []):
            miss = [f for f in need if f not in w]
            if miss:
                bad(f"{k}「{w.get('name', '?')}」缺 {'、'.join(miss)}")
            for f in ("from", "to"):
                if f in w and not (isinstance(w[f], str) and len(w[f].split(".")) == 2 and all(x.lstrip("-").isdigit() for x in w[f].split("."))):
                    bad(f"{k}「{w['name']}」的 {f} 要写成带引号的「年.月」，如 \"1953.07\"")
    for w in t.get("ne_var", []):
        if w["skip"] not in names:
            bad(f"ne_var「{w['name']}」的 skip「{w['skip']}」不在 ne_skip 里")
    return t


def wall_view(times, T=None, dated=False):
    """一卷用到的国界墙表：global/walls.toml 去掉对这一卷没有意义的时效。times 是本卷各节点的月序号。
    dated（[engine] walls = "dated"）：只留注了起年、有节点在起止之内的 ne_var 与 manual，都按时效烧，不当常设墙。
    ne_var 的起止涵盖本卷每一个节点的（如清卷以后的卷之于 1858 年起的黑龙江界），那段今国界在这一卷就是常设墙：
    它的框从 ne_skip 里去掉，这段 ne_var 也不再另作有时效的墙；manual 涵盖每一个节点的改作常设（去掉 from、to）；
    一个节点也不在起止之内的 ne_var、manual 去掉。
    这样各段今国界注上起始年月以后，节点都在那以后的卷（民国卷）读到的表与没注时逐条相同，疆域与指纹都不变"""
    import copy
    T = copy.deepcopy(wall_table() if T is None else T)
    t0, t1 = min(times), max(times)
    span = lambda w: (_month(w["from"]) if "from" in w else -10 ** 9, _month(w["to"]) if "to" in w else 10 ** 9)
    always = lambda w: span(w)[0] <= t0 and t1 < span(w)[1]
    never = lambda w: not any(span(w)[0] <= t < span(w)[1] for t in times)
    if dated:
        for k in ("ne_var", "manual"):
            T[k] = [w for w in T.get(k, []) if "from" in w and not never(w)]
        T["ne_skip"] = [w for w in T.get("ne_skip", []) if w["name"] in {v["skip"] for v in T["ne_var"]}]
        return T
    fixed_boxes = {w["skip"] for w in T.get("ne_var", []) if always(w)}
    # 本卷没有一个节点在起止之内的不要：引擎把各段有时效的墙都并进位移场的避让范围（core/engine/build.py 的 wallm），
    # 留着会让不相干的卷界线微变、指纹也变。它的框照旧从常设墙里扣去
    T["ne_var"] = [w for w in T.get("ne_var", []) if w["skip"] not in fixed_boxes and not never(w)]
    T["ne_skip"] = [w for w in T.get("ne_skip", []) if w["name"] not in fixed_boxes]
    T["manual"] = [w for w in T.get("manual", []) if not (("from" in w or "to" in w) and never(w))]
    for w in T["manual"]:
        if ("from" in w or "to" in w) and always(w):
            w.pop("from", None)
            w.pop("to", None)
    return T


def walls(slug, s, times):
    """国界墙（民国式），取全局表 global/walls.toml（经 wall_view 按本卷节点的年代取舍时效）。返回 dict：fixed = 常设墙折线、
    prov = 今中国省界（弱墙）、var = [(名称, 折线, 起月, 止月)]；折线都是经纬度点列。没有墙的卷返回 None"""
    if not s.get("walls"):
        return None
    dated = s["walls"] == "dated"
    if not dated and s["walls"] is not True:
        sys.exit(f"eras/{slug}/era.toml [engine] walls 只能是 true、false 或 \"dated\"")
    if dated and s.get("prov_walls"):
        sys.exit(f"eras/{slug}/era.toml [engine] walls = \"dated\" 时不能写 prov_walls")
    T = wall_view(times, dated=dated)
    skips = {w["name"]: w["poly"] for w in T.get("ne_skip", [])}
    W, E, S, N = s["box"]
    BB = box(W - 1, S - 1, E + 1, N + 1)
    reg = region(slug, s)
    ctry = []
    for f in json.loads((NE / "ne_10m_admin_0_countries_chn.geojson").read_text(encoding="utf8"))["features"]:
        if f["geometry"]:
            g = shape(f["geometry"])
            if g.intersects(BB):
                ctry.append(g.intersection(BB))
    landu = shapely.union_all(land((W - 1, E + 1, S - 1, N + 1)))
    coast = landu.boundary.buffer(0.04)
    bl = shapely.union_all([g.boundary for g in ctry]).difference(coast)
    skip = shapely.union_all([shapely.Polygon(p) for p in skips.values()])
    fixed_g = bl.difference(skip).intersection(reg.buffer(0.5))

    def lines(g):
        return [list(l.coords) for l in shapely.get_parts(shapely.line_merge(g)) if l.geom_type == "LineString" and len(l.coords) > 1]

    def seg(pts):
        return list(shapely.segmentize(shapely.LineString(pts), 0.05).coords)

    timed = lambda w: "from" in w or "to" in w
    span = lambda w: (_month(w["from"]) if "from" in w else -10 ** 9, _month(w["to"]) if "to" in w else 10 ** 9)
    fixed = [] if dated else lines(fixed_g) + [seg(w["line"]) for w in T.get("manual", []) if not timed(w)]
    var = [(w["name"], [seg(w["line"])], *span(w)) for w in T.get("manual", []) if timed(w)]
    var += [(w["name"], lines(bl.intersection(shapely.Polygon(skips[w["skip"]]))), *span(w)) for w in T.get("ne_var", [])]
    prov = []
    if s.get("prov_walls"):
        P = json.loads((ROOT / "geodata" / "prov" / "tangsong.json").read_text(encoding="utf8"))
        pv = [shapely.Polygon(dec(r)) for p in P for r in p["r"] if len(r) >= 6]
        pb = shapely.union_all([g.boundary for g in pv]).difference(coast).difference(fixed_g.buffer(0.1))
        prov = lines(pb)
    return dict(fixed=fixed, prov=prov, var=var)


# ---------------- 引擎输入的指纹（第 7 步） ----------------
# era.toml [engine] 里只在生成 v1 时用、引擎不读的几项，不计入指纹。align_retired 也不归引擎，但隋唐卷的 engine.json 是连它一起
# 算的指纹，列进来会让那份结果白白过期，所以不列
V1_ONLY = ("geometry", "unit_lines", "unit_label_min")


def fingerprint(slug, b=None):
    """由引擎读入的东西算一个指纹：归属点与各节点的「点 → 单位 → 政权」（view）、core/engine/config.toml、
    era.toml 的 [engine]（含推算范围 box、exclude）、手绘外缘的点列、各点可达倍数、国界墙表、区划块与细分治所、重要地域的成员点。
    各卷页面疆域取 eras/<短名>/engine.json 时，拿它判断那份结果是不是按当前输入算的。外缘、可达倍数、墙都按读出来的数据算，
    改注释不必重算（架构整理第五批起；此前可达倍数与国界墙漏算，外缘按文件字节算）。
    山脉、界河、陆地等全局底图不计在内（改了要手动重算：python run.py <短名>）。"""
    import hashlib
    b = b or bundle(slug)
    js = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf8")
    S, N = view(slug, b)
    sp = spec(slug)
    h = hashlib.sha1()
    h.update(js([[list(x) for x in S], [[t, own, sorted(pol.items()), act] for t, own, pol, act in N]]))
    h.update((ROOT / "core" / "engine" / "config.toml").read_bytes())
    h.update(js({k: v for k, v in sp.items() if k not in V1_ONLY}))
    fr = frontier(slug)
    if fr is not None:                                # 手绘外缘
        h.update(js(fr.tolist()))
    P = passes(slug, sp, N)
    for i, (ps, idx) in enumerate(P):                 # 分段的卷各遍各算（没分段的卷只有一遍，同此前）
        if ps.get("outer") == "reach" and (i == 0 or ps.get("seeds") != P[0][0].get("seeds")):   # 各点可达倍数
            h.update(js(sorted(reach_mult(slug, ps).items())))
        if ps.get("walls"):                           # 国界墙表（按本遍节点的年代取舍时效以后的；不算说明文字）
            T = wall_view([N[j][0] for j in idx], dated=ps["walls"] == "dated")
            h.update(js({k: [{f: v for f, v in w.items() if f != "note"} for w in T.get(k, [])] for k in ("ne_skip", "ne_var", "manual")}))
    if sp.get("zones"):                               # 区划块
        h.update(js(zones(slug, sp, b, N)))
    if sp.get("sub"):                                 # 细分：治所表
        h.update(js(sub(slug, sp, b)))
    reg = regions(b)
    if reg:                                           # 重要地域：成员点与分区
        h.update(js(reg))
    return h.hexdigest()[:16]
