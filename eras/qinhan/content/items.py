# -*- coding: utf-8 -*-
"""条目：都城、战役、事件、诸族、关隘、长城、道路、行军路线（山川、运河、古道、汉末已有的关隘取自 geodata/base.json）。

行军路线另出底图图层 routes（与隋唐、民国卷同一格式）。

日期一律写纪年年（+月），与节点一样按通鉴纪年换成月序号。"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from nodes import t_of  # noqa: E402
from items_data import CAPITALS, BATTLES, EVENTS, EVENT_END, EVENT_YT, EVENT_LAST, PEOPLES, PASSES, PASS_YRS, WALLS, ROUTES, PHYS_NEW, PHYS_MAJOR, BASE_EDIT  # noqa: E402


def ylab(y, en=False):
    if en:
        return f"{-y} BC" if y < 0 else (f"AD {y}" if y < 1000 else str(y))
    return f"前{-y}" if y < 0 else str(y)


def ytext(a, b=None, en=False):
    if b is None or b == a:
        return ylab(a, en)
    return f"{ylab(a, en)}–{ylab(b, en)}" if en else f"{ylab(a)}—{ylab(b)}"


def span_t(sp):
    """都城年段 → [起, 止) 月序号。(起年, 止年) 取整年；(起年, 月, 止年, 月) 精确到月，止月那个月起已不是都城"""
    if len(sp) == 4:
        return [t_of(sp[0], sp[1]), t_of(sp[2], sp[3])]
    a, b = sp
    if b is None or b >= 184:                      # 到卷末（184 年）仍在的：止于卷末之后，末节点（184 年十二月）也算在内
        b = 185
    return [t_of(a, 1 if a > -104 else 10), t_of(b, 12 if b >= -104 else 9)]


def build(base, SEEDS, UK, zg_items):
    items = []

    def add(o):
        o["i"] = len(items)
        items.append(o)
        return o

    bmap = {}                                      # 底图条目序号 → 本卷条目序号（删去的为 None），底图图层的 it 据此改
    regeo = {}                                     # 本卷条目序号 → 改画的线（经纬点）
    for it in base["items"]:
        ed = BASE_EDIT.get(it["old"], {})
        if ed is None:
            bmap[it["i"]] = None
            continue
        o = {k: v for k, v in it.items() if k != "i"}
        o["e"] = dict(o.get("e") or {})
        for k in ("old", "note"):
            if k in ed:
                o[k] = ed[k]
            if "e" + k in ed:
                o["e"][k] = ed["e" + k]
        if "yrs" in ed:                            # 关隘起止
            o["yrs"] = [span_t(sp) for sp in ed["yrs"]]
            if ed.get("yo"):
                o["yo"] = 1
        bmap[it["i"]] = add(o)["i"]
        if "geo" in ed:
            regeo[bmap[it["i"]]] = ed["geo"]
    for (c, sub, old, en_old, geo, anc, mod, en_mod, note, en_note) in PHYS_NEW:
        o = dict(c=c, old=old, mod=mod, note=note, major=old in PHYS_MAJOR, anc=anc, e=dict(old=en_old, mod=en_mod, note=en_note))
        if sub:
            o["sub"] = sub
        if geo:
            o["geo"] = geo
        add(o)
    # 都城
    near = lambda lon, lat: next((i for i, s in enumerate(SEEDS) if "a" not in s and abs(s["lon"] - lon) < .15 and abs(s["lat"] - lat) < .15), None)
    for (old, en_old, unit, lon, lat, spans, mod, en_mod, note, en_note) in CAPITALS:
        o = dict(c="capital", old=old, mod=mod, note=note, lon=lon, lat=lat, st=UK[unit],
                 yrs=[span_t(sp) for sp in spans],
                 e=dict(old=en_old, mod=en_mod, note=en_note))
        at = near(lon, lat)
        if at is not None:
            o["at"] = at
        add(o)
    for (old, en_old, lon, lat, y, m, sides, en_sides, cmd, en_cmd, mod, en_mod, note, en_note) in BATTLES:
        add(dict(c="battle", old=old, mod=mod, note=note, lon=lon, lat=lat, y=t_of(y, m or 6), yt=ytext(y), sides=sides, cmd=cmd,
                 e=dict(old=en_old, mod=en_mod, note=en_note, yt=ytext(y, en=True), sides=en_sides, cmd=en_cmd)))
    names = {r[0] for r in EVENTS}
    if set(EVENT_END) - names or set(EVENT_YT) - names or not EVENT_LAST <= set(EVENT_END):
        sys.exit(f"items_data.py 的 EVENT_END / EVENT_YT / EVENT_LAST 与 EVENTS 对不上，或存续的没写止年：{sorted((set(EVENT_END) | set(EVENT_YT) | EVENT_LAST) - names)} {sorted(EVENT_LAST - set(EVENT_END))}")
    for (old, en_old, lon, lat, y, m, mod, en_mod, note, en_note) in EVENTS:
        y1 = EVENT_END.get(old)                    # 止年（各卷事件审查）：跨期的事年代写起讫；存续的东西年代照写起年
        zh_yt, en_yt = EVENT_YT.get(old) or ((ytext(y), ytext(y, en=True)) if y1 is None or old in EVENT_LAST else (ytext(y, y1), ytext(y, y1, en=True)))
        o = dict(c="event", old=old, mod=mod, note=note, lon=lon, lat=lat, y=t_of(y, m or 6), yt=zh_yt,
                 e=dict(old=en_old, mod=en_mod, note=en_note, yt=en_yt))
        if y1 is not None:
            if y1 <= y:
                sys.exit(f"items_data.py EVENT_END「{old}」止年 {y1} 不晚于起年 {y}")
            o["y1"] = t_of(y1, 12 if y1 >= -104 else 9)   # 止年整年都算（太初以前年终九月），与 PEOPLES 一样
        if old in EVENT_LAST:
            o["last"] = 1
        add(o)
    for (old, en_old, lon, lat, a, b, note, en_note) in PEOPLES:
        add(dict(c="people", old=old, mod="", note=note, lon=lon, lat=lat, y0=t_of(a, 1 if a > -104 else 10),
                 y1=t_of(b, 12 if b >= -104 else 9), e=dict(old=en_old, note=en_note)))
    for (old, en_old, lon, lat, mod, en_mod, note, en_note) in PASSES:
        o = dict(c="pass", old=old, mod=mod, note=note, lon=lon, lat=lat, e=dict(old=en_old, mod=en_mod, note=en_note))
        if old in PASS_YRS:                        # 起止：前端只在年段内画，信息栏写年段
            spans, approx = PASS_YRS[old]
            o["yrs"] = [span_t(sp) for sp in spans]
            if approx:
                o["yo"] = 1
        add(o)
    # 长城、驰道直道：战国卷的取过来，汉塞新画
    for it in zg_items:
        if not ((it["c"] == "wall" and it.get("y1") is None) or it["c"] == "road"):
            continue
        add(dict(c="road", sub="wall" if it["c"] == "wall" else "road", old=it["old"], mod=it["mod"], note=it["note"],
                 geo=it["geo"], anc=it["anc"], major=True, y=t_of(int(it["y"]), 9),
                 e=dict(old=it.get("eold", ""), mod=it.get("emod", ""), note=it.get("enote", ""))))
    for (old, en_old, geo, y, mod, en_mod, note, en_note) in WALLS:
        add(dict(c="road", sub="wall", old=old, mod=mod, note=note, geo=geo, anc=geo[len(geo) // 2], major=True, y=t_of(y, 9),
                 e=dict(old=en_old, mod=en_mod, note=en_note)))
    # 行军路线：条目 + 底图 routes（每点 [经, 纬, 月序号, 地名, 精度]），前端按节点画出已走过的一段
    routes = []
    for R in ROUTES:
        pts, pe = [], []
        for (n, ne, lon, lat, y, m) in R["pts"]:
            pts.append([lon, lat, t_of(y, m), n, "m" if m else "y"])
            pe.append(ne)
        # 折点（无名）取下一个有名点的日期，保证每段的到达时间都有名可查
        for j in range(len(pts) - 2, -1, -1):
            if not pts[j][3]:
                pts[j][2], pts[j][4] = pts[j + 1][2], pts[j + 1][4]
        ys = [y for (_, _, _, _, y, _) in R["pts"]]
        it = add(dict(c="route", old=R["name"], mod="", note=R["note"], y=pts[0][2], y1=pts[-1][2], yt=ytext(ys[0], ys[-1]),
                      anc=pts[len(pts) // 2][:2], e=dict(old=R["en"], note=R["note_en"], yt=ytext(ys[0], ys[-1], en=True))))
        routes.append(dict(it=it["i"], pts=pts, pe=pe))
    return items, {"routes": routes, "base_map": bmap, "regeo": regeo}
