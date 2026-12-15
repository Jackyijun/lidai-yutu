"""把 build/geo.json 与 content/ 的条目（连同 content/en/ 的英文）汇编成本卷的 source.json（单仓第 1 段的产物）。

  python src/assemble.py           严格：英文有缺译或过期就停下
  python src/assemble.py --draft   允许缺译（留空，不填中文）与过期

source.json 是旧版页面里内嵌的 GEO、DATA，不含疆域与配色：疆域由统一疆域引擎推算（本卷的 engine.json），
颜色由单仓的 global/palette.toml 定，新页面由单仓 core/web/ 生成（架构整理第三批起本卷不再出页面）。
"""
import json, sys, math
import config as C
import i18n
sys.path.insert(0, str(C.CONTENT))
import features as F
sys.path.insert(0, str(C.ROOT.parent.parent / "core" / "v1"))
import legacy

def dec(fl):
    x = y = 0; out = []
    for i in range(0, len(fl), 2):
        x += fl[i]; y += fl[i + 1]; out.append((x / 100, y / 100))
    return out
def plen(pts):
    return sum(math.hypot((b[0]-a[0])*math.cos(math.radians(a[1])), b[1]-a[1]) for a, b in zip(pts[:-1], pts[1:]))
def midpt(pts, f=0.5):
    L = plen(pts); acc = 0
    for a, b in zip(pts[:-1], pts[1:]):
        d = math.hypot((b[0]-a[0])*math.cos(math.radians(a[1])), b[1]-a[1])
        if acc + d >= L * f and d > 0:
            t = (L * f - acc) / d
            return [round(a[0] + (b[0]-a[0]) * t, 3), round(a[1] + (b[1]-a[1]) * t, 3)]
        acc += d
    return list(pts[len(pts)//2])

def make():
    """读 build/geo.json，生成全部条目。返回 (GEO, 条目列表)。"""
    GEO = json.load(open(C.BUILD / "geo.json", encoding="utf8"))
    own = GEO.pop("own")
    # 节点标题与概述以 features.py 为准，只改文字时 --html 即可生效
    txt = {y: (t, d) for y, t, d in F.SNAPS}
    eras = getattr(F, "SNAP_ERA", {})
    names = {k: nm for k, nm, *_ in F.STATES}
    for sn in GEO["snaps"]:
        sn["t"], sn["d"] = txt[sn["y"]]
        if sn["y"] in eras: sn["era"] = eras[sn["y"]]       # 年号栏：前841 以前只写王名，共和元年起写王年
        # 当年别名（如春秋称鲜虞者，战国称中山）：只记与本名不同的
        lab = {}
        for k, al in getattr(F, "STATE_ALIAS", {}).items():
            cur = None
            for y0, nm in al:
                if sn["y"] >= y0: cur = nm
            if cur and cur != names.get(k) and k in sn["live"]: lab[k] = cur
        del sn["live"]
        if lab: sn["lab"] = lab
    I = []
    def add(**k):
        k["i"] = len(I); I.append(k); return k

    for key, name, surname, prof in F.STATES:
        add(c="state", k=key, old=name, mod=surname, note=prof)
    for n, mod, lo, la, st, y0, y1, note in F.CAPITALS:
        add(c="capital", old=n, mod=mod, lon=lo, lat=la, st=st, y0=y0, y1=y1, note=note, tl=own[n + "@" + str(lo)])
    for n, mod, lo, la, y, yt, sides, cmd, note in F.BATTLES:
        add(c="battle", old=n, mod=mod, lon=lo, lat=la, y=y, yt=yt, sides=sides, cmd=cmd, note=note, tl=own[n + "@" + str(lo)])
    for n, mod, lo, la, note in F.PASSES:
        add(c="pass", old=n, mod=mod, lon=lo, lat=la, note=note, tl=own[n + "@" + str(lo)])
    for n, mod, lo, la, note in F.CITIES:
        add(c="city", old=n, mod=mod, lon=lo, lat=la, note=note, tl=own[n + "@" + str(lo)])
    for n, mod, lo, la, note in F.TOWNS:
        add(c="town", old=n, mod=mod, lon=lo, lat=la, note=note, tl=own[n + "@" + str(lo)])
    ev_end, ev_last = getattr(F, "EVENT_END", {}), getattr(F, "EVENT_LAST", set())   # 止年、存续（各卷事件审查）
    names = {r[0] for r in F.CULTURE}
    if set(ev_end) - names or set(ev_last) - names or ev_last - set(ev_end):
        sys.exit(f"content/features.py 的 EVENT_END / EVENT_LAST 有 CULTURE 里没有的条目，或存续的没写止年：{sorted((set(ev_end) | ev_last) - names) or sorted(ev_last - set(ev_end))}")
    for n, mod, lo, la, y, yt, note in F.CULTURE:
        c = add(c="culture", old=n, mod=mod, lon=lo, lat=la, y=y, yt=yt, note=note, tl=own[n + "@" + str(lo)])
        if n in ev_end:
            if ev_end[n] <= y:
                sys.exit(f"content/features.py EVENT_END「{n}」止年 {ev_end[n]} 不晚于起年 {y}")
            c["y1"] = ev_end[n]
        if n in ev_last:
            c["last"] = 1
    for n, mod, y, yt, note, pts in getattr(F, "WALLS", []):
        w = add(c="wall", old=n, mod=mod, y=y, yt=yt, note=note, geo=[[round(a, 3), round(b, 3)] for a, b in pts], anc=midpt(pts))
        if n in getattr(F, "WALL_END", {}):
            w["y1"] = F.WALL_END[n]
            w["note"] += f"秦统一后废弃（约前{-F.WALL_END[n]}，碣石刻辞“堕坏城郭……夷去险阻”）。"
    for n, zhi, mod, lo, la, y0, note in getattr(F, "JUN", []):
        add(c="jun", old=n if n == "内史" else (n if n.endswith("郡") else n + "郡"), zhi=zhi, mod=f"郡治 {zhi}（{mod}）", lon=lo, lat=la, y0=y0, k=n, note=note, tl=own["郡:" + n], alias=getattr(F, "JUN_ALIAS", {}).get(n, ""))
    for n, mod, y, yt, note, segs in getattr(F, "ROADS", []):
        longest = max(segs, key=plen)
        add(c="road", old=n, mod=mod, y=y, yt=yt, note=note, geo=[[[round(a, 3), round(b, 3)] for a, b in sg] for sg in segs], anc=midpt(longest))
    for n, mod, note, w, pts in F.RANGES:
        add(c="range", old=n, mod=mod, note=note, geo=[[round(a, 3), round(b, 3)] for a, b in pts], anc=midpt(pts))

    # 水系：按古名归并
    RIV_OVERRIDE = getattr(F, "RIV_OVERRIDE", None) or {
     "河": ("黄河（下游为战国故道）", "“四渎”之首，战国时单称“河”。下游与今迥异：大致经今浚县宿胥口北流，过内黄、馆陶、临清、德州、沧州，在今黄骅一带入渤海（据谭其骧考订，示意），是齐、赵、燕之间的界河。今河道（虚线）系后世多次改道形成。", [115.65, 36.85]),
     "江": ("长江", None, [114.6, 30.45]),
     "淮水": ("淮河", "“江淮河济”四渎之一。战国时淮河下游经淮阴独流入海，尚无洪泽湖；楚国东进的主轴。", [116.1, 32.45]),
     "治水": ("桑干河·永定河", "又称㶟水，流经代地与燕都蓟南。", None),
     "汉水": ("汉江", None, [111.8, 32.4]),
    }
    groups = {}
    for ri, r in enumerate(GEO["rivers"]):
        if not r.get("n"): continue
        groups.setdefault(r["n"], []).append(ri)
    for n, idxs in groups.items():
        rs = [GEO["rivers"][k] for k in idxs]
        mod = rs[0].get("m"); note = next((r.get("note") for r in rs if r.get("note")), "")
        longest = max((dec(r["p"]) for r in rs), key=plen)
        anc = midpt(longest)
        if n in RIV_OVERRIDE:
            m2, n2, a2 = RIV_OVERRIDE[n]
            mod = m2 or mod; note = n2 or note; anc = a2 or anc
        it = add(c="river", sub="river", old=n, mod=mod, note=note, anc=anc)
        for k in idxs: GEO["rivers"][k]["it"] = it["i"]
    for ci, cn in enumerate(GEO["canals"]):
        pts = dec(cn["p"])
        it = add(c="river", sub="canal", old=cn["n"], mod=cn["m"], note=cn["note"], anc=midpt(pts), **({"y": cn["y"]} if "y" in cn else {}))
        cn["it"] = it["i"]
    for n, mod, lo, la, rx, ry, note in F.MARSHES:
        add(c="river", sub="marsh", old=n, mod=mod, lon=lo, lat=la, rx=rx, ry=ry, note=note, anc=[lo, la])
    for lk in GEO["lakes"]:
        if lk["n"] is None: continue
        if any(x.get("sub") == "lake" and x["old"] == lk["n"] for x in I):
            lk["it"] = next(x["i"] for x in I if x.get("sub") == "lake" and x["old"] == lk["n"]); continue
        lake_notes = getattr(F, "LAKE_NOTES", None) or {"震泽": "即今太湖，又名具区，吴越之间。", "彭蠡泽": "今鄱阳湖前身（古彭蠡泽的范围与今湖不尽相同）。", "巢湖": "楚国江淮之间的大湖。", "洞庭": "《战国策》“楚南有洞庭、苍梧”，战国时湖面远小于后世。", "西海": "青海湖古称，羌人游牧之地。"}
        it = add(c="river", sub="lake", old=lk["n"], mod=lk["m"], note=lake_notes.get(lk["n"], ""), anc=lk["c"])
        lk["it"] = it["i"]
    for n, lo, la, y0, y1, note in F.PEOPLES:
        add(c="people", old=n, mod="", lon=lo, lat=la, y0=y0, y1=y1, note=note)
    # 考古学文化圈（考古层）：名, 年代文字, 起, 讫, 注记经纬, 注, 范围点列（手绘示意）
    for n, yt, y0, y1, lo, la, note, pts in getattr(F, "ARCH", []):
        add(c="arch", old=n, mod="", yt=yt, y0=y0, y1=y1, lon=lo, lat=la, note=note, geo=[[round(a, 3), round(b, 3)] for a, b in pts])
    return GEO, I


def merge(GEO, I, draft):
    """并入英文：条目 e{字段}，节点 te / she / de（短名中文为 sh），今省 ne。灭国表另在 content/falls.tsv（core/web/falls.py 读）。"""
    en, lock = i18n.load()
    us = i18n.units(I, GEO["snaps"], [p["n"] for p in GEO["prov"]], F.SNAP_SHORT, getattr(F, "ALLEGIANCE", {}))
    miss, stale, unreg = i18n.check(us, en, lock)
    if miss or stale or unreg:
        print(f"   英文：缺译 {len(miss)} · 过期 {len(stale)} · 未登记指纹 {len(unreg)}（python tools/i18n.py status 查看）")
        if not draft:
            for f, k, fld, zh in (miss + stale + unreg)[:12]:
                print(f"     {f} {k} {fld}：{zh[:40]}")
            sys.exit("英文不完整，构建停止。补译并 python tools/i18n.py lock 后重试；临时预览用 python run.py --html --draft")
    ok = lambda f, k, fld: en[f].get(k, {}).get(fld)
    for k, it in zip(i18n.item_keys(I), I):
        for fld in i18n.ITEM_FIELDS:
            v = ok("items", k, fld)
            if v and it.get(fld): it["e" + fld] = v
            elif draft and it.get(fld) is not None: it["e" + fld] = ""   # 预览：缺译处留空（同上）
    for s in GEO["snaps"]:
        y = str(s["y"])
        s["sh"] = F.SNAP_SHORT[s["y"]]            # 时间轴短名（旧版页面里 s 是疆域环）
        for fld, out in (("t", "te"), ("s", "she"), ("d", "de"), ("era", "erae")):
            if fld == "era" and not s.get("era"): continue
            v = ok("snaps", y, fld)
            if v: s[out] = v
            elif draft: s[out] = ""   # 预览：缺译处留空（不填中文，免得当成英文进全局表）
    for p in GEO["prov"]:
        v = ok("misc", "prov:" + p["n"], "n")
        if v: p["ne"] = v
    for s in GEO["snaps"]:
        le = {k: ok("misc", f"alias:{k}:{nm}", "n") for k, nm in s.get("lab", {}).items()}
        le = {k: v for k, v in le.items() if v}
        if le: s["labe"] = le
    # 共主着色：[[起年, "f" 服属（奉商、奉周）/ "z" 自立, 依据, 英文依据]]；共主是谁见 F.OVERLORD
    alleg = {}
    for k, segs in getattr(F, "ALLEGIANCE", {}).items():
        bad = [st for _, st, _ in segs if st not in ("奉周", "服属", "自立")]
        if bad:
            sys.exit(f"content/features.py ALLEGIANCE「{k}」：共主着色只认「奉周」「服属」「自立」，不认得 {'、'.join(bad)}")
        alleg[k] = [[y, "f" if st in ("奉周", "服属") else "z", why, ok("misc", f"alleg:{k}:{y}", "n") or ""] for y, st, why in segs]
    return alleg


if __name__ == "__main__":
    draft = "--draft" in sys.argv
    GEO, I = make()
    alleg = merge(GEO, I, draft)
    DATA = dict(items=I, states=[s[0] for s in F.STATES],
                kinds=getattr(F, "STATE_KIND", {}), p0=getattr(F, "PERIOD0", F.SNAPS[0][0] - 5), playms=getattr(F, "PLAY_MS", 1700))
    if alleg: DATA["alleg"] = alleg          # 没有共主着色的卷（史前）不写，v1 不出政权层
    DATA["overlord"] = F.OVERLORD            # 共主随年代换：[[起年, 共主键或 None]]（夏的节点没有共主）
    legacy.write_source(C.ROOT / "source.json", GEO, DATA)
    print(len(I), "items;", (C.ROOT / "source.json").stat().st_size // 1024, "KB → source.json")
