# -*- coding: utf-8 -*-
"""汉末三国形势图 · 数据构建（单仓第 1 段）。

读 content/ 的史料与 geodata/ 的底图，写出 build/geo.json（底图、各节点归属与州块）与 build/data.json（条目与说明），
再由 src/assemble.py 汇编成本卷的 source.json。

疆域与州界不在这里算：由统一疆域引擎按各节点的归属推算（单仓 core/engine/，结果在本卷的 engine.json）；州界按这里
逐节点写出的各点州块（节点的 zn）分块描出，州的划法见下面「郡与州」，各点的州写在 content/seeds.py；各点的可达倍数
也写在 content/seeds.py，引擎直接读。颜色由单仓的 global/palette.toml 定。本卷原来的代价栅格、多源最短路、覆盖图描界
（src/terrain.py）2026-11 架构整理第三批起退役，原 src/zhou.py 第五批并进这里。
"""
import json, sys
from collections import Counter
from shapely.geometry import Polygon

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import config as C
sys.path.insert(0, str(C.CONTENT))
from seeds import SEEDS
from units import UNITS
from nodes import NODES
import items as I

UK = {u["k"]: i for i, u in enumerate(UNITS)}
SI = {s["id"]: i for i, s in enumerate(SEEDS)}
assert len(SI) == len(SEEDS), "种子 id 重复"
HATCH = {"公孙氏", "士燮", "张鲁", "黑山"}       # 名义臣属、实则自立（斜线）


# ================================================================ 郡与州
JUN = {s["id"]: s for s in SEEDS if s["t"] == "z"}
_G = {op[1] for nd in NODES for op in nd["ops"] if op[0] == "G"}      # 部族点的组名
_bad = [s["id"] for s in SEEDS if s["t"] != "z" and s["j"] not in JUN and s["j"] not in _G]
assert not _bad, ("content/seeds.py：所属郡（部族组）写错", _bad)
FOLLOW = {i: sorted(s["sui"], reverse=True) for i, s in enumerate(SEEDS) if s.get("sui")}      # 跟着别的点归谁的点
_bad = [(SEEDS[i]["id"], k) for i, v in FOLLOW.items() for _, k in v if k not in SI or SEEDS[SI[k]].get("sui")]
assert not _bad, ("content/seeds.py、hanxian.tsv：跟着走的那个点不存在，或它自己也跟着别的点", _bad)
ZHOU_STATES = ("汉", "曹", "刘备", "孙", "晋")   # 州界只在这几个政权内部画；220 年前别的政权的郡国并入汉的州块


def jun_of(s):
    """点所属的郡国：郡国点就是它自己，城邑、参考点取 j（部族点没有）"""
    return s["id"] if s["t"] == "z" else (s["j"] if s["j"] in JUN else None)


def zhou_han(s):
    """东汉的州"""
    j = jun_of(s)
    return JUN[j]["j"] if j else None


def zhou_of(s, y, owner_k):
    """某年某地属哪个州：220 年前用东汉十三州；220 年起蜀汉治下（到 263 年）都算益州，吴治下按 wu，其余（魏、晋）按 wei，
    265 年以后先看 jin（晋，太康十九州），没写才看 wei。三项都可以写一个州名，或 [(起年, 州)]，起年以前算没写
    （jin 没到起年的随 wei，如 269 年才置的秦州）。点自己写了就用点的，否则用所属郡国的，都没写用东汉的州
    （各点的 wei、jin、wu 见 content/seeds.py；郡国点的 here 只管郡治这一点）"""
    j = jun_of(s)
    if not j: return None
    J = JUN[j]; han = J["j"]

    def of(*ks):
        for d in (s.get("here") or {}, s, J):
            for k in ks:
                v = d.get(k)
                z = v if isinstance(v, str) else next((z for y0, z in sorted(v or [], reverse=True) if y >= y0), None)
                if z: return z
    if y < 220: return han
    if y < 265 and owner_k == "刘备": return "益州"
    if owner_k == "孙": return of("wu") or han
    return (of("wei") if y < 265 else of("jin", "wei")) or han


def zone_of(s, y, unit, polity, kind):
    """统一引擎按「诸侯 × 州」分块描州界：某年某点所在的州块「州|政权」；部族、弃地、不属郡国的点为 None。
    黑山军占的太行山脊，武安以北连成一条（黑山2—6 和跟着它们走的上艾、沾县、井陉等县点），跨并、冀两州，整条算冀州，免得按州切成几截；南头不相连的两处照本郡。
    写进各节点的 zn（source.json → v1 节点的 zone），引擎照它分块"""
    if not unit or kind in ("tribe", "waste"):
        return None
    zh = "冀州" if unit == "黑山" and s["id"] not in ("黑山0", "黑山1") else zhou_of(s, y, unit)
    if not zh:
        return None
    return zh + "|" + (polity if polity in ZHOU_STATES else ("汉" if y < 220 else polity))


# ================================================================ 归属
def seeds_in(kind, key):
    out = []
    for i, s in enumerate(SEEDS):
        if kind == "Z" and zhou_han(s) == key: out.append(i)
        elif kind == "J" and jun_of(s) == key: out.append(i)
        elif kind == "G" and s["j"] == key: out.append(i)
        elif kind == "ID" and s["id"].startswith(key): out.append(i)
        elif kind == "C" and s["id"] == key: out.append(i)
    if not out: raise KeyError(f"nodes.py：{kind} {key} 没有匹配的种子")
    return out

def ownership():
    """逐节点执行 nodes.py 的操作，得到每个种子归哪个单位、单位属哪个政权。"""
    state = [None] * len(SEEDS)
    pol, lab, seat = {}, {}, {}
    out = []
    for nd in NODES:
        y = nd["y"]
        for op in nd["ops"]:
            if op[0] == "ALL":
                for i, s in enumerate(SEEDS):
                    if jun_of(s): state[i] = op[1]
            elif op[0] == "REPL":
                state = [op[2] if x == op[1] else x for x in state]
                if op[1] in seat: seat[op[2]] = seat.get(op[2], seat[op[1]])
            else:
                kind, key, u = op
                for i in seeds_in(kind, key):
                    if kind == "C" and (k := next((k for y0, k in FOLLOW.get(i, ()) if y >= y0), None)):
                        raise SystemExit(f"nodes.py {y} 年：「{key}」这时跟着「{k}」走（hanxian.tsv「汉末」一栏、seeds.py 的 sui），单写的归属不起作用")
                    state[i] = u
        if y >= 192:        # 林邑自 192 年立国
            state[SI["象林"]] = "林邑"; state[SI["林邑南"]] = "林邑"
        for i, v in FOLLOW.items():   # 跟着别的点走的，等这个节点都改完再照抄
            k = next((k for y0, k in v if y >= y0), None)
            if k: state[i] = state[SI[k]]
        pol.update(nd["pol"]); lab.update(nd["lab"]); seat.update(nd["seat"])
        own = [None if s.get("a") and not s["a"][0] <= y < s["a"][1] else k for s, k in zip(SEEDS, state)]      # 这一年不参与分区的点不算
        present = sorted(set(x for x in own if x), key=lambda k: UK[k])
        P = {k: pol.get(k) or UNITS[UK[k]].get("pol") or k for k in present}
        keys = sorted(set(present) | set(P.values()), key=lambda k: UK[k])
        out.append(dict(nd=nd, own=own, pol=P, lab={k: lab[k] for k in keys if k in lab},
                        seat={k: seat[k] for k in present if k in seat}))
    return out


# ================================================================ 节点
def dec(flat):
    """差分编码（经纬度 ×100 取整）→ 点列"""
    out = []; x = y = 0
    for i in range(0, len(flat), 2):
        x += flat[i]; y += flat[i + 1]; out.append((x / 100, y / 100))
    return out


def enc(pts):
    """点列 → 差分编码"""
    out = []; px = py = 0
    for lo, la in pts:
        X = int(round(lo * 100)); Y = int(round(la * 100))
        out += [X - px, Y - py]; px, py = X, Y
    return out


def zhou_names():
    """各节点有郡国落在其中的州（按上面 zhou_of 的划法；部族、弃地不算）：州名注记由统一引擎标，英文要先备齐"""
    names = set()
    for r in ownership():
        y = r["nd"]["y"]
        for i, k in enumerate(r["own"]):
            if k and UNITS[UK[k]]["kind"] not in ("tribe", "waste"):
                z = zhou_of(SEEDS[i], y, k)
                if z: names.add(z)
    return sorted(names)


def node_rows():
    """各节点的归属、所属政权、别名、治所、斜线（疆域由统一引擎按这些推算）"""
    snaps = []
    for r in ownership():
        nd, own = r["nd"], r["own"]; y = nd["y"]
        snaps.append(dict(y=y, era=nd["era"], era2=nd["era2"], t=nd["t"], d=nd["d"],
                          own=[UK[x] if x else -1 for x in own],
                          pol={UK[k]: UK[p] for k, p in r["pol"].items()},
                          lab={UK[k]: v for k, v in r["lab"].items() if v != UNITS[UK[k]]["n"]},
                          seat={UK[k]: SI[v] for k, v in r["seat"].items()},
                          h=[UK[k] for k in r["pol"] if k in HATCH or (k == "南匈奴" and r["pol"][k] == "汉")],   # 184 年南匈奴内属于汉
                          zn=[zone_of(SEEDS[i], y, k, r["pol"][k], UNITS[UK[k]]["kind"]) if k else None for i, k in enumerate(own)]))
        print(f"   {y:>4}  {len(set(x for x in own if x)):>2} 单位", flush=True)
    return snaps


# ================================================================ 条目
def build_items(base):
    TIT = {int(k): v for k, v in base["items"].items()}
    items = []
    def add(d):
        d["i"] = len(items); items.append(d); return d["i"]

    river_map = {}
    for i0 in sorted(TIT):
        it = TIT[i0]
        if it["c"] != "river": continue
        if it["old"] in I.DROP_LAKES: river_map[i0] = None; continue
        d = dict(c="river", sub=it["sub"], old=it["old"], mod=it["mod"], note="", major=it.get("major") or False)
        if it["old"] in I.RIVER_RENAME:
            o, m, n, mj = I.RIVER_RENAME[it["old"]]
            d.update(old=o, mod=m, note=n)
            if mj is not None: d["major"] = mj
        for k in ("anc", "lon", "lat", "rx", "ry"):
            if k in it: d[k] = it[k]
        river_map[i0] = add(d)
    for (o, m, lon, lat, rx, ry, n) in I.NEW_MARSHES:
        add(dict(c="river", sub="marsh", old=o, mod=m, note=n, major=False, lon=lon, lat=lat, rx=rx, ry=ry))
    new_river_lines = []
    JI = next(i for i in items if i.get("old") == "济水")["i"]
    for (o, m, line, k, anc, n) in I.NEW_RIVERS:
        if o == "济水（上游）":
            new_river_lines.append(dict(k=k, p=enc(line), it=JI)); continue
        idx = add(dict(c="river", sub="river", old=o, mod=m, note=n, major=False, anc=anc))
        new_river_lines.append(dict(k=k, p=enc(line), it=idx))

    canals_geo = []
    for (o, m, line, y0, anc, n) in I.CANALS:
        idx = add(dict(c="canal", old=o, mod=m, note=n, anc=anc, y0=y0))
        canals_geo.append(dict(p=enc(line), it=idx, y0=y0))
    for c in base["canals"]:
        old = TIT[c["it"]]["old"]
        if old in I.CANAL_KEEP:
            o, m, y0, n = I.CANAL_KEEP[old]
            idx = add(dict(c="canal", old=o, mod=m, note=n, anc=TIT[c["it"]]["anc"], y0=y0))
            canals_geo.append(dict(p=c["p"], it=idx, y0=y0))

    for i0 in sorted(TIT):
        it = TIT[i0]
        if it["c"] != "range": continue
        d = dict(c="range", old=it["old"], mod=it["mod"], note="", geo=it["geo"], anc=it["anc"], major=it.get("major") or False)
        if it["old"] in I.RANGE_RENAME:
            o, m, n, mj = I.RANGE_RENAME[it["old"]]
            d.update(old=o, mod=m, note=n, major=mj)
        add(d)
    for (o, m, geo, anc, mj, n) in I.NEW_RANGES:
        add(dict(c="range", old=o, mod=m, note=n, geo=geo, anc=anc, major=mj))

    DES = {"大流沙": ("流沙", "塔克拉玛干沙漠"), "大碛": ("大漠（瀚海）", "戈壁"), "普纳沙": ("毛乌素沙地", "毛乌素沙地")}
    DES_DROP = {"普纳沙"}      # 毛乌素沙地：大片流沙唐中后期（822 年首见记载）才出现，本卷不画
    desert_map = {}
    for i0 in sorted(TIT):
        it = TIT[i0]
        if it["c"] != "desert" or it["old"] in DES_DROP: continue
        o, m = DES.get(it["old"], (it["old"], it["mod"]))
        desert_map[i0] = add(dict(c="desert", old=o, mod=m, note="", anc=it["anc"]))

    for (o, m, geo, anc, n) in I.ROADS:
        add(dict(c="road", old=o, mod=m, note=n, geo=geo, anc=anc, major=True))
    for (o, m, lon, lat, st, yrs, at, n) in I.CAPITALS:
        add(dict(c="capital", old=o, mod=m, note=n, lon=lon, lat=lat, st=UK[st], yrs=yrs, at=SI[at]))
    for (o, m, lon, lat, y, yt, sides, cmd, n) in I.BATTLES:
        add(dict(c="battle", old=o, mod=m, note=n, lon=lon, lat=lat, y=y, yt=yt, sides=sides, cmd=cmd))
    for (o, m, lon, lat, n) in I.PASSES:
        add(dict(c="pass", old=o, mod=m, note=n, lon=lon, lat=lat))
    ev_end, ev_last = getattr(I, "EVENT_END", {}), getattr(I, "EVENT_LAST", set())   # 止年、存续（各卷事件审查）
    assert not (set(ev_end) - {r[0] for r in I.EVENTS}) and ev_last <= set(ev_end), ("EVENT_END / EVENT_LAST 与 EVENTS 对不上，或存续的没写止年", sorted((set(ev_end) | ev_last) - {r[0] for r in I.EVENTS}), sorted(ev_last - set(ev_end)))
    for (o, m, lon, lat, y, yt, n) in I.EVENTS:
        d = dict(c="event", old=o, mod=m, note=n, lon=lon, lat=lat, y=y, yt=yt)
        if o in ev_end:
            assert ev_end[o] > y, ("止年要晚于起年", o)
            d["y1"] = ev_end[o]
        if o in ev_last:
            d["last"] = 1
        add(d)
    for (o, lon, lat, y0, y1, n) in I.PEOPLE:
        add(dict(c="people", old=o, mod="", note=n, lon=lon, lat=lat, y0=y0, y1=y1))

    rivers = []
    for r in base["rivers"]:
        it = r.get("it")
        if it is not None:
            if river_map.get(it) is None: continue
            r = dict(r, it=river_map[it])
        rivers.append(r)
    rivers += new_river_lines
    lakes = []
    for l in base["lakes"]:
        it = l.get("it")
        if it is not None and river_map.get(it) is None: continue
        c = Polygon(dec(l["r"])).centroid
        if any(abs(c.x - a) < 0.15 and abs(c.y - b) < 0.15 for a, b in I.DROP_LAKE_RINGS): continue
        if it is None and 108.6 < c.x < 109.1 and 40.8 < c.y < 41.1: continue   # 乌梁素海（近代形成）
        lakes.append(dict(l, it=river_map[it]) if it is not None else l)
    deserts = [dict(d, it=desert_map[d["it"]]) for d in base["deserts"] if d["it"] in desert_map]
    return items, dict(rivers=rivers, lakes=lakes, canals=canals_geo, deserts=deserts)


# 郡国治所在地图上标城名，郡名放进提示框
CITY = {"河南尹": "洛阳", "京兆尹": "长安", "魏郡": "邺", "南阳郡": "宛", "南郡": "江陵", "蜀郡": "成都", "广汉郡": "雒", "巴郡": "江州",
        "东郡": "濮阳", "东海郡": "郯", "汉阳郡": "冀", "陇西郡": "狄道", "武都郡": "下辨", "武威郡": "姑臧", "太原郡": "晋阳", "涿郡": "涿",
        "广阳郡": "蓟", "辽东郡": "襄平", "齐国": "临淄", "山阳郡": "昌邑", "济阴郡": "定陶", "梁国": "睢阳", "陈国": "陈", "鲁国": "鲁",
        "安平国": "信都", "赵国": "邯郸", "勃海郡": "南皮", "南海郡": "番禺", "吴郡": "吴", "彭城国": "彭城", "下邳国": "下邳", "广陵郡": "广陵",
        "平原郡": "平原", "陈留郡": "陈留", "弘农郡": "弘农", "河内郡": "怀", "长沙郡": "临湘", "交趾郡": "龙编", "苍梧郡": "广信", "汉中郡": "南郑",
        "丹阳郡": "宛陵", "会稽郡": "山阴", "豫章郡": "南昌", "九江郡": "阴陵", "庐江郡": "舒", "颍川郡": "阳翟", "汝南郡": "平舆", "河东郡": "安邑"}

def build_seeds():
    out = []
    for s in SEEDS:
        d = dict(id=s["id"], n=s["n"], mod=s["mod"], lon=s["lon"], lat=s["lat"], t=s["t"])
        if s["id"] in CITY:
            d["n"] = CITY[s["id"]]; d["jn"] = s["n"]
            if s.get("nm"): d["jnm"] = s["nm"]
        elif s.get("nm"): d["nm"] = s["nm"]
        if s.get("note"): d["note"] = s["note"]
        if s.get("loc"): d["global"] = False        # 只为分区补的点不进全局地点表
        if s.get("a"): d["a"] = list(s["a"])        # 参与分区的年段 [起, 止)
        out.append(d)
    return out



def main():
    base = json.load(open(C.GEODATA / "base.json", encoding="utf8"))
    items, layers = build_items(base)
    snaps = node_rows()
    GEO = dict(land=base["land"], prov=base["prov"], border=base["border"], **layers,
               snaps=snaps, regions=[], ext=[72.0, 136.0, 15.5, 55.0], first=C.FIRST_YEAR)
    GEO["zhou"] = zhou_names()                  # 给 i18n 配州名英文（GEO.zhoue）用，汇编 source.json 时去掉
    DATA = dict(units=[dict(k=u["k"], n=u["n"], kind=u["kind"], note=u["note"], **({"x": 1} if u.get("x") else {})) for u in UNITS],
                seeds=build_seeds(), items=items)
    C.BUILD.mkdir(exist_ok=True)
    dump = lambda o, p: open(p, "w", encoding="utf8").write(json.dumps(o, ensure_ascii=False, separators=(",", ":")))
    dump(GEO, C.BUILD / "geo.json"); dump(DATA, C.BUILD / "data.json")
    print(f"   {len(snaps)} 个节点 · {len(items)} 条目 · {len(SEEDS)} 个郡国城邑点 · {len(UNITS)} 个政权诸侯部族")
    print("   " + " ".join(f"{k} {v}" for k, v in Counter(i['c'] for i in items).most_common()))


if __name__ == "__main__":
    main()
