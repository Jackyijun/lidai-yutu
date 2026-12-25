# -*- coding: utf-8 -*-
"""元明形势图 · 数据构建（单仓第 1 段）。写法照宋元卷（eras/songyuan/src/build.py），归属点与 1279 年节点取宋元卷。

读 content/ 的史料与 geodata/ 的底图，写出 build/geo.json（底图、节点归属）和 build/data.json（条目与说明），
再由 src/assemble.py 汇编成本卷的 source.json。

流程：
  1. 归属点：宋元卷的 content/seeds.txt（共用，只存一份）+ 本卷补的点（content/seeds.txt）；名称沿革在宋元卷的
     基础上接着写（content/names.txt，1280 年以后的改名）
  2. 1279 年衔接节点的归属照宋元卷末节点（读它的 source.json：点 → 单位、所属政权、别名、治所、斜线），本卷只给
     补的点定 1279 年的归属，给本卷新加的单位定别名、治所（规则见下「1279 年衔接节点」一段）；以后各节点照
     content/snaps.txt 逐节点增改（写法同宋元卷）
  3. 整理底图（海岸、河湖、运河、山脉、荒漠、今国界）与点、线条目

疆域不在这里算：由统一疆域引擎按各节点的归属推算（单仓 core/engine/，结果在本卷的 engine.json），1279 年在宋元卷的
推算范围以内照搬宋元卷（global/junctions.toml）；颜色由单仓的 global/palette.toml 定。
"""
import json, math, re, sys
import shapely
from shapely.geometry import shape, box, LineString, Polygon
from shapely.ops import unary_union

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import config as C
sys.path.insert(0, str(C.CONTENT))
import units as UM
import items as IM

LON0, LON1, LAT0, LAT1 = C.EXTENT
BB = box(LON0 - 1, LAT0 - 1, LON1 + 1, LAT1 + 1)
EXT_BOX = box(LON0, LAT0, LON1, LAT1)

def enc_ring(coords):
    """坐标 ×100 取整后差分编码；前端 decode() 还原。"""
    out = []; px = py = 0
    for i, (x, y) in enumerate(coords):
        X, Y = int(round(x * 100)), int(round(y * 100))
        if i == 0: out += [X, Y]
        else:
            if X == px and Y == py: continue
            out += [X - px, Y - py]
        px, py = X, Y
    return out

def polys_of(g):
    if g is None or g.is_empty: return []
    if g.geom_type == "Polygon": return [g]
    if g.geom_type in ("MultiPolygon", "GeometryCollection"): return [p for x in g.geoms for p in polys_of(x)]
    return []
def lines_of(g):
    if g is None or g.is_empty: return []
    if g.geom_type == "LineString": return [g]
    if g.geom_type in ("MultiLineString", "GeometryCollection"): return [p for x in g.geoms for p in lines_of(x)]
    return []
def ne(name): return json.load(open(C.NE_DIR / f"{name}.geojson", encoding="utf8"))

# ======================================================================
# 1. 归属点（州府、城邑、区域辅助点）
# ======================================================================
def check_names(path, sid, names, a):
    """本卷补的点 N= 里的改名：年份递增，相邻两项不同名，除首项外不早于 ^ 加入年、早于 ~ 退出年"""
    ys = [y for y, _ in names]
    if any(p >= q for p, q in zip(ys, ys[1:])) or any(p[1] == q[1] for p, q in zip(names, names[1:])):
        raise SystemExit(f"{path.name} {sid}：N= 的年份要递增，相邻两项不能同名")
    if any((a[0] is not None and y < a[0]) or (a[1] is not None and y >= a[1]) for y in ys[1:]):
        raise SystemExit(f"{path.name} {sid}：N= 的改名年份要不早于 ^ 加入年、早于 ~ 退出年")


def read_seeds(path, songyuan=False):   # songyuan=True：读宋元卷的点，放过它的 V=
    """seeds.txt：ID 经度 纬度 今地 [类型] [N=年:名,…] [R=可达代价倍数] [V=年份] [^年份] [~年份]（写法同宋元卷；^ ~ 见本卷 seeds.txt「明代补的点」一节）。
    V=：本卷补的点从这一年起才在页面上显示（城未建、卫所未设以前的节点不画、不列沿革；仍照常参与分区），同宋元卷；
    读宋元卷的点时放过它的 V=（1279 年以前的起显年，本卷用不到）"""
    out = []
    for line in open(path, encoding="utf8"):
        line = line.strip()
        if not line or line.startswith("#"): continue
        t = line.split()
        sid, lo, la, mod = t[0], float(t[1]), float(t[2]), t[3]
        typ, names, reach, a, vis = "z", None, 1.0, [None, None], None
        for x in t[4:]:
            if x in ("c", "r", "z"): typ = x
            elif x[0] in "^~" and x[1:].isdigit(): a[x[0] == "~"] = int(x[1:])
            elif x.startswith("N="):
                names = []
                for part in x[2:].split(","):
                    y, n = part.split(":", 1); names.append([int(y), n])
            elif x.startswith("R="): reach = float(x[2:])
            elif x.startswith("V=") and songyuan: int(x[2:])   # 宋元卷的起显年（1279 年以前），本卷用不到
            elif x.startswith("V="):
                if vis is not None or not x[2:].isdigit(): raise SystemExit(f"{path.name} V= 写错或重复：{line}")
                vis = int(x[2:])
            else: raise SystemExit(f"{path.name} 无法识别的字段：{line}")
        assert LON0 < lo < LON1 and LAT0 < la < LAT1, ("归属点在全图范围外", sid)
        if vis is not None and not (typ != "r" and 1280 <= vis <= 1644 and (a[0] is None or vis > a[0]) and (a[1] is None or vis < a[1])):
            raise SystemExit(f"{path.name} {sid}：V= 只给显示的点用，年份在 1280—1644 之间、晚于 ^ 加入年、早于 ~ 退出年")
        if a != [None, None] and not (a[0] is None or a[1] is None or a[0] < a[1]):
            raise SystemExit(f"{path.name} {sid}：^ 加入年须早于 ~ 退出年")
        if names and not songyuan: check_names(path, sid, names, a)
        out.append(dict(id=sid, n=sid.split("·")[0], lon=lo, lat=la, mod=mod, t=typ, names=names, R=reach,
                        **({"a": a} if a != [None, None] else {}), **({"v": vis} if vis is not None else {})))
    return out


SHARED = read_seeds(C.SONGYUAN / "content" / "seeds.txt", songyuan=True)      # 宋元卷的点：共用，坐标、今地、1279 年以前的名称照它
OWN = read_seeds(C.CONTENT / "seeds.txt")                       # 本卷补的点
SEEDS = SHARED + OWN
for line in open(C.CONTENT / "names.txt", encoding="utf8"):     # 宋元卷的点 1280 年以后的改名，接在它原有的沿革后面
    line = line.strip()
    if not line or line.startswith("#"): continue
    sid, _, body = line.partition(" ")
    s = next((x for x in SHARED if x["id"] == sid), None)
    if s is None:
        raise SystemExit(f"names.txt 的 {sid} 不是宋元卷的点（本卷补的点把沿革直接写在 seeds.txt）")
    add = []
    for part in body.strip().removeprefix("N=").split(","):
        y, n = part.split(":", 1); add.append([int(y), n])
    old = s["names"] or [[0, s["n"]]]
    if not (add[0][0] >= 1280 and add[0][0] > old[-1][0] and all(a[0] < b[0] for a, b in zip(add, add[1:]))):
        raise SystemExit(f"names.txt 的 {sid}：只写 1280 年以后的改名，年份接在原有沿革之后、递增（1279 年的名称照宋元卷）")
    for a, b in zip([old[-1]] + add, add):
        if a[1] == b[1]:
            raise SystemExit(f"names.txt 的 {sid}：{b[0]} 年的名称与上一个相同（{b[1]}）")
    s["names"] = old + add
for s in OWN:
    if "v" in s and s["names"] and any(0 < y < s["v"] for y, _ in s["names"]):
        raise SystemExit(f"seeds.txt 的 {s['id']}：改名年份早于 V= 显示年")
SID = {s["id"]: i for i, s in enumerate(SEEDS)}
if len(SID) != len(SEEDS):
    dup = sorted({s["id"] for s in SEEDS if [x["id"] for x in SEEDS].count(s["id"]) > 1})
    raise SystemExit("本卷 content/seeds.txt 的点与宋元卷的点（或本卷的点之间）重名：" + "、".join(dup[:10]))
print("seeds", len(SEEDS), f"（宋元卷 {len(SHARED)}，本卷补 {len(OWN)}）")

# ======================================================================
# 2. 单位与时间节点（解析 snaps.txt）
# ======================================================================
UNITS = UM.U
UK = {u["k"]: i for i, u in enumerate(UNITS)}
assert len(UK) == len(UNITS), "units.py 中有重复的键"

# 1279 年衔接节点：与宋元卷共用，归属照宋元卷末节点（它的 source.json）。规则（下面几处检查都按这一条）：
#   · 宋元卷的点：归属、所属政权、别名、治所、斜线都照宋元卷，snaps.txt 的 @1279 不能动；
#   · 宋元卷单位表里的单位（不论 1279 年占不占点，如只当所属政权的「元」）：不能改别名、治所、所属政权；
#   · 本卷补的点（content/seeds.txt）：在 @1279 定归属；本卷新加的单位（满者伯夷、三佛齐等）可定别名、治所；
#   · 标题、概述照宋元卷（@1279 两栏写“=”），年号本卷自己写；
#   · 名称：宋元卷的点 1279 年的名称照宋元卷，names.txt 只写 1280 年以后的改名。
# 宋元卷 1279 年的所属政权与本卷 units.py 不同的单位（如格鲁吉亚属伊儿汗国）在这里钉住；本卷以后要改所属，在 snaps.txt 写「>政权」。
SY = json.load(open(C.SONGYUAN / "source.json", encoding="utf8"))
SY_LAST = SY["geo"]["snaps"][-1]
if SY_LAST["y"] != 1279:
    raise SystemExit(f"宋元卷末节点不是 1279 年（{SY_LAST['y']}）")
SYU = [u["k"] for u in SY["data"]["units"]]
SY_UNITS = set(SYU)
SYS = [x["id"] for x in SY["data"]["seeds"]]
OWN_IDS = {x["id"] for x in OWN}
if SYS != [s["id"] for s in SHARED] or any(abs(a["lon"] - b["lon"]) > 1e-6 or abs(a["lat"] - b["lat"]) > 1e-6
                                           for a, b in zip(SY["data"]["seeds"], SHARED)):
    raise SystemExit("宋元卷的 source.json 与 eras/songyuan/content/seeds.txt 对不上（宋元卷改了归属点还没重建）：先 python run.py songyuan")
missing_u = sorted(({SYU[u] for u in SY_LAST["own"] if u >= 0} | {SYU[int(p)] for p in SY_LAST["pol"].values()}) - set(UK))
if missing_u:
    raise SystemExit("宋元卷 1279 年的单位本卷 units.py 里没有：" + "、".join(missing_u))
SY_STATE = dict(own={SYS[i]: (SYU[u] if u >= 0 else None) for i, u in enumerate(SY_LAST["own"])},
                lab={SYU[int(k)]: v for k, v in SY_LAST["lab"].items()},
                pol={SYU[int(k)]: SYU[int(v)] for k, v in SY_LAST["pol"].items()},
                seat={SYU[int(k)]: SYS[v] for k, v in SY_LAST["seat"].items()},
                hatch={SYU[i] for i in SY_LAST["h"]})

def skey(sn): return f"{sn['y']}.{sn['m']}" if sn.get("m") else str(sn["y"])   # 节点的键：年末节点为年份，按月的节点为「年份.月」
def tkey(sn): return (sn["y"], sn.get("m", 12))
SNAPS = []
state = dict(own=dict(SY_STATE["own"]), lab=dict(SY_STATE["lab"]),
             pol={u: p for u, p in SY_STATE["pol"].items() if p != UNITS[UK[u]]["pol"]},   # 只钉与本卷 units.py 不同的
             seat=dict(SY_STATE["seat"]), hatch=set(SY_STATE["hatch"]))
cur = None; history = {}; start = None
def snapshot(): return dict(own=dict(state["own"]), lab=dict(state["lab"]), pol=dict(state["pol"]), seat=dict(state["seat"]), hatch=set(state["hatch"]))

for ln, raw in enumerate(open(C.CONTENT / "snaps.txt", encoding="utf8"), 1):
    line = raw.rstrip("\n")
    if not line.strip() or line.lstrip().startswith("#"): continue
    if line.startswith("@"):
        if cur: history[skey(cur)] = snapshot(); SNAPS.append(dict(cur, st=history[skey(cur)]))
        parts = [p.strip() for p in line[1:].split("|")]
        assert len(parts) == 4, ("节点行应有 4 段：年份 | 年号 | 标题 | 概述", ln)
        y, _, mo = parts[0].partition(".")          # 按月的节点写「年份.月」（1644.3 = 1644 年三月，画该月末的形势）
        cur = dict(y=int(y), era=parts[1], t=parts[2], d=parts[3], **({"m": int(mo)} if mo else {}))
        if mo and not 1 <= cur["m"] <= 11:
            raise SystemExit(f"snaps.txt 第 {ln} 行：按月的节点写 1 至 11 月（年末节点不写月）")
        if cur["y"] == 1279 and not parts[2] == parts[3] == "=":
            raise SystemExit(f"snaps.txt 第 {ln} 行：1279 年节点的标题、概述照宋元卷，两栏写“=”")
        if cur["y"] != 1279 and "=" in (parts[2], parts[3]):
            raise SystemExit(f"snaps.txt 第 {ln} 行：只有 1279 年衔接节点的标题、概述写“=”")
        assert not SNAPS or tkey(cur) > tkey(SNAPS[-1]), ("节点年份须递增", parts[0])
        start = dict(own=dict(state["own"]))
        continue
    head, _, body = line.partition(":")
    head = head.strip(); toks = body.split()
    if cur["y"] == 1279 and (head in ("割据", "藩属", "+藩属", "-藩属") or any(t not in OWN_IDS for t in toks)):
        raise SystemExit(f"snaps.txt 第 {ln} 行：1279 年节点照宋元卷，只能给本卷补的点定归属")
    if head in ("割据", "藩属"):            # 整行替换：本节点起这些单位加斜线
        state["hatch"] = set(toks)
        for k in toks: assert k in UK, ("斜线行里的单位不存在", k, ln)
        continue
    if head in ("+藩属", "-藩属"):          # 增减
        for k in toks:
            assert k in UK, ("斜线行里的单位不存在", k, ln)
            (state["hatch"].add if head[0] == "+" else state["hatch"].discard)(k)
        continue
    if head == "·":
        for tk in toks:
            assert tk in SID, ("未知归属点", tk, cur["y"], ln); state["own"][tk] = None
        continue
    m = re.match(r"^([^\[\]{}>]+)(?:\[([^\]]*)\])?(?:\{([^}]*)\})?(?:>(.+))?$", head)
    assert m, ("无法解析的行", ln, head)
    uk, lab, seat, pol = m.group(1).strip(), m.group(2), m.group(3), m.group(4)
    assert uk in UK, ("units.py 里没有这个单位", uk, cur["y"], ln)
    if cur["y"] == 1279 and uk in SY_UNITS and (lab, seat, pol) != (None, None, None):
        raise SystemExit(f"snaps.txt 第 {ln} 行：1279 年节点照宋元卷，宋元卷单位表里的单位不能改别名、治所、所属政权")
    if lab is not None:
        if lab == "": state["lab"].pop(uk, None)
        else: state["lab"][uk] = lab
    if seat is not None:
        if seat == "": state["seat"].pop(uk, None)
        else:
            assert seat in SID, ("治所不在 seeds.txt", seat, ln); state["seat"][uk] = seat
    if pol is not None:
        assert pol.strip() in UK, ("所属政权不存在", pol, ln); state["pol"][uk] = pol.strip()
    for tk in toks:
        if tk.startswith("@"):
            ref = tk[1:]
            if "@" in ref:   # @单位@年份：取该年节点结束时该单位的点（按月的节点写 @单位@1644.3）
                rk, ry = ref.split("@"); src = history[ry]["own"]
            else:
                rk = ref; src = start["own"]
            assert rk in UK, ("引用的单位不存在", rk, ln)
            lst = [s for s, u in src.items() if u == rk]
            if not lst: print("  WARN 空引用", tk, "in", cur["y"])
            for s in lst: state["own"][s] = uk
        else:
            assert tk in SID, ("未知归属点", tk, cur["y"], uk, ln); state["own"][tk] = uk
history[skey(cur)] = snapshot()
SNAPS.append(dict(cur, st=history[skey(cur)]))
print("snaps", len(SNAPS), [skey(s) for s in SNAPS])
def live(s, sn):                 # 这一节点参与分区的点：^ 加入年以后、~ 退出年以前（节点画年末，年份等于 ^ 年的节点已参与）
    a = s.get("a", [None, None]); y = sn["y"]
    return (a[0] is None or y >= a[0]) and (a[1] is None or y < a[1])
for sn in SNAPS:
    missing = [s["id"] for s in SEEDS if live(s, sn) and s["id"] not in sn["st"]["own"]]
    if missing: print("  未分配 at", skey(sn), missing[:30], "…" if len(missing) > 30 else "")
    early = [s["id"] for s in SEEDS if "a" in s and s["a"][0] is not None and sn["y"] < s["a"][0] and sn["st"]["own"].get(s["id"]) is not None]
    if early: raise SystemExit(f"{skey(sn)} 年节点给还没加入分区的点（^ 加入年以前）定了归属：" + "、".join(early[:20]))

def pol_of(st, uk): return st["pol"].get(uk, UNITS[UK[uk]]["pol"])

# ======================================================================
# 3. 各节点的归属（疆域由统一引擎按这些归属推算，见单仓 core/engine/）
# ======================================================================
OUTSN = []
for sn in SNAPS:
    st = sn["st"]
    own_seed = [-1] * len(SEEDS)
    for sid, uk in st["own"].items():       # ~ 退出年以后的点不再有归属（本卷 [engine] 没开 align_retired，页面仍画这个点）
        if uk is not None and live(SEEDS[SID[sid]], sn): own_seed[SID[sid]] = UK[uk]
    present = sorted({u for u in own_seed if u >= 0})
    polmap = {u: UK[pol_of(st, UNITS[u]["k"])] for u in present}
    if sn["y"] == 1279:                      # 衔接节点的标题、概述照宋元卷（年号本卷按元写，括注宋祥兴）
        sn = dict(sn, t=SY_LAST["t"], d=SY_LAST["d"])
    m_era = re.fullmatch(r"([^（）]+)(?:（([^（）]+)）)?", sn["era"])   # 末尾括注的并行年号另存 era2：刻度下只写本朝年号，说明栏、悬停提示照全
    if not m_era:
        sys.exit(f"snaps.txt {sn['y']} 的年号「{sn['era']}」：括注只能有一个、写在末尾")
    era, era2 = m_era.group(1), m_era.group(2) or ""
    OUTSN.append(dict(y=sn["y"], **({"m": sn["m"]} if sn.get("m") else {}), era=era, **({"era2": era2} if era2 else {}), t=sn["t"], d=sn["d"],
             own=own_seed,
             pol={str(u): p for u, p in polmap.items()},
             lab={str(UK[k]): v for k, v in sorted(st["lab"].items()) if UK[k] in polmap or UK[k] in polmap.values()},
             seat={str(UK[k]): SID[v] for k, v in sorted(st["seat"].items()) if UK[k] in polmap},
             h=sorted(UK[k] for k in st["hatch"] if UK[k] in polmap)))
    early_seat = [f"{k}{{{v}}}" for k, v in st["seat"].items() if UK[k] in polmap and SEEDS[SID[v]].get("v", 0) > sn["y"]]
    if early_seat:
        sys.exit(f"snaps.txt {skey(sn)}：治所落在还没显示的点上（V=）：{'、'.join(early_seat)}")
    print("snap", skey(sn), "units", len(present), "polities", len(set(polmap.values())), flush=True)

# 湖泊的取舍（底图用）、Natural Earth 地理区里的荒漠
SKIP_LAKES = {"South Aral Sea", "North Aral Sea"} | set(getattr(IM, "SKIP_LAKES_EXTRA", ()))   # 今日已萎缩的咸海改用历史湖岸；近代形成的湖不画
KEEP_RESERVOIR = {"Lake Zaysan"}
DESERTPOLY = {}
for f in ne("ne_10m_geography_regions_polys")["features"]:
    p = f["properties"]
    if not f["geometry"]: continue
    g = shape(f["geometry"])
    if not g.intersects(BB): continue
    if p.get("FEATURECLA") == "Desert": DESERTPOLY[p.get("NAME")] = g

# ======================================================================
# 4. 底图要素与条目
# ======================================================================
# 底图（陆地、河湖、今国界）画到 BASE_EXTENT，比疆域范围 EXTENT 大得多
BLON0, BLON1, BLAT0, BLAT1 = C.BASE_EXTENT
BASEBOX = box(BLON0, BLAT0, BLON1, BLAT1)
_lb = []
for nm in ("ne_10m_land", "ne_10m_minor_islands"):
    for f in ne(nm)["features"]:
        if not f["geometry"]: continue
        g = shape(f["geometry"])
        if g.intersects(BASEBOX): _lb += polys_of(g.intersection(BASEBOX))
landB = unary_union(_lb)
LAND_OUT = []
for p in polys_of(landB):
    p = p.simplify(C.SIMPLIFY_LAND)
    if p.is_empty or p.area < C.LAND_MIN_AREA: continue
    for q in polys_of(p):
        rings = [enc_ring(list(q.exterior.coords))] + [enc_ring(list(h.coords)) for h in q.interiors if Polygon(h).area > C.LAND_HOLE_MIN_AREA]
        LAND_OUT.append(rings)
print("land polys", len(LAND_OUT))

# 今国界：由中国视角版国界多边形求相邻边（海岸线不画）
CTRY = [shape(f["geometry"]) for f in ne("ne_10m_admin_0_countries_chn")["features"] if f["geometry"]]
CTRY = [g.intersection(BASEBOX) for g in CTRY if g.intersects(BASEBOX)]
coastbuf = landB.boundary.buffer(0.03)
BORDER = []
_bl = unary_union([g.boundary for g in CTRY]).difference(coastbuf).intersection(BASEBOX)
for ls in lines_of(shapely.line_merge(_bl) if not _bl.is_empty else _bl):
    ls = ls.simplify(C.SIMPLIFY_BORDER)
    if ls.length > 0.08: BORDER.append(enc_ring(list(ls.coords)))
print("border lines", len(BORDER))

PROV = json.load(open(C.PROV_JSON, encoding="utf8"))

ITEMS = []
def add_item(d): d["i"] = len(ITEMS); ITEMS.append(d); return d["i"]

# 河流：Natural Earth 河道 + 手绘古河道，按古名合并为条目
# 河道取底图范围
NE_RV_OUT = []
for f in ne("ne_10m_rivers_lake_centerlines")["features"]:
    g = f["geometry"]
    if not g: continue
    gg = shape(g)
    if not gg.intersects(BASEBOX): continue
    p = f["properties"]
    for ls in lines_of(gg.intersection(BASEBOX)):
        NE_RV_OUT.append((p.get("name"), p.get("scalerank"), ls))
RIVERS = []
river_item = {}
# 同一古名的河分几段时，条目的今名与说明取 NE_RIVERS 里写在最前的那一段（而不是底图里先遇到的那段，那常是上游或支流）
RIVER_PRIMARY = {}
for _k, _v in IM.NE_RIVERS.items(): RIVER_PRIMARY.setdefault(_v[0], _v)
def river_key(n, xs, ys):
    return IM.river_alias(n, xs, ys) if hasattr(IM, "river_alias") else n
for n, sr, ls in NE_RV_OUT:
    pts = list(ls.simplify(C.SIMPLIFY_RIVER).coords)
    if len(pts) < 2: continue
    xs = [x for x, y in pts]; ys = [y for x, y in pts]
    name = river_key(n, xs, ys)
    if name is False: continue                       # 别名函数可以把今河道整段剔除
    info = IM.NE_RIVERS.get(name)
    kind = "faint"
    if sr is not None and sr <= 6: kind = "minor"
    if info: kind = "major" if info[3] else "minor"
    if name in IM.MODERN_SPLIT:                       # 今河道与古河道分叉处：一侧照画，一侧改虚线
        cut = IM.MODERN_SPLIT[name]
        keep = [(x, y) for x, y in pts if cut(x, y)]
        mod_ = [(x, y) for x, y in pts if not cut(x, y)]
        if len(keep) > 1: RIVERS.append(dict(k=kind, p=enc_ring(keep), nm=info[0] if info else None, info=info))
        if len(mod_) > 1: RIVERS.append(dict(k="modern", p=enc_ring(mod_), nm=None))
        continue
    if sr is not None and sr > C.RIVER_MAX_SCALERANK and not info: continue
    RIVERS.append(dict(k=kind, p=enc_ring(pts), nm=(info[0] if info else None), info=info))
for mr in IM.MANUAL_RIVERS:
    RIVERS.append(dict(k="major" if mr["major"] else "minor", p=enc_ring(mr["pts"]), nm=mr["nm"],
                       info=(mr["nm"], mr["mod"], mr["note"], mr["major"]), y0=mr.get("y0"), y1=mr.get("y1"), key=mr.get("key", mr["nm"])))
for r in RIVERS:
    if not r.get("nm"): r["it"] = None; continue
    info = r["info"]; key = r.get("key") or r["nm"]
    if key not in river_item:
        if "key" not in r: info = RIVER_PRIMARY.get(key, info)   # 手绘的河（有 key）照自己写的
        ov = IM.RIVER_ITEM_OVERRIDE.get(key, {})
        river_item[key] = add_item(dict(c="river", sub="river", old=ov.get("old", info[0]), mod=ov.get("mod", info[1]),
                                        note=ov.get("note", info[2]), major=bool(info[3])))
    r["it"] = river_item[key]
seglen = {}
for r in RIVERS:
    if r.get("it") is None: continue
    x = y = 0; pts = []
    for i in range(0, len(r["p"]), 2): x += r["p"][i]; y += r["p"][i + 1]; pts.append((x / 100, y / 100))
    if len(pts) < 2: continue
    L = LineString(pts).length
    if L > seglen.get(r["it"], (0, None))[0]:
        mid = LineString(pts).interpolate(0.5, normalized=True)
        seglen[r["it"]] = (L, [round(mid.x, 3), round(mid.y, 3)])
for it, (L, a) in seglen.items(): ITEMS[it]["anc"] = a
RIV_OUT = []
for r in RIVERS:
    d = dict(k=r["k"], p=r["p"])
    if r.get("it") is not None: d["it"] = r["it"]
    if r.get("y0") is not None: d["y0"] = r["y0"]
    if r.get("y1") is not None: d["y1"] = r["y1"]
    RIV_OUT.append(d)
print("rivers", len(RIV_OUT), "named", len(river_item))

LAKEG_OUT = []
for f in ne("ne_10m_lakes")["features"]:
    if not f["geometry"]: continue
    p = f["properties"]; nm = p.get("name")
    if nm in SKIP_LAKES: continue
    if p.get("featurecla") == "Reservoir" and nm not in KEEP_RESERVOIR: continue
    g = shape(f["geometry"])
    if g.intersects(BASEBOX): LAKEG_OUT.append((nm, g.intersection(BASEBOX)))
for f in ne("ne_10m_lakes_historic")["features"]:
    if not f["geometry"]: continue
    nm = f["properties"].get("name")
    if nm in ("Lop Nur", "Aral Sea"):
        g = shape(f["geometry"])
        if g.intersects(BASEBOX): LAKEG_OUT.append((nm, g.intersection(BASEBOX)))
LAKES = []
for n, g in LAKEG_OUT:
    info = IM.NE_LAKES.get(n)
    if not info and g.area < 0.03: continue
    for p in polys_of(g.simplify(C.SIMPLIFY_LAKE)):
        if p.area < 0.004: continue
        it = None
        if info:
            ex = [x for x in ITEMS if x["c"] == "river" and x.get("sub") == "lake" and x["old"] == info[0] and x["mod"] == info[1]]
            if ex: it = ex[0]["i"]
            else:
                c = p.representative_point()
                it = add_item(dict(c="river", sub="lake", old=info[0], mod=info[1], note=info[2], anc=[round(c.x, 2), round(c.y, 2)]))
        LAKES.append(dict(r=enc_ring(list(p.exterior.coords)), **({"it": it} if it is not None else {})))
for nm, mod, lo, la, rx, ry, note in IM.MARSHES:
    add_item(dict(c="river", sub="marsh", old=nm, mod=mod, note=note, lon=lo, lat=la, rx=rx, ry=ry, anc=[lo, la]))
CAN = []
for cn in IM.CANALS:                # （古名, 今名, 坐标, 说明[, 开凿年份]）：写了开凿年份的，此前的节点不画
    if not (len(cn) in (4, 5) and (len(cn) == 4 or isinstance(cn[4], int))):
        raise SystemExit(f"运河条目写法是（古名, 今名, 坐标, 说明[, 开凿年份（整数）]）：{cn[0]}")
    nm, mod, pts, note = cn[:4]
    it = add_item(dict(c="canal", old=nm, mod=mod, note=note, anc=list(LineString(pts).interpolate(0.5, normalized=True).coords[0]),
                       **({"y0": cn[4]} if len(cn) > 4 else {})))
    CAN.append(dict(p=enc_ring(pts), it=it))
for nm, mod, pts, note, major in IM.RANGES:
    a = LineString(pts).interpolate(0.5, normalized=True)
    add_item(dict(c="range", old=nm, mod=mod, note=note, geo=pts, anc=[round(a.x, 3), round(a.y, 3)], major=bool(major)))
DES = []
for nm, mod, nename, note in IM.DESERTS:
    if isinstance(nename, tuple):     # 范围手绘：这里只出条目与注记点，几何由单仓 core/v1/overlay.py 换进（geodata/derived/sands.json）
        add_item(dict(c="desert", old=nm, mod=mod, note=note, anc=list(nename)))
        continue
    g = DESERTPOLY.get(nename)
    if g is None: print("  没找到荒漠", nename); continue
    g = g.intersection(EXT_BOX)
    c = g.representative_point()
    it = add_item(dict(c="desert", old=nm, mod=mod, note=note, anc=[round(c.x, 2), round(c.y, 2)]))
    for p in polys_of(g.simplify(0.05)):
        DES.append(dict(r=enc_ring(list(p.exterior.coords)), it=it))

for nm, mod, lo, la, st, yrs, note, at in IM.CAPITALS:
    assert st in UK, ("都城所属政权不存在", st)
    if at: assert at in SID, ("都城关联的归属点不存在", at)
    if at and "v" in SEEDS[SID[at]]:
        assert all(a >= SEEDS[SID[at]]["v"] for a, _ in yrs if isinstance(a, (int, float))), ("都城为都之年早于所在点的显示年", nm, at)
    # 页面按年 + 月计时（[web] time = "ym"）：年末节点的时间是「次年初」，年段 [起, 止) 的整数年按年末节点的口径换成
    # 起 + 0.999、止 + 0.999（起年年末起为都、止年年末起不为都，与按年的卷相同）；1644 年前后写小数年的照原样
    yrs = [[v + 0.999 if isinstance(v, int) else v for v in ab] for ab in yrs]
    assert all(a < b for a, b in yrs), ("都城年段换算后起不早于止（整数起年配同年的小数止年？）", nm, yrs)
    add_item(dict(c="capital", old=nm, mod=mod, lon=lo, lat=la, st=UK[st], yrs=yrs, note=note, at=SID.get(at) if at else None))
BATTLE_MONTH, EVENT_MONTH = getattr(IM, "BATTLE_MONTH", {}), getattr(IM, "EVENT_MONTH", {})   # 按月的节点前后的条目写月份
for tab, rows in (("BATTLE_MONTH", IM.BATTLES), ("EVENT_MONTH", IM.EVENTS), ("EVENT_END", IM.EVENTS)):
    bad = set(getattr(IM, tab, {})) - {r[0] for r in rows}
    assert not bad, (f"items.py 的 {tab} 里有不存在的条目", sorted(bad))
for nm, mod, lo, la, y, yt, sides, cmd, note in IM.BATTLES:
    add_item(dict(c="battle", old=nm, mod=mod, lon=lo, lat=la, y=y, yt=yt, sides=sides, cmd=cmd, note=note,
                  **({"m": BATTLE_MONTH[nm]} if nm in BATTLE_MONTH else {})))
# 长城（明长城按镇分段）：线状条目，c = road、sub = wall，y 为始筑年份（此前的节点不画），yt 是年表、说明框里的年份；
# geo 可以是多段，注记锚点取最长的一段的中点
for nm, mod, geo, note, y, yt in getattr(IM, "WALLS", []):
    segs = geo if isinstance(geo[0][0], list) else [geo]
    a = LineString(max(segs, key=lambda s: LineString(s).length)).interpolate(0.5, normalized=True)
    add_item(dict(c="road", sub="wall", old=nm, mod=mod, note=note, geo=geo, anc=[round(a.x, 3), round(a.y, 3)], major=True, y=y, yt=yt))
for nm, mod, lo, la, note in IM.PASSES:
    add_item(dict(c="pass", old=nm, mod=mod, lon=lo, lat=la, note=note))
EVENT_END = getattr(IM, "EVENT_END", {})
EVENT_LAST = getattr(IM, "EVENT_LAST", set())   # 存续的东西（各卷事件审查）：起建那一期以后画空心三角，须写止年
assert EVENT_LAST <= set(EVENT_END), ("EVENT_LAST 里的条目要在 EVENT_END 写止年", sorted(EVENT_LAST - set(EVENT_END)))
assert not (set(EVENT_END) - {r[0] for r in IM.EVENTS}), ("EVENT_END 有 EVENTS 里没有的条目", sorted(set(EVENT_END) - {r[0] for r in IM.EVENTS}))
_bad = [r[0] for r in IM.EVENTS if r[0] in EVENT_END and (EVENT_END[r[0]] < r[4] or r[0] in EVENT_LAST and EVENT_END[r[0]] == r[4])]
assert not _bad, ("EVENT_END 的止年早于起年，或存续的东西止年不晚于起年", _bad)
for nm, mod, lo, la, y, yt, note in IM.EVENTS:
    d = dict(c="event", old=nm, mod=mod, lon=lo, lat=la, y=y, yt=yt, note=note)
    if nm in EVENT_MONTH: d["m"] = EVENT_MONTH[nm]
    if nm in EVENT_END: d["y1"] = EVENT_END[nm]
    if nm in EVENT_LAST: d["last"] = 1; d["m1"] = 12   # 存续的东西止年整年都算（与按年的卷一致）
    add_item(d)
for nm, lo, la, y0, y1, note in IM.PEOPLES:
    add_item(dict(c="people", old=nm, mod="", lon=lo, lat=la, y0=y0, y1=y1, note=note))
for it in ITEMS:
    if "lon" in it: assert LON0 <= it["lon"] <= LON1 and LAT0 <= it["lat"] <= LAT1, ("条目在全图范围外", it["old"])

# 行军路线：每条一组 [经, 纬, 到达年, 地名]，前端拿各点的到达时间与节点时间比，画出已走过的一段。页面按年 + 月计时，
# 年末节点的时间是「次年初」：整数到达年写进 GEO 时换成年中（年 + 0.5），各点归哪个节点与按年的卷相同
ROUTES = []
for R in getattr(IM, "ROUTES", []):
    pts = [list(p) for p in R["pts"]]
    a, b = pts[0][2], pts[-1][2]
    if isinstance(a, int) and isinstance(b, int):
        tm = dict(y=a, y1=b)
    else:                                  # 按月的节点附近，到达时间写小数年 y + (月 - 0.5) / 12；条目改记年 + 月，年份栏照 yt
        assert isinstance(a, float) and isinstance(b, float) and "yt" in R, ("路线首末点要同为小数年，并写 yt", R["name"])
        ym = lambda f: (math.floor(f), min(12, int((f - math.floor(f)) * 12) + 1))
        (ya, ma), (yb, mb) = ym(a), ym(b)
        tm = dict(y=ya, m=ma, y1=yb, m1=mb)
    it = add_item(dict(c="route", old=R["name"], mod=R["mod"], note=R["note"], **tm,
                       yt=R.get("yt", f"{a}—{b}"), anc=pts[len(pts) // 2][:2]))
    for p in pts:
        if isinstance(p[2], int):
            p[2] = p[2] + 0.5
    ROUTES.append(dict(it=it, pts=pts))

# 重要地域（燕云十六州）：m 是成员点（含 extra），各分区的 m 与 line（画不画分界线）。范围线、分界线与注记由统一引擎
# 按分区描（单仓 core/engine/，结果在本卷 engine.json 的 regions），不在这里算
REG_OUT = []
for R in getattr(IM, "REGIONS", []):
    ids = lambda names: [SID[n] for n in names]
    for n in R["members"] + R.get("extra", []): assert n in SID, ("地域成员不在 seeds.txt", n)
    groups = [dict(n=g["name"], y0=g.get("y0", R["y0"]), m=ids(g["members"] + g.get("extra", [])),
                   **({"line": True} if g.get("line") else {})) for g in R.get("groups", [])]
    it = add_item(dict(c="region", old=R["name"], mod=R["mod"], note=R["note"], tag=R.get("tag", ""), y0=R["y0"], y1=R.get("y1", 9999),
                       members=ids(R["members"])))
    REG_OUT.append(dict(it=it, y0=R["y0"], y1=R.get("y1", 9999), groups=groups, m=ids(R["members"] + R.get("extra", []))))
print("regions", [(ITEMS[r["it"]]["old"], [g["n"] for g in r["groups"]]) for r in REG_OUT])

# ======================================================================
# 输出
# ======================================================================
SEAS = [[n, lo, la, lv] for n, lo, la, lv in getattr(IM, "SEAS", [])]
GEO = dict(land=LAND_OUT, prov=PROV, border=BORDER, rivers=RIV_OUT, lakes=LAKES, canals=CAN, deserts=DES,
           snaps=OUTSN, regions=REG_OUT, routes=ROUTES, seas=SEAS, ext=[LON0, LON1, LAT0, LAT1], base=list(C.BASE_EXTENT), proj=list(C.PROJ))
UOUT = [dict(k=u["k"], n=u["n"], kind=u["kind"], note=u["note"]) for i, u in enumerate(UNITS)]
SOUT = [dict(id=s["id"], n=s["n"], mod=s["mod"], lon=s["lon"], lat=s["lat"], t=s["t"], **({"nm": s["names"]} if s["names"] else {}),
             **({"a": s["a"]} if "a" in s else {}), **({"v": s["v"]} if "v" in s else {})) for s in SEEDS]
DATA = dict(units=UOUT, seeds=SOUT, items=ITEMS)
C.BUILD.mkdir(exist_ok=True)
json.dump(GEO, open(C.BUILD / "geo.json", "w", encoding="utf8"), ensure_ascii=False, separators=(",", ":"))
json.dump(DATA, open(C.BUILD / "data.json", "w", encoding="utf8"), ensure_ascii=False, separators=(",", ":"))
print("geo.json", (C.BUILD / "geo.json").stat().st_size // 1024, "KB; data.json", (C.BUILD / "data.json").stat().st_size // 1024, "KB")
