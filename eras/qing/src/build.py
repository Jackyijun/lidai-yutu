# -*- coding: utf-8 -*-
"""清代形势图 · 数据构建（单仓第 1 段）。写法照元明卷（eras/yuanming/src/build.py），归属点与 1644 年节点取元明卷。

读 content/ 的史料与 geodata/ 的底图，写出 build/geo.json（底图、节点归属）和 build/data.json（条目与说明），
再由 src/assemble.py 汇编成本卷的 source.json。

流程：
  1. 归属点：明清共用元明卷的点（它读宋元卷的 content/seeds.txt，加它自己的 content/seeds.txt 与 names.txt，都只存一份），
     只取本卷推算范围以内的（欧洲、北非的不要）；本卷补的点（西伯利亚东北、堪察加等）写在 content/seeds.txt，
     共用的点 1645 年以后的改名写在 content/names.txt
  2. 1644 年衔接节点的归属照元明卷末节点（读它的 source.json：点 → 单位、所属政权、别名、治所、斜线），本卷只给
     补的点定 1644 年的归属，给本卷新加的单位定别名、治所（规则见下「1644 年衔接节点」一段）；以后各节点照
     content/snaps.txt 逐节点增改（写法同元明卷）
  3. 1842 年起（第 4 批）改用民国卷的点：content/late.txt 写同一处接着用本卷的点（=）、重名改键（>）、显示年、清代名称（N=）、
     本卷原有点照旧用到某年（+ ~年）；其余本卷原有的点 1842 年起退出分区（页面 [web] seed_end 不再画）。1910 年 8 月节点与
     民国卷首节点共用、以民国卷为准（各点所属政权在这里核对）；引擎在 era.toml 的 [[engine.pass]] 里 1842 年起另算一遍
  4. 整理底图（海岸、河湖、运河、山脉、荒漠、今国界）与点、线条目；租界、铁路 1910 年 12 月以前的照搬民国卷（content/items/*.py），
     本卷补的写在 content/items.py 的 CONCS、RAILS

疆域不在这里算：由统一疆域引擎按各节点的归属推算（单仓 core/engine/，结果在本卷的 engine.json）；1644 年以本卷为准，
元明卷在本卷的推算范围以内照搬（global/junctions.toml）；颜色由单仓的 global/palette.toml 定。
"""
import json, math, re, sys
import shapely
from shapely.geometry import shape, box, LineString, Polygon, Point
from shapely.ops import unary_union

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import config as C
sys.path.insert(0, str(C.CONTENT))
import units as UM
import items as IM

LON0, LON1, LAT0, LAT1 = C.EXTENT
BB = box(LON0 - 1, LAT0 - 1, LON1 + 1, LAT1 + 1)
EXT_BOX = box(LON0, LAT0, LON1, LAT1)
REGION = EXT_BOX.difference(unary_union([Polygon(p) for p in C.EXCLUDE])) if C.EXCLUDE else EXT_BOX   # 推算范围（扣去欧洲、非洲）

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


def parse_follow(x, where):
    """随=点 或 随=点,年:点,…：归属跟着哪个点走，中途改属的接写「年:点」（1646—1910 年）。返回 [(起用年, 点), …]"""
    q = [y.split(":", 1) if ":" in y else ["0", y] for y in x[2:].split(",")]
    if (not all(y.isdigit() and k for y, k in q) or [int(y) for y, _ in q] != sorted({int(y) for y, _ in q}) or q[0][0] != "0"
            or not all(1645 < int(y) <= 1910 for y, _ in q[1:])):
        raise SystemExit(f"随= 写错（写「随=点」或「随=点,年:点」，年份在 1646—1910 之间、递增）：{where}")
    return [(int(y), k) for y, k in q]


def read_seeds(path, own=True):   # own=False：读宋元卷、元明卷的点，放过它们的 V=（起显年）
    """seeds.txt：ID 经度 纬度 今地 [类型] [N=年:名,…] [R=可达代价倍数] [V=年份] [随=点[,年:点,…]] [^年份] [~年份]（写法同宋元卷、元明卷，另加 随=）。
    随=：本卷补的点归属跟着另一点走（府城在谁手里属县就归谁，不必在 snaps.txt 里逐节点写），中途改属的接写「年:点」。
    V=：本卷补的点从这一年起才在页面上显示（城未建以前的节点不画、不列沿革；仍照常参与分区），写法同元明卷。
    own：本卷的点须在推算范围以内；共用的点（宋元卷、元明卷的）不查，读完再按推算范围取舍"""
    out = []
    for line in open(path, encoding="utf8"):
        line = line.strip()
        if not line or line.startswith("#"): continue
        t = line.split()
        sid, lo, la, mod = t[0], float(t[1]), float(t[2]), t[3]
        typ, names, reach, a, vis, follow = "z", None, 1.0, [None, None], None, None
        for x in t[4:]:
            if x in ("c", "r", "z"): typ = x
            elif x[0] in "^~" and x[1:].isdigit(): a[x[0] == "~"] = int(x[1:])
            elif x.startswith("N="):
                names = []
                for part in x[2:].split(","):
                    y, n = part.split(":", 1); names.append([int(y), n])
            elif x.startswith("R="): reach = float(x[2:])
            elif x.startswith("V=") and not own: int(x[2:])   # 宋元卷、元明卷的起显年（1644 年以前），本卷用不到
            elif x.startswith("V="):
                if vis is not None or not x[2:].isdigit(): raise SystemExit(f"{path.name} V= 写错或重复：{line}")
                vis = int(x[2:])
            elif x.startswith("随=") and own and follow is None: follow = parse_follow(x, f"{path.name}：{line}")
            else: raise SystemExit(f"{path.name} 无法识别的字段：{line}")
        if own and not REGION.contains(Point(lo, la)):
            raise SystemExit(f"{path.name} {sid}：归属点在推算范围外")
        if a != [None, None] and not (a[0] is None or a[1] is None or a[0] < a[1]):
            raise SystemExit(f"{path.name} {sid}：^ 加入年须早于 ~ 退出年")
        if vis is not None:
            if not (typ != "r" and 1645 < vis <= 1910 and (a[0] is None or vis > a[0]) and (a[1] is None or vis < a[1])):
                raise SystemExit(f"{path.name} {sid}：V= 只给显示的点用，年份在 1646—1910 之间、晚于 ^ 加入年、早于 ~ 退出年")
            if names and any(0 < y < vis for y, _ in names):
                raise SystemExit(f"{path.name} {sid}：改名年份早于 V= 显示年")
        if own and names: check_names(path, sid, names, a)
        out.append(dict(id=sid, n=sid.split("·")[0], lon=lo, lat=la, mod=mod, t=typ, names=names, R=reach,
                        **({"a": a} if a != [None, None] else {}), **({"v": vis} if vis is not None else {}),
                        **({"follow": follow} if follow else {})))
    return out


J0 = 1644                          # 与元明卷共用的衔接节点


def add_names(pts, path, y0, who):
    """names.txt：共用点接着写的改名「点 N=年:名,…」（只写 y0 年以后的，接在原有沿革之后、递增）；
    本卷的 names.txt 还可以写「点 随=点[,年:点,…]」：1645 年起归属跟着另一点走（写法同 seeds.txt 的 随=）"""
    by = {x["id"]: x for x in pts}
    for line in open(path, encoding="utf8"):
        line = line.strip()
        if not line or line.startswith("#"): continue
        sid, _, body = line.partition(" ")
        s = by.get(sid)
        if s is None:
            raise SystemExit(f"{path} 的 {sid} 不是{who}的点（本卷补的点把沿革直接写在 seeds.txt）")
        if len(body.split()) != 1: raise SystemExit(f"{path} 的 {sid}：一行只写一样（N= 或 随=，不带空格；两样都要的写两行）")
        if body.strip().startswith("随=") and y0 == J0 + 1:
            if s.get("follow"): raise SystemExit(f"{path} 的 {sid}：随= 写了两行")
            s["follow"] = parse_follow(body.strip(), f"{path} 的 {sid}"); continue
        add = []
        for part in body.strip().removeprefix("N=").split(","):
            y, n = part.split(":", 1); add.append([int(y), n])
        old = s["names"] or [[0, s["n"]]]
        if not (add[0][0] >= y0 and add[0][0] > old[-1][0] and all(a[0] < b[0] for a, b in zip(add, add[1:]))):
            raise SystemExit(f"{path} 的 {sid}：只写 {y0} 年以后的改名，年份接在原有沿革之后、递增")
        for a, b in zip([old[-1]] + add, add):
            if a[1] == b[1]:
                raise SystemExit(f"{path} 的 {sid}：{b[0]} 年的名称与上一个相同（{b[1]}）")
        s["names"] = old + add


# 明清共用的点：宋元卷的点（元明卷 names.txt 接写 1280—1644 年的改名）+ 元明卷补的点，坐标、今地、1644 年以前的名称照它们。
# 两卷推算范围不同，只取本卷推算范围以内的（以外的欧洲、北非诸点本卷不要，元明卷照用）
SY_PTS = read_seeds(C.SONGYUAN / "content" / "seeds.txt", own=False)
add_names(SY_PTS, C.YUANMING / "content" / "names.txt", 1280, "宋元卷")
YM_ALL = SY_PTS + read_seeds(C.YUANMING / "content" / "seeds.txt", own=False)
SHARED = [s for s in YM_ALL if REGION.contains(Point(s["lon"], s["lat"]))]
add_names(SHARED, C.CONTENT / "names.txt", 1645, "元明卷（推算范围以内）")   # 共用的点 1645 年以后的改名
OWN = read_seeds(C.CONTENT / "seeds.txt")                       # 本卷补的点
EARLY = SHARED + OWN
OWN_IDS = {s["id"] for s in OWN}

# 1842 年起改用民国卷的点（content/late.txt 写规则与例外）：同一处的接着用本卷原有的点，其余民国卷的点 1842 年起加入，
# 本卷原有的点没有接上的 1842 年起退出分区（late.txt 写「+ 点 ~年」的照旧用到那一年）
J1 = 1842
MERGE_KM = 5          # 同 ID 自动接上的距离上限
EQ_KM = 12            # 「甲 = 乙」显式写的放宽到这么远（打印提示）
EQ_FAR = {"零陵"}     # 例外：永州在宋元卷里的原始坐标偏北 23 km，全局表改正以后与零陵在同一处
_P = [p for p in C._ENGINE.get("pass", [])]
if [p.get("from") for p in _P] != [f"{J1}.01"]:   # era.toml [[engine.pass]] 的起点要与这里的 1842 年一致（两遍的点不能混用）
    raise SystemExit(f"era.toml 的 [[engine.pass]] 应只有一遍、from = \"{J1}.01\"，现为 {[p.get('from') for p in _P]}")


def km(a, b):
    la = math.radians((a[1] + b[1]) / 2)
    return math.hypot((a[0] - b[0]) * math.cos(la), a[1] - b[1]) * 111.2


def read_mg():
    """民国卷的点：ID 经度 纬度 今地 [类型] [R=]；1910 年的名称取它 content/names.tsv「名称沿革」的头一项（那一卷从 1910 年写起），
    那时还没有城镇、不画的（写了「起显」）另记 late"""
    nm = {}
    for line in open(C.MINGUO / "content" / "names.tsv", encoding="utf8"):
        c = line.rstrip("\n").split("\t")
        if line.startswith("#") or not line.strip() or c[0] == "点": continue
        if len(c) != 5: raise SystemExit(f"民国卷 content/names.tsv 这一行不是 5 栏：{line.strip()}")
        nm[c[0].strip()] = (c[1].split(">")[0].strip(), bool(c[3].strip()))
    out = []
    for f in sorted((C.MINGUO / "content" / "seeds").glob("*.txt")):
        for line in open(f, encoding="utf8"):
            t = line.split()
            if not t or t[0].startswith("#"): continue
            typ = next((x for x in t[4:] if x in ("c", "r", "z")), "z")
            if typ != "r" and t[0] not in nm: raise SystemExit(f"民国卷 content/names.tsv 没有这个点，本卷取不到 1910 年的名称：{t[0]}")
            n, late = nm.get(t[0], (t[0].split("·")[0], False))
            out.append(dict(id=t[0], lon=float(t[1]), lat=float(t[2]), mod=t[3], t=typ, n1910=n, late=late))
    return out


def read_late(path, mg_ids):
    """content/late.txt：甲 = 乙（同一处）、甲 > 乙（改键）、甲 v年（此前不显示）、甲 N=年:名,…（本卷的名称沿革）；
    + 乙 ~年 [R=倍数]（本卷原有的点乙民国卷没有对应的点，照旧参与分区到这一年以前；可达倍数由 core/engine/data.py 的 reach_mult 读）"""
    eq, ren, vis, names, keep = {}, {}, {}, {}, {}
    for ln, line in enumerate(open(path, encoding="utf8"), 1):
        t = line.split()
        if not t or t[0].startswith("#"): continue
        where = f"content/late.txt 第 {ln} 行"
        if t[0] == "+":
            if len(t) not in (3, 4) or not (t[2][0] == "~" and t[2][1:].isdigit()) or t[1] in keep or not all(re.fullmatch(r"R=\d+(\.\d+)?", x) for x in t[3:]):
                raise SystemExit(f"{where}：写成「+ 本卷原有的点 ~退出年 [R=可达倍数]」，每点一行")
            keep[t[1]] = int(t[2][1:]); continue
        mi, rest = t[0], t[1:]
        if mi not in mg_ids: raise SystemExit(f"{where}：{mi} 不是民国卷的点")
        if mi in eq or mi in ren or mi in vis or mi in names: raise SystemExit(f"{where}：{mi} 写了两行")
        while rest:
            x = rest.pop(0)
            if x in ("=", ">"):
                if not rest: raise SystemExit(f"{where}：{x} 后面缺本卷的键")
                (eq if x == "=" else ren)[mi] = rest.pop(0)
            elif x[0] == "v" and x[1:].isdigit(): vis[mi] = int(x[1:])
            elif x.startswith("N="):
                try: names[mi] = [[int(y), n] for y, n in (part.split(":", 1) for part in x[2:].split(","))]
                except ValueError: raise SystemExit(f"{where}：N= 写成「N=年:名,年:名」，现为 {x}")
            else: raise SystemExit(f"{where}：无法识别的写法 {x}")
        if mi in eq and mi in ren: raise SystemExit(f"{where}：{mi} 不能既「=」又「>」")
        if mi in eq and (mi in vis or mi in names):
            raise SystemExit(f"{where}：接着用本卷原有点的，显示年与名称照本卷（改名写在 names.txt 或 seeds.txt），这里不写 v、N=")
    return eq, ren, vis, names, keep


MG = read_mg()
MG_IDS = {m["id"] for m in MG}
if len(MG_IDS) != len(MG):
    raise SystemExit("民国卷的点有重名：" + "、".join(sorted({m["id"] for m in MG if sum(1 for x in MG if x["id"] == m["id"]) > 1})))
L_EQ, L_REN, L_VIS, L_NAMES, L_KEEP = read_late(C.CONTENT / "late.txt", MG_IDS)
EBY = {s["id"]: s for s in EARLY}
ALL_OLD = {s["id"] for s in YM_ALL} | {s["id"] for s in OWN}      # 宋元、元明、本卷的点（含推算范围以外的）：民国卷的点不能与之重名
rcls = lambda t: t == "r"
CONT = {}                                                        # 民国卷的点 → 接着用的本卷原有点
for m in MG:
    e = EBY.get(m["id"])
    if m["id"] in L_EQ:
        q = EBY.get(L_EQ[m["id"]])
        if q is None: raise SystemExit(f"content/late.txt：{m['id']} = {L_EQ[m['id']]}，后者不是本卷推算范围以内原有的点")
        if e is not None and km((m["lon"], m["lat"]), (e["lon"], e["lat"])) <= MERGE_KM and rcls(m["t"]) == rcls(e["t"]):
            raise SystemExit(f"content/late.txt：{m['id']} 与本卷同名的点按规则已是同一处，不能再「=」别的点")
        d = km((m["lon"], m["lat"]), (q["lon"], q["lat"]))
        if (d > EQ_KM and m["id"] not in EQ_FAR) or rcls(m["t"]) != rcls(q["t"]):
            raise SystemExit(f"content/late.txt：{m['id']} = {q['id']}，两点相距 {d:.1f} km（显式写的以 {EQ_KM} km 为限）或一为区域辅助点，不能算同一处")
        if d > MERGE_KM: print(f"  提示：late.txt {m['id']} = {q['id']} 相距 {d:.1f} km")
        CONT[m["id"]] = q["id"]
    elif e is not None and m["id"] not in L_REN and km((m["lon"], m["lat"]), (e["lon"], e["lat"])) <= MERGE_KM and rcls(m["t"]) == rcls(e["t"]):
        CONT[m["id"]] = e["id"]
_c = [q for q in CONT.values()]
if len(set(_c)) != len(_c):
    raise SystemExit("content/late.txt：几个民国卷的点接上了本卷同一个点：" + "、".join(sorted({q for q in _c if _c.count(q) > 1})[:10]))
for mi, new in L_REN.items():
    if mi in CONT: raise SystemExit(f"content/late.txt：{mi} 已接上本卷的点 {CONT[mi]}，不必改键")
    if mi not in ALL_OLD: raise SystemExit(f"content/late.txt：{mi} 不与宋元卷、元明卷或本卷的点重名，不必改键")
    if new in ALL_OLD or new in MG_IDS: raise SystemExit(f"content/late.txt：{mi} 改键为 {new}，又与别的点重名")
_need = sorted(m["id"] for m in MG if m["id"] not in CONT and m["id"] in ALL_OLD and m["id"] not in L_REN)
if _need:
    raise SystemExit("民国卷的点与宋元卷、元明卷或本卷的点重名、又不是同一处，要在 content/late.txt 改键（甲 > 乙）：" + "、".join(_need[:20]))
_idle = sorted((set(L_NAMES) | set(L_VIS)) & set(CONT))
if _idle:
    raise SystemExit("content/late.txt：这几个点接着用本卷原有的点，显示年与名称照本卷（写在 names.txt 或 seeds.txt），这里不写 v、N=：" + "、".join(_idle))
LATE = []
for m in MG:
    if m["id"] in CONT: continue
    nm = L_NAMES.get(m["id"])
    if nm is not None:
        if nm[0][0] != L_VIS.get(m["id"], J1) or not all(a[0] < b[0] for a, b in zip(nm, nm[1:])) or not all(J1 <= y <= 1910 for y, _ in nm):
            raise SystemExit(f"content/late.txt：{m['id']} 的 N= 首项写 {J1} 年（写了显示年的写显示年），年份递增、不晚于 1910 年")
        if any(a[1] == b[1] for a, b in zip(nm, nm[1:])):
            raise SystemExit(f"content/late.txt：{m['id']} 的 N= 相邻两项名称相同")
    if m["id"] in L_VIS and not J1 < L_VIS[m["id"]] <= 1911:
        raise SystemExit(f"content/late.txt：{m['id']} 的显示年 v{L_VIS[m['id']]} 应在 {J1} 年以后（当时没有城镇、或 1911 年以后才设的写 v1911，本卷不显示）")
    # 名称取民国卷 1910 年的；本卷始终不画的（v1911）用点的 ID
    LATE.append(dict(id=L_REN.get(m["id"], m["id"]), n=nm[0][1] if nm else m["id"].split("·")[0] if L_VIS.get(m["id"]) == 1911 else m["n1910"], lon=m["lon"], lat=m["lat"], mod=m["mod"], t=m["t"],
                     names=nm if nm and len(nm) > 1 else None, R=1.0, a=[J1, None], mg=m["id"],
                     **({"v": L_VIS[m["id"]]} if m["id"] in L_VIS else {})))
KEEP = set(CONT.values())
for k, y in L_KEEP.items():                                      # 民国卷没有对应的点、本卷照旧用到某年的（兰芳的东万律）
    if k not in EBY or k in KEEP or not J1 < y <= 1911:
        raise SystemExit(f"content/late.txt：+ {k} ~{y}，要是本卷推算范围以内原有、没有接上民国卷的点，退出年写 {J1 + 1}—1911（1911 = 一直用到末节点）")
for s in EARLY:                                                  # 没有接上的本卷原有点：1842 年起（照旧用的到其退出年）退出分区；
    a = s.get("a", [None, None])                                 # 1842 年以前就废弃的写 ~年（曼加泽亚 1672），此后不参与分区、页面也不画（seed_end）
    if s["id"] in KEEP:
        if a[1] is not None:
            raise SystemExit(f"{s['id']}：1842 年起接上了民国卷的点，不能写 ~{a[1]}（1842 年以前就废弃、民国卷另有同名点的，"
                             "在 late.txt 把民国卷的点改键「甲 > 乙」）")
        continue
    if a[1] is not None and s["id"] in L_KEEP:
        raise SystemExit(f"{s['id']}：late.txt 已写「+ {s['id']} ~{L_KEEP[s['id']]}」，seeds.txt 不要再写 ~{a[1]}")
    if a[1] is not None and a[1] >= J1:
        raise SystemExit(f"{s['id']}：~{a[1]} 要在 {J1} 年以前（照旧用到 {J1} 年以后的写在 late.txt 的「+」行）")
    if a[1] is not None and a[1] <= 1644 and s["id"] in OWN_IDS:     # 元明卷的点 1644 年以前就退出的，本卷各节点都不参与、也不画
        raise SystemExit(f"{s['id']}：本卷补的点 ~{a[1]} 要在 1644 年以后")
    s["a"] = [a[0], a[1] if a[1] is not None else L_KEEP.get(s["id"], J1)]
_never = [s["id"] for s in EARLY if (s.get("a") or [None, None])[1] is not None and s["a"][1] > 1645
          and ((s["id"] in OWN_IDS and max(s.get("v", 0), s["a"][0] or 0) >= s["a"][1]) or any(y >= s["a"][1] for y, _ in s.get("names") or []))]
if _never:
    raise SystemExit("这几个点的加入年（^）、显示年（V=）或改名年份不早于退出年，图上画不出来（要接着用的，在 content/late.txt 写「+ 点 ~年」）：" + "、".join(_never))
SEEDS = EARLY + LATE
# 1910 年 8 月两卷共用的节点：同一座城两卷写的名字相同（只许括注不同），画不画也相同
def _n1910(x):
    n = x["n"]
    for y, v in x.get("names") or []:
        if y <= 1910: n = v
    return n
_old, _new = {x["id"]: x for x in EARLY}, {x["mg"]: x for x in LATE}
_bare = lambda n: re.sub("（.*?）", "", n)
_at = {}
for x in SEEDS:
    if x["t"] != "r" and (x.get("v") or 0) <= 1910 and ((x.get("a") or [0, None])[1] or 9999) > 1910: _at.setdefault(_n1910(x), []).append(x)
_diff = []
for m in MG:
    if m["t"] == "r": continue
    x = _old[CONT[m["id"]]] if m["id"] in CONT else _new[m["id"]]
    shown = x["t"] != "r" and (x.get("v") or 0) <= 1910
    if not shown and not m["late"] and any(km((m["lon"], m["lat"]), (y["lon"], y["lat"])) < 40 for y in _at.get(m["n1910"], [])): continue      # 民国卷的点偏在后来的新城上，本卷同名的城另有一点（剑州、盘州厅）
    if shown == m["late"]: _diff.append(f"{m['id']}（{'本卷画、民国卷不画' if shown else '民国卷画、本卷不画'}）")
    elif shown and _bare(_n1910(x)) != _bare(m["n1910"]): _diff.append(f"{m['id']}（本卷 {_n1910(x)}、民国卷 {m['n1910']}）")
if _diff:
    raise SystemExit("1910 年 8 月和民国卷 content/names.tsv 写得不一样：" + "、".join(_diff))
C.BUILD.mkdir(parents=True, exist_ok=True)                       # 1842 年起新加入的点：本卷 ID → 民国卷 ID（src/i18n.py 据此取民国卷的英文）
(C.BUILD / "late_ids.json").write_text(json.dumps({s["id"]: s["mg"] for s in LATE}, ensure_ascii=False, indent=0), encoding="utf8")
_gone = sum(1 for s in EARLY if s["id"] not in KEEP and s["id"] not in L_KEEP and s["a"][1] < J1)
print("1842 年起：民国卷的点", len(MG), "，接着用本卷原有的点", len(CONT), "（另照旧用到某年的", len(L_KEEP), "），新加入", len(LATE),
      "，本卷原有的点退出", len(EARLY) - len(KEEP) - len(L_KEEP) - _gone, "（另有 1842 年以前废弃的", _gone, "）")
SID = {s["id"]: i for i, s in enumerate(SEEDS)}
FOLLOW = {s["id"]: s["follow"] for s in SEEDS if s.get("follow")}   # 归属跟着另一点走的点（seeds.txt、names.txt 的 随=）：所随的须在、自己不能再随别的点
_bad = [f"{k}→{q}" for k, v in FOLLOW.items() for _, q in v if q not in SID or q in FOLLOW]
if _bad: raise SystemExit("content/seeds.txt、names.txt 的 随=：所随的点不存在，或它自己也写了 随=：" + "、".join(_bad))
if len(SID) != len(SEEDS):
    dup = sorted({s["id"] for s in SEEDS if [x["id"] for x in SEEDS].count(s["id"]) > 1})
    raise SystemExit("本卷 content/seeds.txt 的点与元明卷的点（或本卷的点之间）重名：" + "、".join(dup[:10]))
print("seeds", len(SEEDS), f"（元明卷 {len(YM_ALL)} 点里推算范围以内 {len(SHARED)}，本卷补 {len(OWN)}）")

# ======================================================================
# 2. 单位与时间节点（解析 snaps.txt）
# ======================================================================
UNITS = UM.U
UK = {u["k"]: i for i, u in enumerate(UNITS)}
assert len(UK) == len(UNITS), "units.py 中有重复的键"

# 1644 年衔接节点：与元明卷共用，归属照元明卷末节点（它的 source.json）；疆域以本卷为准（元明卷照搬本卷）。规则（下面几处检查都按这一条）：
#   · 共用的点：归属、所属政权、别名、治所、斜线都照元明卷，snaps.txt 的 @1644 不能动；
#   · 元明卷单位表里的单位（不论 1644 年在本卷范围内占不占点）：不能改别名、治所、所属政权；治所在本卷范围外的（俄国的莫斯科）不写；
#   · 本卷补的点（content/seeds.txt）：在 @1644 定归属；本卷新加的单位可定别名、治所；
#   · 标题、概述照元明卷（@1644 两栏写“=”），年号本卷自己写（清顺治元年，括注年末仍在的并立政权）；
#   · 名称：共用点 1644 年的名称照元明卷，names.txt 只写 1645 年以后的改名。
# 元明卷 1644 年的所属政权与本卷 units.py 不同的单位在这里钉住；本卷以后要改所属，在 snaps.txt 写「>政权」。
YM = json.load(open(C.YUANMING / "source.json", encoding="utf8"))
YM_LAST = YM["geo"]["snaps"][-1]
if YM_LAST["y"] != J0 or YM_LAST.get("m"):
    raise SystemExit(f"元明卷末节点不是 1644 年末（{YM_LAST['y']}.{YM_LAST.get('m', '')}）")
YMU = [u["k"] for u in YM["data"]["units"]]
YM_UNITS = set(YMU)
YMS = [x["id"] for x in YM["data"]["seeds"]]
def _sig(x, names):                 # 共用点在两边的写法：ID、坐标、今地、类型、1644 年以前的名称沿革（本卷 names.txt 已接写 1645 年以后的）
    return (x["id"], round(x["lon"], 6), round(x["lat"], 6), x.get("mod", ""), x.get("t"),
            [list(p) for p in (names or [[0, x["n"]]]) if p[0] <= J0])
if [_sig(a, a.get("nm")) for a in YM["data"]["seeds"]] != [_sig(b, b["names"]) for b in YM_ALL]:
    raise SystemExit("元明卷的 source.json 与它读的 seeds.txt、names.txt 对不上（元明卷或宋元卷改了归属点、今地或名称还没重建）：先 python run.py yuanming")
_dup = sorted(OWN_IDS & {s["id"] for s in YM_ALL})          # 本卷补的点不能与宋元卷、元明卷的点同 ID（范围外的也不行：全局表按同 ID 当同一点）
if _dup:
    raise SystemExit("本卷 content/seeds.txt 的点与宋元卷、元明卷的点重名：" + "、".join(_dup[:10]))
IN = {s["id"] for s in SHARED}
ym_own = {YMS[i]: (YMU[u] if u >= 0 else None) for i, u in enumerate(YM_LAST["own"]) if YMS[i] in IN}
present = {u for u in ym_own.values() if u}
present |= {YMU[int(v)] for k, v in YM_LAST["pol"].items() if YMU[int(k)] in present}
missing_u = sorted(present - set(UK))
if missing_u:
    raise SystemExit("元明卷 1644 年在本卷范围内的单位本卷 units.py 里没有：" + "、".join(missing_u))
YM_STATE = dict(own=ym_own,
                lab={YMU[int(k)]: v for k, v in YM_LAST["lab"].items() if YMU[int(k)] in present},
                pol={YMU[int(k)]: YMU[int(v)] for k, v in YM_LAST["pol"].items() if YMU[int(k)] in present},
                seat={YMU[int(k)]: YMS[v] for k, v in YM_LAST["seat"].items() if YMU[int(k)] in present and YMS[v] in IN},
                hatch={YMU[i] for i in YM_LAST["h"] if YMU[i] in present})

# 1910 年 8 月衔接节点：与民国卷首节点共用、以民国卷为准（global/junctions.toml）。标题、概述照民国卷（@ 行两栏写“=”）；
# 1842 年起的点多数是民国卷的（content/late.txt），这些点所属政权须与民国卷首节点相同（清的省与藩部由本卷细分；本卷自己接着用的
# 「+」行的点民国卷没有，生成 v1 时照搬来的疆域改了它们的政权会打印提示，见 core/v1/engine_geom.py 的 align_own；
# 两卷键不同的同一政权按 global/decisions.toml [polities] merge 算作相同，如恺加 = 伊朗、廓尔喀 = 尼泊尔，元明清第 6 批）。疆域由 core/v1 生成 v1 时在民国卷的推算范围内照搬民国卷的
J2 = (1910, 8)
sys.path.insert(0, str(C.REPO / "core" / "v1"))
import same as _same                                   # global/decisions.toml [polities] merge：本卷键 → {民国卷键}
J2_SAME = _same.cross_keys("qing", C.MINGUO.name)
MG_SRC = json.load(open(C.MINGUO / "source.json", encoding="utf8"))
MG_FIRST = MG_SRC["geo"]["snaps"][0]
if (MG_FIRST["y"], MG_FIRST.get("m")) != J2:
    raise SystemExit(f"民国卷首节点不是 {J2[0]} 年 {J2[1]} 月")
def skey(sn): return f"{sn['y']}.{sn['m']}" if sn.get("m") else str(sn["y"])   # 节点的键：年末节点为年份，按月的节点为「年份.月」
def tkey(sn): return (sn["y"], sn.get("m", 12))
SNAPS = []
state = dict(own=dict(YM_STATE["own"]), lab=dict(YM_STATE["lab"]),
             pol={u: p for u, p in YM_STATE["pol"].items() if p != UNITS[UK[u]]["pol"]},   # 只钉与本卷 units.py 不同的
             seat=dict(YM_STATE["seat"]), hatch=set(YM_STATE["hatch"]))
cur = None; history = {}; start = None
def snapshot(): return dict(own=dict(state["own"]), lab=dict(state["lab"]), pol=dict(state["pol"]), seat=dict(state["seat"]), hatch=set(state["hatch"]))
# 写了 随= 的点：snaps.txt 里单写了归属的，从那个节点起照写的，到写「随: 点 …」的节点起再跟着走；没单写的不进 state["own"]

for ln, raw in enumerate(open(C.CONTENT / "snaps.txt", encoding="utf8"), 1):
    line = raw.rstrip("\n")
    if not line.strip() or line.lstrip().startswith("#"): continue
    if line.startswith("@"):
        if cur: history[skey(cur)] = snapshot(); SNAPS.append(dict(cur, st=history[skey(cur)]))
        parts = [p.strip() for p in line[1:].split("|")]
        assert len(parts) == 4, ("节点行应有 4 段：年份 | 年号 | 标题 | 概述", ln)
        y, _, mo = parts[0].partition(".")          # 按月的节点写「年份.月」（1910.8 = 1910 年八月，画该月末的形势；第 4 批的末节点）
        cur = dict(y=int(y), era=parts[1], t=parts[2], d=parts[3], **({"m": int(mo)} if mo else {}))
        if mo and not 1 <= cur["m"] <= 11:
            raise SystemExit(f"snaps.txt 第 {ln} 行：按月的节点写 1 至 11 月（年末节点不写月）")
        if not SNAPS and (cur["y"] != J0 or mo):
            raise SystemExit(f"snaps.txt 第 {ln} 行：首节点是 {J0} 年衔接节点")
        if cur["y"] == J0 and not mo and not parts[2] == parts[3] == "=":
            raise SystemExit(f"snaps.txt 第 {ln} 行：{J0} 年节点的标题、概述照元明卷，两栏写“=”")
        J2_here = (cur["y"], cur.get("m")) == J2
        if J2_here and not parts[2] == parts[3] == "=":
            raise SystemExit(f"snaps.txt 第 {ln} 行：{J2[0]} 年 {J2[1]} 月节点的标题、概述照民国卷，两栏写“=”")
        if (cur["y"] != J0 or mo) and not J2_here and "=" in (parts[2], parts[3]):
            raise SystemExit(f"snaps.txt 第 {ln} 行：只有 {J0} 年、{J2[0]} 年 {J2[1]} 月两个衔接节点的标题、概述写“=”")
        assert not SNAPS or tkey(cur) > tkey(SNAPS[-1]), ("节点年份须递增", parts[0])
        if len(SNAPS) == 1:                 # 1645 年起：共用的点写了 随= 的（names.txt）不再照元明卷 1644 年的归属，跟着所随的点
            for k in FOLLOW:
                if k not in OWN_IDS: state["own"].pop(k, None)
        start = dict(own=dict(state["own"]))
        continue
    head, _, body = line.partition(":")
    head = head.strip(); toks = body.split()
    if len(SNAPS) == 0 and (head in ("割据", "藩属", "+藩属", "-藩属") or any(t not in OWN_IDS for t in toks)):
        raise SystemExit(f"snaps.txt 第 {ln} 行：{J0} 年节点照元明卷，只能给本卷补的点定归属")
    if head in ("割据", "藩属"):            # 整行替换：本节点起这些单位加斜线
        state["hatch"] = set(toks)
        for k in toks: assert k in UK, ("斜线行里的单位不存在", k, ln)
        continue
    if head in ("+藩属", "-藩属"):          # 增减
        for k in toks:
            assert k in UK, ("斜线行里的单位不存在", k, ln)
            (state["hatch"].add if head[0] == "+" else state["hatch"].discard)(k)
        continue
    if head == "随":                        # 写了 随= 的点：此前单写了归属的，本节点起恢复跟着所随的点
        for tk in toks:
            if tk not in FOLLOW or tk not in state["own"]: raise SystemExit(f"snaps.txt 第 {ln} 行：{tk} 没写 随=，或本来就跟着所随的点")
            del state["own"][tk]
        continue
    if head == "·":
        for tk in toks:
            assert tk in SID, ("未知归属点", tk, cur["y"], ln); state["own"][tk] = None
        continue
    m = re.match(r"^([^\[\]{}>]+)(?:\[([^\]]*)\])?(?:\{([^}]*)\})?(?:>(.+))?$", head)
    assert m, ("无法解析的行", ln, head)
    uk, lab, seat, pol = m.group(1).strip(), m.group(2), m.group(3), m.group(4)
    assert uk in UK, ("units.py 里没有这个单位", uk, cur["y"], ln)
    if len(SNAPS) == 0 and uk in YM_UNITS and (lab, seat, pol) != (None, None, None):
        raise SystemExit(f"snaps.txt 第 {ln} 行：{J0} 年节点照元明卷，元明卷单位表里的单位不能改别名、治所、所属政权")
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
            if "@" in ref:   # @单位@年份：取该年节点结束时该单位的点（按月的节点写 @单位@1910.8）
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
for k, v in FOLLOW.items():          # 随= 的每一段都要有节点用得上（年份写错、所随的点改了年份会漏掉一段）
    for (y, q), y1 in zip(v, [w[0] for w in v[1:]] + [9999]):
        if not any(y <= sn["y"] < y1 and sn["y"] > J0 and live(SEEDS[SID[k]], sn) for sn in SNAPS):
            raise SystemExit(f"{k} 的 随=：{q} 这一段没有节点用得上")
for sn in SNAPS:                     # 跟着走的点：照这一节点所随的点的归属
    for k, v in FOLLOW.items():
        if k in sn["st"]["own"] or not live(SEEDS[SID[k]], sn): continue
        q = [p for y, p in v if y <= sn["y"]][-1]
        if not live(SEEDS[SID[q]], sn) or q not in sn["st"]["own"]:
            raise SystemExit(f"{skey(sn)} 年节点：{k} 所随的 {q} 不在（随= 改随在用的点，或在 snaps.txt 单写归属）")
        sn["st"]["own"][k] = sn["st"]["own"][q]
for sn in SNAPS:
    missing = [s["id"] for s in SEEDS if live(s, sn) and s["id"] not in sn["st"]["own"]]
    if missing: print("  未分配 at", skey(sn), missing[:30], "…" if len(missing) > 30 else "")
    early = [s["id"] for s in SEEDS if "a" in s and s["a"][0] is not None and sn["y"] < s["a"][0] and sn["st"]["own"].get(s["id"]) is not None]
    if early: raise SystemExit(f"{skey(sn)} 年节点给还没加入分区的点（^ 加入年以前）定了归属：" + "、".join(early[:20]))

def pol_of(st, uk): return st["pol"].get(uk, UNITS[UK[uk]]["pol"])

_dun = [u["n"] for u in UNITS if "、" in u["n"]]
if _dun: raise SystemExit("单位名不能含「、」（灭国表 falls.tsv 的键用「、」分隔几国）：" + "、".join(_dun))
if (SNAPS[-1]["y"], SNAPS[-1].get("m")) != J2:
    raise SystemExit(f"snaps.txt 的末节点应是 {J2[0]} 年 {J2[1]} 月衔接节点")
_mu = [u["k"] for u in MG_SRC["data"]["units"]]
_mpol = {_mu[int(k)]: _mu[int(v)] for k, v in MG_FIRST["pol"].items()}
_mown = {x["id"]: (_mu[u] if u >= 0 else None) for x, u in zip(MG_SRC["data"]["seeds"], MG_FIRST["own"])}
_st = SNAPS[-1]["st"]
_bad = []
for s in LATE + [EBY[q] for q in CONT.values()]:
    mi = s.get("mg") or next(m for m, q in CONT.items() if q == s["id"])
    u = _st["own"].get(s["id"]) if live(s, SNAPS[-1]) else None
    qp = pol_of(_st, u) if u else None
    mu = _mown.get(mi)
    mp = _mpol.get(mu) if mu else None
    if qp != mp and mp not in J2_SAME.get(qp, ()):
        _bad.append(f"{s['id']}（本卷 {u}/{qp}，民国卷 {mu}/{_mpol.get(mu) if mu else None}）")
if _bad:
    raise SystemExit(f"{J2[0]} 年 {J2[1]} 月衔接节点各点所属政权与民国卷首节点不同：" + "；".join(_bad[:20]))

# ======================================================================
# 3. 各节点的归属（疆域由统一引擎按这些归属推算，见单仓 core/engine/）
# ======================================================================
OUTSN = []
for sn in SNAPS:
    st = sn["st"]
    own_seed = [-1] * len(SEEDS)
    for sid, uk in st["own"].items():       # ~ 退出年以后的点不再有归属（本卷 [engine] 没开 align_retired；页面照 [web] seed_end 也不再画）
        if uk is not None and live(SEEDS[SID[sid]], sn): own_seed[SID[sid]] = UK[uk]
    present = sorted({u for u in own_seed if u >= 0})
    polmap = {u: UK[pol_of(st, UNITS[u]["k"])] for u in present}
    _dead = [f"{k}→{v}" for k, v in sorted(st["seat"].items()) if UK[k] in polmap and not live(SEEDS[SID[v]], sn)]
    if _dead:                                # 1842 年起本卷原有的点多已退出：治所要改到在用的点（snaps.txt 里写 {治所}，或写 {} 不标）
        raise SystemExit(f"{skey(sn)} 年节点的治所落在已退出分区的点上：" + "、".join(_dead))
    _early = [f"{k}→{v}" for k, v in sorted(st["seat"].items()) if UK[k] in polmap and SEEDS[SID[v]].get("v", 0) > sn["y"]]
    if _early:                               # 城还没建、页面不画的点（seeds.txt 的 V=、late.txt 的 v）不能当治所
        raise SystemExit(f"{skey(sn)} 年节点的治所落在还没显示的点上：" + "、".join(_early))
    if sn is SNAPS[0]:                       # 衔接节点的标题、概述照元明卷（年号本卷按清写，括注年末仍在的并立政权）
        sn = dict(sn, t=YM_LAST["t"], d=YM_LAST["d"])
    if (sn["y"], sn.get("m")) == J2:         # 1910 年 8 月衔接节点的标题、概述照民国卷首节点
        sn = dict(sn, t=MG_FIRST["ti"], d=MG_FIRST["d"])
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
LATER = []                                           # 今河道里某年以后才是本河的段（MODERN_SPLIT 写了年份的），接在手绘河道之后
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
        sp = IM.MODERN_SPLIT[name] if isinstance(IM.MODERN_SPLIT[name], tuple) else (IM.MODERN_SPLIT[name],)
        cut, yr, dash = (tuple(sp) + (None, None))[:3]
        keep = [(x, y) for x, y in pts if cut(x, y)]
        mod_ = [(x, y) for x, y in pts if not cut(x, y)]
        if len(keep) > 1: RIVERS.append(dict(k=kind, p=enc_ring(keep), nm=info[0] if info else None, info=info))
        runs, cur = [], []                           # 虚线只画 dash 为真的点（与手绘古河道重合的一段不重画），按连续的几段分别画
        for x, y in pts:
            if not cut(x, y) and (dash is None or dash(x, y)): cur.append((x, y))
            elif cur: runs.append(cur); cur = []
        runs.append(cur)
        for dsh in runs:
            if len(dsh) > 1:
                RIVERS.append(dict(k="modern", p=enc_ring(dsh), nm=None, **({"y1": yr} if yr else {})))
        if len(mod_) > 1:
            if yr:                                   # 写了年份的（1855 年黄河改道）：此后这段画成河道，归手绘的同名条目；ng 表示不作界河
                LATER.append(dict(k=kind, p=enc_ring(mod_), y0=yr, ng=1, key=IM.MODERN_KEY[name]))
        continue
    if sr is not None and sr > C.RIVER_MAX_SCALERANK and not info: continue
    RIVERS.append(dict(k=kind, p=enc_ring(pts), nm=(info[0] if info else None), info=info))
for mr in IM.MANUAL_RIVERS:
    RIVERS.append(dict(k="major" if mr["major"] else "minor", p=enc_ring(mr["pts"]), nm=mr["nm"],
                       info=(mr["nm"], mr["mod"], mr["note"], mr["major"]), y0=mr.get("y0"), y1=mr.get("y1"), key=mr.get("key", mr["nm"])))
for r in LATER:
    assert r["key"] in {mr.get("key", mr["nm"]) for mr in IM.MANUAL_RIVERS}, ("MODERN_KEY 要指向手绘河道的 key", r["key"])
    RIVERS.append(dict(r, nm=r["key"], info=None))
for r in RIVERS:
    if not r.get("nm"): r["it"] = None; continue
    info = r["info"]; key = r.get("key") or r["nm"]
    if key not in river_item:
        assert info, ("今河道接手绘河道的段要排在那条手绘河道之后", key)
        if "key" not in r: info = RIVER_PRIMARY.get(key, info)   # 手绘的河（有 key）照自己写的
        ov = IM.RIVER_ITEM_OVERRIDE.get(key, {})
        river_item[key] = add_item(dict(c="river", sub="river", old=ov.get("old", info[0]), mod=ov.get("mod", info[1]),
                                        note=ov.get("note", info[2]), major=bool(info[3])))
    r["it"] = river_item[key]
seglen = {}
for r in RIVERS:
    if r.get("it") is None or r.get("ng"): continue  # 注记锚点取本河最长的一段（1855 年以后的新河道不算，免得早期节点的注记挪位）
    x = y = 0; pts = []
    for i in range(0, len(r["p"]), 2): x += r["p"][i]; y += r["p"][i + 1]; pts.append((x / 100, y / 100))
    if len(pts) < 2: continue
    L = LineString(pts).length
    if L > seglen.get(r["it"], (0, None))[0]:
        mid = LineString(pts).interpolate(0.5, normalized=True)
        seglen[r["it"]] = (L, [round(mid.x, 3), round(mid.y, 3)])
for it, (L, a) in seglen.items(): ITEMS[it]["anc"] = a
late_len = {}                                        # 1855 年以后的新河道：另设注记点 anc2，anc2t 以后用（页面模板）
for r in RIVERS:
    if r.get("it") is None or not r.get("ng"): continue
    x = y = 0; pts = []
    for i in range(0, len(r["p"]), 2): x += r["p"][i]; y += r["p"][i + 1]; pts.append((x / 100, y / 100))
    if len(pts) < 2: continue
    L = LineString(pts).length
    if L > late_len.get(r["it"], (0,))[0]:
        mid = LineString(pts).interpolate(0.5, normalized=True)
        late_len[r["it"]] = (L, [round(mid.x, 3), round(mid.y, 3)], r["y0"])
for it, (L, a, t) in late_len.items(): ITEMS[it].update(anc2=a, anc2t=t)
for it in {r["it"] for r in RIVERS if r.get("it") is not None}:   # 各段都有止年的河道（大清河）：注记随河道隐去
    segs = [r for r in RIVERS if r.get("it") == it]
    if all(r.get("y1") is not None for r in segs):
        ITEMS[it].update(y0=int(min((r.get("y0") if r.get("y0") is not None else SNAPS[0]["y"]) for r in segs)),
                         y1=int(max(r["y1"] for r in segs)))       # 条目只认整年（v1 的 legacy 换算）；年末节点的口径下与河道的小数年取舍相同
RIV_OUT = []
for r in RIVERS:
    d = dict(k=r["k"], p=r["p"])
    if r.get("it") is not None: d["it"] = r["it"]
    if r.get("y0") is not None: d["y0"] = r["y0"]
    if r.get("y1") is not None: d["y1"] = r["y1"]
    if r.get("ng"): d["ng"] = 1                      # 统一引擎不把这段当界河（core/engine/data.py 的 rivers）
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
# 边墙（柳条边、明长城按镇分段）：线状条目，c = road、sub = wall，y 为始筑年份（此前的节点不画），yt 是年表、说明框里的年份；
# 第 7 项 gone 为废弃之年（此后的节点淡显，注记加「（废）」，同战国卷的内地长城）。geo 可以是多段，注记锚点取最长的一段的中点
for w in getattr(IM, "WALLS", []):
    if len(w) not in (6, 7):
        raise SystemExit(f"边墙条目写法是（名称, 今地, 坐标, 说明, 始筑年, 年份栏[, 废弃年]）：{w[0]}")
    nm, mod, geo, note, y, yt = w[:6]
    if len(w) > 6 and not (isinstance(w[6], int) and w[6] > y):
        raise SystemExit(f"边墙 {nm}：废弃年 {w[6]} 应为整数年、晚于始筑年 {y}")
    segs = geo if isinstance(geo[0][0], list) else [geo]
    a = LineString(max(segs, key=lambda s: LineString(s).length)).interpolate(0.5, normalized=True)
    add_item(dict(c="road", sub="wall", old=nm, mod=mod, note=note, geo=geo, anc=[round(a.x, 3), round(a.y, 3)], major=True, y=y, yt=yt,
                  **({"gone": w[6]} if len(w) > 6 else {})))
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
# 租界·租借地与铁路（第 4 批；排在条目表最后，前面各类条目的序号不变）：民国卷的（content/items/*.py 各文件的 CONCS、RAILS，同民国卷
# src/content.py 的 load_items；写法见民国卷 content/AGENTS.md）1910 年 12 月以前开设、通车的照搬，本卷补的（民国卷开头以前已废的，
# 如吴淞铁路）写在 items.py 的 CONCS、RAILS，写法相同。日期写 "1842.08"，只写年的（或写成数字的）按 1 月（同民国卷的 T）。
# 页面按年 + 月计时：换成 年 + 月 / 12，与节点的 y + m / 12 同口径、不取整（[web] time = "ym" 时租界、铁路照此比）
def ym_t(s, where):
    if s is None: return 9999
    if isinstance(s, (int, float)) and not isinstance(s, bool): s = str(int(s))
    m = re.fullmatch(r"(\d{4})(?:\.(\d{1,2}))?(?:\.\d{1,2})?", str(s))
    if not m or not 1 <= int(m.group(2) or 1) <= 12: raise SystemExit(f"{where}：日期写成 \"1842.08\"，现为 {s!r}")
    return int(m.group(1)) + int(m.group(2) or 1) / 12
MG_LINES = {"CONCS": [], "RAILS": []}
for f in sorted((C.MINGUO / "content" / "items").glob("*.py")):
    if f.name.startswith("_"): continue
    ns = {}
    exec(f.read_text(encoding="utf8"), ns)
    for k in MG_LINES: MG_LINES[k] += ns.get(k, [])
MG_SKIP = getattr(IM, "MINGUO_SKIP", set())          # 民国卷有、本卷不照搬的
MG_NAME = getattr(IM, "MINGUO_RENAME", {})          # 照搬时改用清代名称（民国卷名带后来的改称）
MG_FROM = getattr(IM, "MINGUO_FROM", {})            # 照搬时改晚起始（如本地治里：1842 年以前本卷画作法属疆域，此后才画小旗）
MG_NOTE = getattr(IM, "MINGUO_NOTE", {})            # 照搬时换说明（最后一栏）
for k in MG_SKIP | set(MG_NAME) | set(MG_FROM) | set(MG_NOTE):
    assert any(x[0] == k for x in MG_LINES["CONCS"] + MG_LINES["RAILS"]), ("民国卷没有这一条", k)
assert not MG_SKIP & set(MG_FROM), ("MINGUO_SKIP 与 MINGUO_FROM 重名", MG_SKIP & set(MG_FROM))
for k, v in MG_FROM.items():
    assert ym_t(v, k) < 1911 + 1 / 12, ("MINGUO_FROM 要早于 1911 年 1 月，不然这一条照搬不进来", k)
def mg_rows(rows, i):
    out = []
    for x in rows:
        if x[0] in MG_SKIP: continue
        if x[0] in MG_FROM:
            assert ym_t(MG_FROM[x[0]], x[0]) > ym_t(x[i], x[0]), ("MINGUO_FROM 要晚于民国卷的起始", x[0])
            x = tuple(x[:i]) + (MG_FROM[x[0]],) + tuple(x[i + 1:])
        x = tuple(x[:-1]) + (MG_NOTE.get(x[0], x[-1]),)
        if ym_t(x[i], x[0]) < 1911 + 1 / 12: out.append((MG_NAME.get(x[0], x[0]),) + tuple(x[1:]))
    return out
for src, rows in (("民国卷", mg_rows(MG_LINES["CONCS"], 5)), ("本卷", getattr(IM, "CONCS", []))):
    for nm, mod, lo, la, st, a, b, note in rows:
        where = f"{src}租界 {nm}"
        if st not in UK: raise SystemExit(f"{where}：所属国 {st} 不是本卷的单位")
        t0, t1 = ym_t(a, where), ym_t(b, where)
        if t1 <= t0: raise SystemExit(f"{where}：止不晚于起")
        add_item(dict(c="conc", old=nm, mod=mod, lon=lo, lat=la, st=UK[st], t0=t0, t1=t1, note=note))
for src, rows in (("民国卷", mg_rows(MG_LINES["RAILS"], 3)), ("本卷", getattr(IM, "RAILS", []))):
    for nm, mod, pts, a, b, note in rows:
        where = f"{src}铁路 {nm}"
        t0, t1 = ym_t(a, where), ym_t(b, where)
        if t1 <= t0: raise SystemExit(f"{where}：止不晚于起")
        geo = [[float(x), float(y)] for x, y in pts]
        c = LineString(geo).interpolate(0.5, normalized=True)
        add_item(dict(c="rail", old=nm, mod=mod, geo=geo, anc=[round(c.x, 3), round(c.y, 3)], t0=t0, t1=t1, note=note))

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
