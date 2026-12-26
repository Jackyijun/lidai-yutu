# -*- coding: utf-8 -*-
"""各卷的页面疆域由统一疆域引擎出（core/engine/，第 7 步起）。

era.toml 的 [engine] 写 geometry = "engine" 的卷（各卷都是；秦汉卷 2026-11 元明清第 0 批起），生成 v1 时把疆域（各节点 u / ul / pu / pul，
战国卷的秦郡 ext j、汉末卷的州界 ext zb / zl，唐宋、宋元的重要地域）填成 eras/<短名>/engine.json——那是
core/engine/build.py 的结果，入库，所以 python run.py --web 不必重算疆域，结果也与库版本无关。归属、文字、条目取
各卷第 1 段的 source.json，那里面没有疆域（架构整理第三批起；此前取 legacy.html，换掉旧构建画的几何）。

engine.json 记着引擎输入的指纹（core/engine/data.py 的 fingerprint）。归属点或节点归属改了、指纹对不上时：
  strict = True（默认）  停下，提示先运行 python run.py <短名> 重算；
  strict = False         这一遍不带疆域并提示（run.py 在重算之前先出一遍 v1 给引擎读时用）。

衔接节点（global/junctions.toml 里 shared 的一年）：
  - 本卷是准的一方：照用本卷引擎的结果；
  - 对方是准：在对方的推算范围（手绘外缘，或可达代价卷的 box 减 exclude）以内照搬对方引擎的几何，
    范围以外用本卷的，跨线的同一单位两部分合并；对方的几何先裁到本卷自己的推算范围，
    本卷范围以外对方才有的单位不照搬。对方的单位依次按同键、同全局 ID（global/polities.jsonl）、
    所属政权（对方政权层几何过半落在哪个本卷单位）对上本卷的单位，对不上的那块用本卷自己的几何；
    对方的 engine.json 缺了时（engine.json 入库，一般不会缺）：strict 停下，否则这一遍先用本卷自己的。
  - 照搬外廓、内部细分（split_block，元明清第 0 批；衔接写 split = true 才做）：对方的一块对上的是本卷一个在本节点有下属单位的政权
    （秦汉卷 184 年：汉末卷的汉是一块，本卷的汉是上百个郡国；前212 年战国卷的秦对本卷的秦郡），照搬这块的外廓，
    里面按本卷的单位分：对方也细分过这一块的（战国卷的秦郡，engine.json 的 zp），各小块对上本卷的同名单位
    （没有同名的，对上块里归属点最多的那个），取对方的小块，两边须一一对应，否则 strict 停下、不然这一遍先用本卷自己的；
    对方没有细分的，取本卷引擎画的、裁进外廓；
    外廓里剩下的碎块并给共边最长的单位；取整到 0.01°。
    下属单位里另有对方单位直接对上的（汉末卷的南匈奴），照搬对方那块，不参与细分。细分出来的单位及其政权的注记
    照引擎的取法重算（engine_label）；对方的注记写法与本卷不同的（战国卷），照搬来的单位也重算。为准一卷画到的范围以外
    照本卷画（同上）；衔接写 trim = true 的，范围外与照搬部分不相连的碎块不要。

衔接节点的归属对齐（align_own，架构整理第四批）：对方为准的衔接节点上，疆域在对方的推算范围以内是照搬来的，
  本卷各点自己记的归属可能与画出来的对不上。生成 v1 时，范围以内（含边上）的点改归画出来包含它的单位；离本卷原来的
  单位不到 0.025°（约 2.5 公里，界线简化与坐标取整的误差）的不改：城贴着界河，界线偏一点就把它划到对岸去了（清卷 1910 年的黑河、
  东兴）；不在任何一块里、离某块不到 0.01° 的（压在界线上）取最近的一块；离各块都超过 0.01° 的（落在空白处）
  不归任何单位。本卷原来的归属另存在节点的 own_src（对齐改了点才有），
  统一引擎读的是 own_src（core/engine/data.py 的 view），所以引擎的输入与指纹不变。
  衔接节点是本卷的首节点或末节点，年份须与 global/junctions.toml 记的一致，否则停下。

治所失守不画（drop_lost_seats，2026-12）：在 align_retired 之后、按页面上的归属判断；见该函数的说明与 FORMAT.md 的 seat 一行。

区划界（汉末卷的州界，节点 ext 的 zb / zl）：引擎按 era.toml [engine] 的 zones 分块时出。
单位界（秦汉卷的郡界，同样写在 ext 的 zb / zl）：era.toml [engine] 写 unit_lines = true 的卷，在这里按最后画出来的各单位出
（unit_lines：多单位政权内部、部族除外；单位名只标注记面积不小于 unit_label_min 的）。

春秋、战国：春秋共主着色的「周天下」就是政权层「周」（pu），同其他卷一并换；战国卷的秦郡界（ext j）取引擎按郡治
细分秦的各块（[engine] sub，结果里的 zp）；以战国卷为准的秦汉卷前212 节点照搬秦的外廓、内部取这些块（split_block）。

重要地域（唐宋、宋元的燕云十六州，base.regions）：范围线、分区之间的分界线与分区注记，连同地域条目的注记位置
（lab / anc），换成引擎按地域起始年那个节点的分区描的（engine.json 的 regions）。各键插在旧格式原来的位置，页面里的次序不变。
"""
import json
import sys
from functools import reduce
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "core" / "engine"))

try:
    import tomllib
except ImportError:
    import tomli as tomllib

PAD_IN = 0.05          # 对方范围以内 0.05° 起整片照搬对方（含对方有意留白之处）；贴着范围线的窄条由本卷补，免得接缝露白
MIN_PART = 0.002       # 合并后丢掉小于此面积（平方度）的碎块


def era_toml(slug):
    return tomllib.loads((ROOT / "eras" / slug / "era.toml").read_text(encoding="utf8"))


def migrated(slug):
    return era_toml(slug).get("engine", {}).get("geometry") == "engine"


def path_of(slug):
    return ROOT / "eras" / slug / "engine.json"


def load(slug):
    p = path_of(slug)
    return json.loads(p.read_text(encoding="utf8")) if p.exists() else None


# ---------------- 几何：v1 的整数差分环 ↔ shapely（经纬度） ----------------
def dec(flat):
    x = y = 0; out = []
    for i in range(0, len(flat) - 1, 2):
        x += flat[i]; y += flat[i + 1]; out.append((x / 100, y / 100))
    return out


def shape_of(rings):
    import shapely
    ps = []
    for r in rings:
        pts = dec(r)
        if len(pts) >= 3:
            p = shapely.Polygon(pts)
            ps.append(p if p.is_valid else shapely.make_valid(p))
    if not ps:
        return shapely.Polygon()
    return reduce(lambda a, b: a.symmetric_difference(b), ps)           # 奇偶填充，与页面一致


def enc_ring(coords):
    out, prev, lx, ly = [], None, 0, 0
    for a, b in coords:
        x, y = int(round(a * 100)), int(round(b * 100))
        if (x, y) == prev:
            continue
        out += [x, y] if prev is None else [x - lx, y - ly]
        lx, ly, prev = x, y, (x, y)
    return out


def rings_of(g):
    import shapely
    out = []
    for p in shapely.get_parts(g):
        if p.geom_type != "Polygon" or p.area < MIN_PART:
            continue
        for r in [p.exterior] + list(p.interiors):
            e = enc_ring(r.coords)
            if len(e) >= 8:
                out.append(e)
    return out


def polys(g):
    """g 里的多边形部分（make_valid 后逐层拆开集合，丢掉线、点与小于 MIN_PART 的碎块），合成 MultiPolygon"""
    import shapely
    if g.is_empty:
        return g
    ps, stack = [], [shapely.make_valid(g)]
    while stack:
        x = stack.pop()
        if x.geom_type == "Polygon":
            if x.area >= MIN_PART:
                ps.append(x)
        elif x.geom_type in ("MultiPolygon", "GeometryCollection"):
            stack.extend(reversed(list(shapely.get_parts(x))))
    return shapely.MultiPolygon(ps) if ps else shapely.Polygon()


# ---------------- 衔接 ----------------
def junction_nodes(slug, b):
    """本卷的衔接节点：[(节点序号, 准的一卷, 对方在这一年的节点序号)]，只列对方为准的"""
    t = tomllib.loads((ROOT / "global" / "junctions.toml").read_text(encoding="utf8"))
    out = []
    for j in t.get("junction", []):
        if j.get("kind") != "shared" or slug not in (j["from"], j["to"]) or j.get("owner") == slug:
            continue
        mine = len(b["nodes"]) - 1 if slug == j["from"] else 0
        theirs = 0 if slug == j["from"] else -1
        if b["nodes"][mine]["t"] // 12 != j["year"]:
            sys.exit(f"{slug}：global/junctions.toml 记着与{j['owner']}在 {j['year']} 年共用节点，本卷{'末' if mine else '首'}节点却是 "
                     f"{b['nodes'][mine]['t'] // 12} 年")
        out.append((mine, j["owner"], theirs))
    return out


def junction_of(a, b):
    """global/junctions.toml 里 a、b 两卷之间的那条衔接（没有则空 dict）"""
    t = tomllib.loads((ROOT / "global" / "junctions.toml").read_text(encoding="utf8"))
    return next((j for j in t.get("junction", []) if {j["from"], j["to"]} == {a, b}), {})


def gid_of():
    """全局政权表的引用 → 全局 ID，{"卷:单位键": ID}（取 global/polities.jsonl，即上一次生成的全局表；同一政权各卷键不同时靠它对上）"""
    out = {}
    for line in (ROOT / "global" / "polities.jsonl").read_text(encoding="utf8").splitlines():
        if line.strip():
            d = json.loads(line)
            for r in d.get("refs", []):
                out[r] = d["id"]
    return out


def region_of(slug):
    """一卷的推算范围（经纬度多边形）：手绘外缘（outer = "frontier"），或按可达代价定外缘的卷的 box 减去 exclude（outer = "reach"）"""
    import shapely
    import data as DA
    sp = DA.spec(slug)
    if sp.get("outer") == "frontier":
        return shapely.Polygon(DA.frontier(slug)).buffer(0)
    if sp.get("outer") in ("reach", "box"):
        return DA.region(slug, sp)
    sys.exit(f"{slug}：era.toml 的 [engine] 没写 outer，算不出推算范围")


def merge_node(slug, b, mine, eng_mine, owner, theirs):
    """衔接节点：对方范围以内照搬对方引擎的几何，以外用本卷引擎的。
    衔接写 split = true、对方的一块对上的是本卷一个有下属单位的政权时（秦汉卷 184 年：汉末卷的汉是一块，本卷的汉分成上百个
    郡国），照搬它的外廓、内部按本卷的单位细分（split_block）；写 trim = true 的，范围外与照搬部分不相连的碎块不要。
    返回 (本卷单位序号 → (shapely, 范围内面积, 范围外面积), 对方节点, 对方结果, 对方单位键 → 全局 ID, 细分过的政权 → 其单位)"""
    import shapely
    oe = load(owner)
    R = region_of(owner)
    R_in = R.buffer(-PAD_IN)
    M = region_of(slug)                                  # 本卷自己的推算范围：对方的几何只取这里面的
    on = oe["nodes"][theirs]
    okeys = oe["meta"]["keys"]
    n = b["nodes"][mine]
    # 只对本节点有的单位与政权：本卷别的年代才有、这个节点上没有的同键政权不算（民国卷 1910 年的孟加拉是英国的省，
    # 清卷的孟加拉是早已不在的纳瓦布政权）
    here = set(n["pol"]) | {str(p) for p in n["pol"].values()}
    idx = {p["key"]: str(i) for i, p in enumerate(b["polities"]) if str(i) in here}
    G = gid_of()
    by_gid = {G[f"{slug}:{p['key']}"]: str(i) for i, p in enumerate(b["polities"]) if f"{slug}:{p['key']}" in G and str(i) in here}
    ogid = {k: G.get(f"{owner}:{k}") for k in okeys.values()}
    PU = {p: shape_of(oe["geom"][g]) for p, g in on.get("pu", {}).items()}   # 对方多单位政权的合并疆域

    keys_all = []

    def okey_all():
        """对方的单位表（序号 → 键）；引擎结果只记了画出来的单位，多单位政权本身的键要从这里取。
        由对方的 source.json 转出（与它 v1 的政权次序相同），不靠 build/v1：全新克隆第一次构建时那里还是空的"""
        if not keys_all:
            import legacy
            keys_all.extend(p["key"] for p in legacy.bundle_of(owner)["polities"])
        return keys_all

    def pol_of(u, a):
        """对方单位 u 所属的政权（取包含它最多的合并疆域），无则 None"""
        best = max(PU.items(), key=lambda kv: kv[1].intersection(a).area, default=(None, None))
        return best[0] if best[0] is not None and best[1].intersection(a).area > 0.5 * a.area else None

    B = {u: shape_of(eng_mine["geom"][g]) for u, g in eng_mine["nodes"][mine]["u"].items()}
    members = {}                                         # 本卷政权 → 本节点画出来的下属单位（不含它自己）
    for k, p in n["pol"].items():
        if str(p) != k and k in B:
            members.setdefault(str(p), []).append(k)

    match, lost = [], []
    for u, g in on["u"].items():
        k = okeys[u]
        a = polys(shape_of(oe["geom"][g]).intersection(M))
        if a.is_empty:
            continue                                     # 整个在本卷范围以外（如宋元卷的欧洲诸国）
        # 对上本卷的单位：同键 → 全局表里是同一政权（宋元卷的西夏 = 唐宋卷的定难）→ 所属政权对上本卷的单位
        # （宋元卷宋的各路 = 唐宋卷的宋，辽的各道与乌古敌烈 = 唐宋卷的契丹）
        mine_k = idx.get(k) or by_gid.get(ogid.get(k))
        if mine_k is None:
            p = pol_of(u, a)
            if p is not None:
                pk = okeys.get(p) or okey_all()[int(p)]
                mine_k = idx.get(pk) or by_gid.get(G.get(f"{owner}:{pk}"))
        if mine_k is None:
            lost.append(a)                               # 本卷没有对应的单位（如宋元卷伸到 72°E 以东的萨曼）：这里用本卷自己的几何
            continue
        match.append((u, mine_k, a))
    J = junction_of(slug, owner)
    if not J.get("split"):
        members = {}                                     # 没写 split = true 的衔接不细分（同元明清第 0 批以前）
    direct = {mk for _, mk, _ in match if mk not in members}   # 一块对一个单位（或几块并成一个单位）
    A, blocks = {}, {}
    for u, mk, a in match:
        if mk in members and any(m not in direct for m in members[mk]):
            blocks.setdefault(mk, []).append((u, a))      # 对上的是有下属单位的政权：照搬外廓、内部细分
        else:
            A[mk] = polys(A[mk].union(a)) if mk in A else a
    split, given = {}, set()
    for mk, parts in blocks.items():
        block = polys(shapely.union_all([a for _, a in parts]))
        mem = [m for m in members[mk] if m not in direct] + ([mk] if mk in B else [])
        given.update(mem)
        sub = None
        if str(oe["meta"].get("sub")) in {u for u, _ in parts} and on.get("zp"):    # 对方本身也细分过这一块（战国卷的秦郡）
            sub = {zk: shape_of(oe["geom"][g]) for zk, g in on["zp"].items()}
        got = split_block(b, n, block, mem, B, sub)
        if not got:                                      # 本卷的下属单位都不在这块里：整块归这个政权（同一块对一个单位）
            A[mk] = block
            continue
        A.update(got)
        split[mk] = sorted(got, key=lambda x: (len(x), x))
    A_all = shapely.union_all(list(A.values()))
    lost_u = shapely.union_all(lost) if lost else None
    if lost:
        R_in = R_in.difference(lost_u)
    trim = J.get("trim", False)
    trim_keep = J.get("trim_keep", [])           # 写 trim 时照留的碎块：每块写一个落在里面的 [经, 纬]
    kept_by = set()
    out = {}
    for u in sorted(set(A) | set(B), key=lambda x: (len(x), x)):
        inside = A.get(u, shapely.Polygon())
        # 对方有的单位：范围以内只用对方的；对方没有的单位（对方留白处，如汉末卷 280 年没画的天竺、扶南、倭）照本卷画。
        # 交给细分、却一块也没分到的下属单位也算对方有的（对方在范围以内没给它地方），不在对方的留白处照本卷画
        mine_only = u not in A and u not in given
        outside = (B[u].difference(A_all) if mine_only else B[u].difference(A_all).difference(R_in)) if u in B else shapely.Polygon()
        if trim and not mine_only and not inside.is_empty and not outside.is_empty:
            # 衔接写了 trim = true 的：范围外与照搬来的部分不相连的碎块不要——对方在范围边上留白，本卷的这个单位越过范围线
            # 又冒出来的一截（秦汉卷 184 年日南郡越过汉末卷 14°N 的一条与洞里萨湖边的一小块、鲜卑越过 55°N 的一条）。
            # 落在对方对不上本卷单位的那几块里的（lost，那里照本卷画）照留；整个在对方范围以外、没有照搬部分的单位照画。
            # 远处与照搬部分不相连的岛、隔海的领地也会一并去掉：写 trim 的衔接要先看过，该留的在 trim_keep 写一个落在那块里的
            # 经纬度点（两晋卷 581 年波斯的阿曼），含这一点的碎块照留（2026-12 小修第 1 批起）
            keep = []
            for q in shapely.get_parts(polys(outside)):
                hit = [k for k, (x, y) in enumerate(trim_keep) if q.contains(shapely.Point(x, y))]
                kept_by.update(hit)
                if (not inside.is_empty and q.distance(inside) < TOUCH) or (lost_u is not None and q.intersects(lost_u)) or hit:
                    keep.append(q)
            outside = shapely.union_all(keep) if keep else shapely.Polygon()
        g = polys(inside.union(outside))
        if not g.is_empty:
            out[u] = (g, inside.area, outside.area)
    miss = [trim_keep[k] for k in range(len(trim_keep)) if k not in kept_by] if trim else []
    if miss:                                     # 写了照留却没有碎块含这一点：数据变了，这一项过期了
        sys.exit(f"{slug}：global/junctions.toml 与{owner}的衔接 trim_keep 里的点 {miss} 不在任何会被去掉的碎块里，看过后改或删")
    return out, on, oe, ogid, split


TOUCH = 0.01          # 范围外的碎块与照搬来的部分相距不到 0.01°（页面的坐标精度）算相连
GAP = 1e-5            # 细分时外廓里没被下属单位盖住的碎块，小于此面积（平方度）的不管
NEAR = 0.02           # 碎块并给与它共边最长的单位：按碎块外扩 0.02° 后与各单位相交的面积比


class Mismatch(Exception):
    """对方细分的各块与本卷的单位对不齐（split_block）"""


def split_block(b, n, block, mem, B, sub=None):
    """照搬外廓、内部按本卷单位细分：block 是对方的一块（已裁到本卷范围），mem 是本卷对上的政权在本节点的下属单位。
    对方也细分过这一块的（sub：战国卷的秦郡），各小块先对上本卷的同名单位（对方的块名可以不带「郡」字）；
    没有同名的（战国卷写「四川」「临菑」，本卷作泗水郡、临淄郡），对上块里归属点最多的、还没有对上别块的那个单位，取对方的小块。
    两边须一一对应：对方有一块对不上、两块对上同一个单位（会互相盖掉）、本卷有单位没有对应的一块（会漏画），都报 Mismatch。
    对方没有细分的，各单位取本卷引擎画的、裁进外廓。外廓里剩下没盖住的碎块并给共边最长的单位。
    返回 本卷单位序号 → shapely（没有一个单位落在块里则为空）"""
    import shapely
    import numpy as np
    from collections import Counter
    out = {}
    if sub:
        name = lambda m: b["polities"][int(m)]["key"]
        key = {name(m): m for m in mem}
        pair = {zk: key.get(zk) or key.get(zk + "郡") for zk in sorted(sub)}
        own = n.get("own_src", n["own"])
        lon = np.array([p["lon"] for p in b["places"]])
        lat = np.array([p["lat"] for p in b["places"]])
        for zk in [k for k, m in pair.items() if m is None]:
            free = set(mem) - set(pair.values())
            hit = np.nonzero(shapely.contains_xy(sub[zk], lon, lat))[0]
            top = Counter(str(own[i]) for i in hit if own[i] is not None and str(own[i]) in free).most_common(2)
            if not top or (len(top) == 2 and top[0][1] == top[1][1]):
                at = "、".join(f"{b['places'][i]['key']}→{name(own[i]) if own[i] is not None and own[i] >= 0 else '无主'}" for i in hit)
                raise Mismatch(f"对方的「{zk}」在本卷没有同名的单位，按块里的归属点也定不下"
                               f"（块里的点：{at or '没有'}；本卷还没对上的单位：{'、'.join(sorted(map(name, free))) or '没有'}）")
            pair[zk] = top[0][0]
        cnt = Counter(pair.values())
        twice, rest = [zk for zk, m in pair.items() if cnt[m] > 1], [name(m) for m in mem if m not in cnt]
        if twice or rest:
            raise Mismatch("；".join((["对方这几块对上了同一个单位：" + "、".join(twice)] if twice else [])
                                    + (["本卷这几个单位对方没有对应的一块：" + "、".join(rest)] if rest else [])))
        for zk, m in pair.items():
            g = polys(sub[zk].intersection(block))
            if not g.is_empty:
                out[m] = g
    taken = shapely.union_all(list(out.values())) if out else shapely.Polygon()
    for m in mem:
        if m in out:
            continue
        g = polys(B[m].intersection(block).difference(taken))
        if not g.is_empty:
            out[m] = g
    if not out:
        return out
    gap = block.difference(shapely.union_all(list(out.values())))
    for part in shapely.get_parts(gap):
        if part.geom_type != "Polygon" or part.area < GAP:
            continue
        ring = part.buffer(NEAR)
        best = max(out, key=lambda k: (ring.intersection(out[k]).area, -out[k].distance(part)))
        out[best] = out[best].union(part)
    # 取整到页面的坐标精度（0.01°）：细分后不到 0.01° 宽的细颈取整后会变成线，先在这里去掉（秦汉卷 184 年五原郡）
    out = {k: polys(shapely.set_precision(g, 0.01)) for k, g in out.items()}
    return {k: g for k, g in out.items() if not g.is_empty}


_ENGINE = {}


def engine_label(slug, b, g):
    """单位注记 [经, 纬, 面积, 半径]，取法同统一引擎（core/engine/build.py 的 label_of：投影坐标里陆上最大一块的
    「离边界最远点」，面积按投影换算）；衔接节点上细分过的单位与它们的政权用，它们的形状是照搬拼出来的、引擎没有算过注记"""
    import importlib.util
    import shapely
    if "EB" not in _ENGINE:
        spec = importlib.util.spec_from_file_location("engine_build", ROOT / "core" / "engine" / "build.py")
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        _ENGINE["EB"] = m
    EB = _ENGINE["EB"]
    import cost as CO
    import data as DA
    from grid import cfg
    if slug not in _ENGINE:
        _, win, _, _, _ = EB.setup(slug)
        land = shapely.union_all([CO.to_xy(p) for p in DA.land(CO.bbox_ll(win))])
        big = [CO.to_xy(p) for p in DA.lakes(b) if p.area > cfg()["cost"]["big_lake"]]
        _ENGINE[slug] = shapely.difference(land, shapely.union_all(big)) if big else land
    return EB.label_of(CO.to_xy(g), _ENGINE[slug])


def boundary_lines(gs):
    """多个单位之间的共边（不含外缘），编码同疆域环；短于 0.08° 的不要（同秦汉卷原来的郡界）"""
    import shapely
    if len(gs) < 2:
        return []
    lines = shapely.union_all([g.boundary for g in gs])
    outer = shapely.union_all(gs).boundary.buffer(0.03)
    inner = lines.difference(outer)
    inner = shapely.line_merge(inner) if not inner.is_empty else inner
    return [enc_ring(list(ln.coords)) for ln in shapely.get_parts(inner) if ln.geom_type == "LineString" and ln.length > 0.08]


def unit_lines(slug, b, n, put, pool):
    """era.toml [engine] 写 unit_lines = true 的卷（秦汉卷的郡界）：多单位政权（部族除外）内部各单位之间的界线（节点 ext 的 zb）
    与单位名（zl：[名, 经, 纬, 面积, 半径]，只标注记面积不小于 unit_label_min 的）。名用本节点的别名（lab），
    别名与非郡国单位的英文补进 ext.zhoue。按节点的政权表次序，同秦汉卷原来第 1 段的写法"""
    sp = era_toml(slug).get("engine", {})
    if not sp.get("unit_lines"):
        return
    if sp.get("zones") or sp.get("labels"):
        sys.exit(f"{slug}：era.toml [engine] 的 unit_lines 不能与 zones（区划界也写在 ext 的 zb、zl）或 labels（注记另有写法）同用")
    P = b["polities"]
    zmin = sp.get("unit_label_min", 0)
    zhoue = b["ext"].setdefault("zhoue", {})
    mem = {}
    for k, p in n["pol"].items():
        if k in n["u"]:
            mem.setdefault(str(p), []).append(k)
    zb, zl = [], []
    for p, ks in mem.items():
        if len(ks) < 2 or P[int(p)]["kind"] == "tribe":
            continue
        zb += boundary_lines([polys(shape_of(pool[n["u"][k]])) for k in ks])
        for k in ks:
            L = n["ul"].get(k)
            if not L or L[2] < zmin:
                continue
            alias = k in n.get("lab", {})
            name = n["lab"][k] if alias else P[int(k)]["n"]
            if P[int(k)]["kind"] != "zhen" or alias:
                en = (n.get("en", {}).get("lab", {}).get(k) if alias else None) or P[int(k)]["en"].get("n", name)
                if zhoue.get(name, en) != en:
                    sys.exit(f"{slug}：{n['t'] // 12} 年郡界注记「{name}」的英文与别处不同：{zhoue[name]} / {en}")
                zhoue[name] = en
            zl.append([name] + L)
    ext = n.setdefault("ext", {})
    ext["zb"], ext["zl"] = put(zb), zl


SNAP = 0.01           # 归属对齐：不在任何单位里、离某块不到 0.01°（页面的坐标精度）的点归最近的一块
KEEP = 0.025          # 归属对齐：离本卷原来的单位不到 0.025° 的点不改：引擎简化界线的容差 0.25 格（约 1.75 公里，0.016°）加坐标取整到 0.01° 的误差（至多 0.007°）


def align_own(slug, b):
    """对方为准的衔接节点：对方推算范围以内的点，归属改成画出来包含它的单位（见文首）。
    节点还没有疆域（--lenient 那一遍引擎结果过期或还没有）就不动。返回记进 meta.overlay 的一句话，没改则 None"""
    import shapely
    notes = []
    for mine, owner, _ in junction_nodes(slug, b):
        n = b["nodes"][mine]
        if not n.get("u"):
            continue
        R = region_of(owner)
        keys = sorted(n["u"], key=lambda k: (len(k), k))
        pos = {k: j for j, k in enumerate(keys)}
        shapes = [shape_of(b["geom"][n["u"][k]]) for k in keys]
        tree = shapely.STRtree(shapes)
        src = n.get("own_src", n["own"])                 # 再对齐一遍（已有 own_src）时从本卷原来的归属算起
        src_n = [-1 if v is None else v for v in src]    # v1 的 own 不归任何单位记 -1
        new = list(src_n)
        for i, p in enumerate(b["places"]):
            pt = shapely.Point(p["lon"], p["lat"])
            if not R.covers(pt):                         # 压在推算范围边上的也算在内
                continue
            j0 = pos.get(str(src_n[i]))
            if j0 is not None and shapes[j0].distance(pt) <= KEEP:   # 在原来的单位里，或贴着它
                continue
            hit = sorted(tree.query(pt, predicate="within"))
            if not hit:                                  # 压在界线上或贴着界线：取最近的
                near = sorted((shapes[j].distance(pt), j) for j in tree.query(pt.buffer(SNAP)) if shapes[j].distance(pt) <= SNAP)
                hit = [j for _, j in near]
            new[i] = int(keys[hit[0]]) if hit else -1
        changed = sum(a != c for a, c in zip(src_n, new))
        miss = sorted({b["polities"][v]["key"] for v in new if v >= 0 and str(v) not in n["pol"]})
        if miss:
            sys.exit(f"{slug}：{n['t'] // 12} 年衔接节点对齐后有点归到节点政权表里没有的单位：" + "、".join(miss))
        if changed:
            pol = lambda u: n["pol"].get(str(u), u) if u >= 0 else -1
            live = lambda p: (p.get("t0") is None or n["t"] >= p["t0"]) and (p.get("t1") is None or n["t"] <= p["t1"])
            diff = [p["key"] for p, x, y in zip(b["places"], src_n, new) if x != y and live(p) and pol(x) != pol(y)]
            if diff:                                     # 参与分区的点换了政权：看一眼是照搬来的疆域不同，还是本卷的归属写错了
                print(f"      提示：{slug} {n['t'] // 12} 年衔接节点照{era_toml(owner)['short']}卷的疆域对齐，{len(diff)} 个点换了政权：" + "、".join(diff[:12]) + ("……" if len(diff) > 12 else ""))
            n["own_src"] = list(src)
            n["own"] = new
            notes.append(f"{n['t'] // 12} 年衔接节点 {changed} 个点的归属按{era_toml(owner)['short']}卷照搬来的疆域对齐")
        elif "own_src" in n:
            n["own"] = n.pop("own_src")
    return "；".join(notes) or None


def align_retired(slug, b):
    """era.toml [engine] 写 align_retired = true 的卷（隋唐卷 670 年起改用唐宋卷的归属点）：已退出分区的点（v1 地点的 t1 已过）
    不再决定疆域，它们在各节点的归属改成画出来包含它的单位（同 align_own，只是没有 KEEP 的容差）；对齐以后不再领有任何点、也没有疆域的单位
    （670 年起的附国，745 年起的单于、安北、安东等）从节点的政权表里去掉，免得图例里有名无地。
    对方为准的衔接节点上的点已由 align_own 对齐，这里只去掉有名无地的单位。原归属存在 own_src，引擎的输入与指纹不变。
    返回记进 meta.overlay 的一句话，没改则 None"""
    if not era_toml(slug).get("engine", {}).get("align_retired"):
        return None
    import shapely
    shared = {m for m, _, _ in junction_nodes(slug, b)}
    moved, dropped = 0, set()
    for j, n in enumerate(b["nodes"]):
        if not n.get("u"):
            continue
        idle = [i for i, p in enumerate(b["places"]) if p.get("t1") is not None and n["t"] > p["t1"]]
        if not idle:
            continue
        if j not in shared:
            keys = sorted(n["u"], key=lambda k: (len(k), k))
            shapes = [shape_of(b["geom"][n["u"][k]]) for k in keys]
            tree = shapely.STRtree(shapes)
            src = n.get("own_src", n["own"])
            src_n = [-1 if v is None else v for v in src]
            new = list(src_n)
            for i in idle:
                p = b["places"][i]
                pt = shapely.Point(p["lon"], p["lat"])
                hit = sorted(tree.query(pt, predicate="within"))
                if not hit:
                    near = sorted((shapes[q].distance(pt), q) for q in tree.query(pt.buffer(SNAP)) if shapes[q].distance(pt) <= SNAP)
                    hit = [q for d, q in near if d <= near[0][0] + 1e-9] if near else []
                hit = [q for q in hit if keys[q] == str(src_n[i])] or hit[:1]
                new[i] = int(keys[hit[0]]) if hit else -1
            ch = sum(a != c for a, c in zip(src_n, new))
            if ch:
                n["own_src"] = list(src)
                n["own"] = new
                moved += ch
        live = {v for v in n["own"] if v is not None and v >= 0}
        parents = {str(v) for k, v in n["pol"].items() if k != str(v)}
        gone = [k for k in n["pol"] if int(k) not in live and k not in n["u"] and k not in n.get("pu", {}) and k not in parents]
        if gone and "pol_src" not in n:
            n["pol_src"] = dict(n["pol"])                # 引擎读原来的政权表（core/engine/data.py 的 view），指纹不变
        for k in gone:
            n["pol"].pop(k, None)
            n.get("lab", {}).pop(k, None)
            n.get("seat", {}).pop(k, None)
            if "h" in n:
                n["h"] = [u for u in n["h"] if str(u) != k]
            for d in (n.get("en", {}).get("lab", {}),):
                d.pop(k, None)
            dropped.add(b["polities"][int(k)]["key"])
    if not moved and not dropped:
        return None
    return (f"670 年起退出分区的点按各节点画出来的疆域对齐归属（共 {moved} 个点次）" +
            (f"；有名无地的单位从节点里去掉：{'、'.join(sorted(dropped))}" if dropped else ""))


# ---------------- 换几何 ----------------
def node_when(n):
    """节点时间的写法（日志用）：按年的节点写年份，按月的写「年.月」"""
    return str(n["t"] // 12) if n.get("tp", "y") == "y" else f"{n['t'] // 12}.{n['t'] % 12 + 1}"


def drop_lost_seats(slug, b):
    """治所失守不画（2026-12 元明卷名称审查，各卷通用；宋元卷原在本卷第 1 段先做，2026-12 元明卷归属与点位修正起也改由这里统一处理）：某节点上，单位的治所点既不归这个单位，
    也不归它下属（各层）的单位（沿节点的 pol 逐层往上找：单位 → 所属政权，个别节点有三层，如单马令 → 阿瑜陀耶 → 东吁），这个单位的治所就算失守，
    从节点的 seat 里去掉；占领方自己以此城为治所的照画（那是占领方的 seat）。点归上级、归同一政权的兄弟单位也算失守。
    这一期已不在场的单位（不在节点的 pol 里，如秦汉卷前111 年以后的南越）留下的治所一并去掉，另记一句，不算失守。
    era.toml [seats] keep 列有意画在别处的治所（游牧君长寄居塞下、办事大臣驻在邻省的城等）：{unit, place[, owner][, from][, to][, note]}，
    都是键；owner 是这一点当时所归的单位（无主写「无主」），from、to 是节点年份（含），不写即不限；每一条至少要用上一处，用不上的报出来
    （免得例外清单过期）。
    返回 (记进 meta.overlay 的几句话（list），逐处清单 [(单位键, 点键, 归属单位键, 节点时间)], 用不上的例外)"""
    keep = era_toml(slug).get("seats", {}).get("keep", [])
    for e in keep:
        bad = set(e) - {"unit", "place", "owner", "from", "to", "note"}
        if bad or not {"unit", "place"} <= set(e):
            sys.exit(f"{slug}：era.toml [seats] keep 这一条写错了（键只能是 unit、place、owner、from、to、note，unit、place 必写）：{e}")
    P, PL = b["polities"], b["places"]
    used = [0] * len(keep)
    lost, ghost = [], []
    for n in b["nodes"]:
        seat = n.get("seat")
        if not seat:
            continue
        own, pol = n["own"], n.get("pol", {})
        here = set(pol) | {str(v) for v in pol.values()}
        y = n["t"] // 12
        for k in list(seat):
            if k not in here:
                ghost.append((P[int(k)]["key"], PL[seat[k]]["key"], node_when(n)))
                del seat[k]
                continue
            o = own[seat[k]]
            o = -1 if o is None else o
            ups, u = set(), o
            while u >= 0 and u not in ups:          # 治所点所归的单位及其各层上级（带环检测）
                ups.add(u)
                u = pol.get(str(u), u)
            if int(k) in ups:
                continue
            uk, pk, ok = P[int(k)]["key"], PL[seat[k]]["key"], (P[o]["key"] if o >= 0 else "无主")
            hit = [i for i, e in enumerate(keep) if e["unit"] == uk and e["place"] == pk and e.get("owner", ok) == ok
                   and e.get("from", -9999) <= y <= e.get("to", 9999)]
            if hit:
                for i in hit:
                    used[i] += 1
                continue
            lost.append((uk, pk, ok, node_when(n)))
            del seat[k]
    unused = ["{0}{{{1}}}".format(e["unit"], e["place"]) + "".join(f" {x}={e[x]}" for x in ("owner", "from", "to") if x in e)
              for e, c in zip(keep, used) if not c]

    def runs(items):
        groups = {}
        for *key, w in items:
            groups.setdefault(tuple(key), []).append(w)
        return groups
    out = []
    if lost:
        txt = "；".join(f"{uk}{{{pk}}}归{ok} {w[0]}" + (f"—{w[-1]}（{len(w)} 个节点）" if len(w) > 1 else "")
                       for (uk, pk, ok), w in runs(lost).items())
        out.append(f"治所失守不画 {len(lost)} 处：{txt}")
    if ghost:
        txt = "；".join(f"{uk}{{{pk}}} {w[0]}" + (f"—{w[-1]}（{len(w)} 个节点）" if len(w) > 1 else "")
                       for (uk, pk), w in runs(ghost).items())
        out.append(f"单位已不在场、治所不画 {len(ghost)} 处：{txt}")
    return out, lost, unused


def put_after(d, after, kv):
    """把 kv 的各键写进 d、放在 after 键之后（after 不在 d 里就放在最后），其余键的次序不变：
    source.json 里没有这些几何键，补上后与旧格式的次序一致，页面逐字节不变"""
    out = {}
    for k, v in d.items():
        if k in kv:
            continue
        out[k] = v
        if k == after:
            out.update(kv)
    if after not in d:
        out.update(kv)
    d.clear()
    d.update(out)


def apply(slug, b, strict=True, log=print):
    """把 b（v1 数据包，由 source.json 转出）的疆域填成引擎的。返回记进 meta.overlay 的一句话；era.toml 没写 geometry = "engine" 的卷则 None"""
    if not migrated(slug):
        return None
    import data as DA
    e = load(slug)
    why = None
    if e is None:
        why = f"缺 eras/{slug}/engine.json"
    elif [n["t"] for n in e["nodes"]] != [n["t"] for n in b["nodes"]]:
        why = "engine.json 的节点与本卷对不上"
    elif e["meta"].get("input") != DA.fingerprint(slug, b):
        why = "engine.json 不是按当前的归属算的（归属点、节点归属、引擎参数或外缘改过）"
    if why:
        if strict:
            sys.exit(f"{slug}：{why}，先运行 python run.py {slug} 重算疆域")
        log(f"    {slug}：{why}；这一遍先不带疆域")
        return None

    pool, seen = [], {}

    def put(rr):
        k = json.dumps(rr, separators=(",", ":"))
        if k not in seen:
            seen[k] = len(pool); pool.append(rr)
        return seen[k]

    J = {mine: (owner, theirs) for mine, owner, theirs in junction_nodes(slug, b)}
    notes = []
    for i, (n, en) in enumerate(zip(b["nodes"], e["nodes"])):
        owner, theirs = J.get(i, (None, None))
        if owner and not (migrated(owner) and path_of(owner).exists()):
            if strict:
                sys.exit(f"{slug}：{n['t'] // 12} 年衔接节点以{owner}为准，缺 eras/{owner}/engine.json，先运行 python run.py {owner}")
            log(f"    {slug}：{n['t'] // 12} 年衔接节点以{owner}为准，{owner}还没有 engine.json，这一遍先用本卷的")
            owner = None
        if "zb" in en:                                        # 区划界（汉末卷的州界）
            ext = n.setdefault("ext", {})
            ext["zb"], ext["zl"] = put(e["geom"][en["zb"]]), en["zl"]
        got = None
        if owner:                                             # 对方为准：范围内照搬对方
            try:
                got = merge_node(slug, b, i, e, owner, theirs)
            except Mismatch as x:
                msg = (f"{slug}：{n['t'] // 12} 年衔接节点，{owner}细分的各块与本卷的单位对不齐：{x}。多半是那一卷加减、改名了单位而本卷第 1 段"
                       f"没有重跑：python run.py {owner} {slug}；仍对不齐就改 eras/{slug}/content/ 里这一节点的单位与归属")
                if strict:
                    sys.exit(msg)
                log(f"    {msg}（这一遍先用本卷自己的）")      # 对方的 engine.json 可能还是改正以前算的：这一遍停了就没法重算
        if got:
            geoms, on, oe, ogid, split = got
            redo = {m for ms in split.values() for m in ms}       # 细分出来的单位：注记照引擎的取法重算
            # 对方的注记写法与本卷不同（战国卷按旧页面写：几处、面积按 0.05° 见方的格数）：照搬来的单位也按本卷的取法重算
            restyle = era_toml(owner).get("engine", {}).get("labels") != era_toml(slug).get("engine", {}).get("labels")
            u, ul = {}, {}
            for k, (g, a_in, a_out) in geoms.items():
                rr = rings_of(g)
                if not rr:
                    continue
                u[k] = put(rr)
                me = b["polities"][int(k)]
                okey = next((ou for ou, kk in oe["meta"]["keys"].items() if me["key"] == kk), None) \
                    or next((ou for ou, kk in oe["meta"]["keys"].items()
                             if ogid.get(kk) and ogid.get(kk) == gid_of().get(f"{slug}:{me['key']}")), None)
                L = on["ul"].get(okey) if a_in >= a_out and okey is not None else en["ul"].get(k)
                L = L or en["ul"].get(k) or (on["ul"].get(okey) if okey else None)
                if k in redo or (restyle and okey is not None and L is on["ul"].get(okey)):
                    L = engine_label(slug, b, g)
                if L:
                    ul[k] = L
            pu, pul = {}, {}
            members = {}
            for k, p in n["pol"].items():
                if k in geoms:
                    members.setdefault(str(p), []).append(k)
            import shapely
            opk = None
            for p, ks in sorted(members.items()):
                if len(ks) < 2 and ks[0] == p:
                    continue
                g = polys(shapely.union_all([geoms[k][0] for k in ks]))
                rr = rings_of(g)
                if rr:
                    pu[p] = put(rr)
                    big = max(ks, key=lambda k: geoms[k][0].area)
                    if p in split:
                        L = engine_label(slug, b, g)
                    else:
                        # 多半在对方范围内的政权：照搬对方同键政权的注记（同单位层），落在合并后的疆域以外的不用；多半在范围外的：用本卷的；
                        # 都没有再取面积最大的单位的。原先一律取最后这个：元明卷 1644 年的明（南明）面积最大的是奴儿干都司，注记落到黑龙江下游，
                        # 波兰立陶宛联邦落在波兰；隋唐卷 755 年的唐落在北庭
                        if opk is None:                   # 对方的政权表（键 → 序号）：多单位政权本身不直接占点，引擎结果的 keys 里没有
                            import legacy
                            opk = {q["key"]: str(j) for j, q in enumerate(legacy.bundle_of(owner)["polities"])}
                        op = opk.get(b["polities"][int(p)]["key"])
                        a_in, a_out = sum(geoms[k][1] for k in ks), sum(geoms[k][2] for k in ks)
                        L = (on["pul"].get(op) if op is not None else None) if a_in >= a_out else en["pul"].get(p)
                        if L and not g.contains(shapely.Point(L[0], L[1])):
                            L = None
                        L = L or ul.get(big)
                    if L:
                        pul[p] = L
            n["u"], n["ul"], n["pu"], n["pul"] = u, ul, pu, pul
            unit_lines(slug, b, n, put, pool)
            notes.append(f"{n['t'] // 12} 年衔接节点在{owner}的推算范围内照搬其引擎几何"
                         + "".join(f"，{b['polities'][int(p)]['n']}照搬外廓、内部按本卷 {len(ms)} 个单位细分" for p, ms in sorted(split.items())))
            continue
        n["u"] = {k: put(e["geom"][g]) for k, g in en["u"].items()}
        n["ul"] = dict(en["ul"])
        n["pu"] = {k: put(e["geom"][g]) for k, g in en["pu"].items()}
        n["pul"] = dict(en["pul"])
        ext = n.get("ext") or {}
        if "j" in ext:                                        # 秦郡（战国卷）：引擎把秦细分成的各块（zp）；环直接写在节点里
            ext["j"] = {k: e["geom"][g] for k, g in en.get("zp", {}).items()}
        unit_lines(slug, b, n, put, pool)
    RB, RE = (b.get("base") or {}).get("regions", []), e.get("regions", [])
    if len(RB) != len(RE) or any(len(R["groups"]) != len(E["groups"]) for R, E in zip(RB, RE)):
        sys.exit(f"{slug}：engine.json 的重要地域与本卷对不上，先运行 python run.py {slug} 重算疆域")
    byi = {it["i"]: it for it in b["items"]}
    for R, E in zip(RB, RE):                                  # 重要地域（燕云十六州）：范围线、分界线与注记换成引擎的
        put_after(R, "y1" if "y1" in R else "y0", {"rings": E["rings"]})
        for g, eg in zip(R["groups"], E["groups"]):
            put_after(g, "y0", {"lab": eg["lab"], "lines": eg["lines"]})
        put_after(byi[R["it"]], "members", {"anc": E["lab"][:2], "lab": E["lab"]})
    b["geom"] = pool
    return "疆域：统一引擎（eras/" + slug + "/engine.json）" + ("；" + "；".join(notes) if notes else "")
