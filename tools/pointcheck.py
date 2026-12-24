# -*- coding: utf-8 -*-
"""逐节点核对各卷的归属点是否落在页面所画的、它所属单位的疆域里：python tools/pointcheck.py [卷短名 …] [--tol 公里] [--all]

读 build/v1/<卷>.json（页面用的就是这份：疆域已换成统一引擎的结果，衔接节点已照搬邻卷并对齐归属）。
每个节点、每个有归属的点：所属单位在这个节点画了疆域，就看点在不在里面；单位没有单独的疆域、画在上一层政权里的，看政权的疆域。
离疆域超过容差（缺省 3 km）的列出来。另列两样：领有归属点、在这个节点却没有画出疆域的单位（按本卷自己记的归属 own_src 查，对齐过的 own 里看不出来）；
细分的块（战国卷的秦郡）里不带治所、归属点、补点的飞块。
缺省只查城、州府等点（kind 不是 r 的）；
r 是只为推算疆域设的区域点，平滑、描界后落在界外几公里很常见，加 --all 才一起查（春秋、战国卷的点全是 r）。
当年不参与分区的点（v1 地点的 t0、t1，即 seeds.txt 的 ^年份、~年份；规则同 core/engine/data.py 的 view）不查。
v1 数据包还没有疆域（重算疆域之前先出的那一遍）时报错退出，免得「查了 0 个」被当成通过。
原民国卷 tools/verify.py（《规范-数据与构建》第三节的验收项）只查那一卷、读旧构建的 geo.json；这里各卷通用。只读，不改任何文件。
"""
import argparse
import json
import math
import sys
import tomllib
from collections import defaultdict
from pathlib import Path

import shapely
from shapely.geometry import Point, Polygon
from shapely.ops import nearest_points

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "core" / "v1"))
from registry import ERAS  # noqa: E402  卷表只在 core/v1/registry.py 写一份


def shape(b, gi, cache):
    """v1 的几何：每环首点绝对、其余相对，坐标 ×100；多环按奇偶规则叠（与页面填充一致）"""
    if gi not in cache:
        g = Polygon()
        for flat in b["geom"][gi]:
            x = y = 0
            pts = []
            for i in range(0, len(flat), 2):
                x += flat[i]
                y += flat[i + 1]
                pts.append((x / 100, y / 100))
            if len(pts) >= 3:
                g = g.symmetric_difference(polygonal(shapely.make_valid(Polygon(pts))))
        cache[gi] = g
    return cache[gi]


def polygonal(g):
    """make_valid 可能连带线、点（退化的环），只留面"""
    if g.geom_type in ("Polygon", "MultiPolygon"):
        return g
    parts = [x for x in getattr(g, "geoms", []) if x.geom_type in ("Polygon", "MultiPolygon")]
    return shapely.unary_union(parts) if parts else Polygon()


def km(a, b):
    """两点（经, 纬）的大圆距离，公里"""
    la1, lo1, la2, lo2 = map(math.radians, (a.y, a.x, b.y, b.x))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(min(1, math.sqrt(h)))


def year(t):
    y = t // 12
    return f"前{-y}" if y < 0 else str(y)


def flakes(slug, b):
    """细分的块（era.toml [engine] 的 sub；战国卷的秦郡，在节点 ext 的 j 里）里不带治所、归属点、补点（sub.extra）的飞块：
    {块键: [(月, 平方公里, 经, 纬), …]}，20 平方公里以下的不算"""
    sub = tomllib.loads((ROOT / "eras" / slug / "era.toml").read_text(encoding="utf8")).get("engine", {}).get("sub")
    out = defaultdict(list)
    for n in b["nodes"] if sub else []:
        at = [(p["lon"], p["lat"]) for p in b["places"] if n["t"] <= p.get("t1", n["t"]) and n["t"] >= p.get("t0", n["t"])]
        at += [(e[1], e[2]) for e in sub.get("extra", [])] + [(it["lon"], it["lat"]) for it in b["items"] if it.get("c") == sub["seats"]]
        at = shapely.points(at)
        for k, rings in n.get("ext", {}).get("j", {}).items():
            for g in shapely.get_parts(shape({"geom": [rings]}, 0, {})):
                c = g.centroid
                a = g.area * 111.2 ** 2 * math.cos(math.radians(c.y))
                if a > 20 and not shapely.contains(g, at).any():
                    out[k].append((n["t"], round(a), round(c.x, 1), round(c.y, 1)))
    return out


def check(slug, tol, all_kinds):
    b = json.load(open(ROOT / "build" / "v1" / f"{slug}.json", encoding="utf8"))
    P, U = b["places"], b["polities"]
    if not any(n.get("u") or n.get("pu") for n in b["nodes"]):
        sys.exit(f"{slug}：build/v1/{slug}.json 还没有疆域（重算疆域之前先出的那一遍？），先完整构建：python run.py {slug}")
    cache, bad, nogeo, n_checked = {}, defaultdict(list), defaultdict(list), 0
    for node in b["nodes"]:
        geo_u, geo_p, pol = node.get("u", {}), node.get("pu", {}), node.get("pol", {})
        idle = lambda p: (p.get("t1") is not None and node["t"] > p["t1"]) or (p.get("t0") is not None and node["t"] < p["t0"])   # 当年不参与分区的点
        for u in sorted({u for i, u in enumerate(node.get("own_src", node.get("own", []))) if u is not None and u >= 0 and not idle(P[i])}):
            if str(u) not in geo_u:
                nogeo[U[u]["key"]].append(node["t"])
        for i, u in enumerate(node.get("own", [])):
            if u is None or u < 0 or (P[i]["kind"] == "r" and not all_kinds):
                continue
            if idle(P[i]):                     # 退出的、还没开始的
                continue
            k = str(u)
            gi = geo_u.get(k)
            if gi is None:
                gi = geo_p.get(str(pol.get(k, k)))
            if gi is None:                     # 这个单位在本节点没画疆域（如只标注不填色的部族）：不查
                continue
            n_checked += 1
            p = Point(P[i]["lon"], P[i]["lat"])
            g = shape(b, gi, cache)
            if g.contains(p):
                continue
            d = km(p, nearest_points(g, p)[0]) if not g.is_empty else -1
            if d < 0 or d > tol:
                bad[(P[i]["key"], U[u]["key"])].append((node["t"], round(d, 1)))
    return n_checked, bad, nogeo, flakes(slug, b)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slugs", nargs="*", default=ERAS)
    ap.add_argument("--tol", type=float, default=3.0, help="容差，公里（缺省 3）")
    ap.add_argument("--all", action="store_true", help="连区域点（kind r）一起查")
    a = ap.parse_args()
    total = 0
    for slug in a.slugs:
        if slug not in ERAS:
            sys.exit(f"没有这一卷：{slug}（可选：{'、'.join(ERAS)}）")
        n, bad, nogeo, fly = check(slug, a.tol, a.all)
        total += len(bad) + len(nogeo) + len(fly)
        print(f"== {slug}：查了 {n} 个点次，落在本单位疆域外超过 {a.tol:g} km 的 {len(bad)} 个点"
              + ("（本卷的点全是区域点，加 --all 才查）" if n == 0 and not a.all else ""))
        for (key, unit), v in sorted(bad.items(), key=lambda kv: (-len(kv[1]), kv[0])):
            t, d = v[0]
            far = "该单位疆域为空" if d < 0 else f"偏 {d} km"
            print(f"   {key} → {unit}：{len(v)} 个节点，如 {year(t)}（{far}）")
        for unit, v in sorted(nogeo.items()):
            print(f"   {unit}：领有归属点，却没有画出疆域（{len(v)} 个节点，如 {year(v[0])}）")
        for k, v in sorted(fly.items()):
            t, sq, lon, lat = v[0]
            print(f"   {k}：有不带治所、归属点的飞块（{len({x[0] for x in v})} 个节点，如 {year(t)} 在 {lon}, {lat}，约 {sq} 平方公里）")
    sys.exit(1 if total else 0)


if __name__ == "__main__":
    main()
