# -*- coding: utf-8 -*-
"""秦汉形势图：史料 → 旧格式 GEO / DATA（build/geo.json、data.json），再由 src/assemble.py 汇编成本卷的 source.json。

  python src/build.py          出归属、文字、条目与底图；不出疆域

疆域不在这里算（2026-11 元明清第 0 批起）：同其余各卷，由统一引擎按 v1 里的归属推算，存为 eras/qinhan/engine.json，
生成 v1 时换进去（core/v1/engine_geom.py）。首尾两个节点照 global/junctions.toml 照搬邻卷：前212 以战国卷末节点为准，
184 以汉末卷首节点为准；邻卷的秦、汉是一块，本卷是各郡国，照搬外廓、内部按本卷的郡国细分（engine_geom 的 split_block）。
郡界、郡名（节点 ext 的 zb、zl）也在那里按画出来的郡国出（era.toml [engine] unit_lines）。这里只照搬邻卷衔接节点的文字。
颜色由单仓的 global/palette.toml 定。时间一律是月序号 t = 年 × 12 + 月 − 1（年按夏正，见 README「纪年」）。
"""
import json
import sys
import tomllib
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C  # noqa: E402
sys.path.insert(0, str(C.REPO / "core" / "v1"))
import legacy  # noqa: E402
sys.path.insert(0, str(C.ROOT))
sys.path.insert(0, str(C.CONTENT))
import jun as J, seeds as SD, units as UN, nodes as ND, items as IT, en_names as EN, qinjun as QJ  # noqa: E402,E401

INF = -10 ** 6


# ================================================================ 工具
def enc(pts):
    out, lx, ly, prev = [], 0, 0, None
    for a, b in pts:
        x, y = int(round(a * 100)), int(round(b * 100))
        if (x, y) == prev:
            continue
        out += [x, y] if prev is None else [x - lx, y - ly]
        lx, ly, prev = x, y, (x, y)
    return out


def tl_at(tl, t):
    """沿革 [(年, 值)] 在月序号 t 时的值；年按夏正年的正月起算"""
    v = None
    for y, val in tl:
        if y == INF or t >= y * 12:
            v = val
    return v


def yr_label(t, tp="y"):
    """月序号 → 显示用的（纪年年, 月）：太初（前104）以前十月至十二月记在下一年（以十月为岁首）"""
    y, m = t // 12, t % 12 + 1
    if y < C.TAICHU and m >= 10:
        y += 1
    return y, m


def label_t(y, m):
    """纪年年 + 月 → 月序号（yr_label 的反函数）"""
    if y <= C.TAICHU and m >= 10:
        y -= 1
    return y * 12 + m - 1


def ytxt(y, en=False):
    if en:
        return f"{-y} BC" if y < 0 else f"AD {y}" if y < 100 else str(y)
    return f"前{-y}" if y < 0 else str(y)


# ================================================================ 邻卷
# 衔接节点的文字、汉末卷 184 年各单位的归属取邻卷第 1 段的 source.json（疆域由 core/v1/engine_geom.py 照搬邻卷的 engine.json）
ZG = legacy.load("zhanguo")
HM = legacy.load("hanmosanguo")
ZG_LAST = ZG[0]["snaps"][-1]
ZG_JUN = {it["k"]: it for it in ZG[1]["items"] if it["c"] == "jun"}
# 秦郡治所在本卷参与分区的坐标：战国卷郡表坐标与同名城邑条目不符的取城邑条目（巨鹿）；咸阳另作说明，见该行
#（肤施一项 2026-12 谭图审核改正第二批删去：战国卷郡表与城邑条目都改到鱼河镇一带，同点）
QIN_SEAT_LL = {"巨鹿": (114.91, 36.98),  # 2026-12 谭图审核改正第三批：秦巨鹿郡治巨鹿故城（平乡西南），与本卷「巨鹿」同点，并入不另生成
               "咸阳": (108.72, 34.37)}  # 2026-12 谭图审核改正第二批：战国卷内史治所改到窑店（秦咸阳城遗址）以后，这一只参与分区的点仍用原坐标，
                                         # 免得并进汉长安（京兆尹，相距约 10 km）、三秦与三辅之间的界线大块变动；本卷的咸阳都城条目在窑店
HM_184 = next(s for s in HM[0]["snaps"] if s["y"] == 184)


# ================================================================ 归属点
def zg_table():
    """战国卷 era.toml 里按史书写定秦郡的点（sub.fixed、sub.extra）：{点名: (经, 纬, 秦郡)}；写几个郡的取第一个（前212 年都已设置）"""
    c = tomllib.loads((C.REPO / "eras" / "zhanguo" / "era.toml").read_text(encoding="utf8"))["engine"]["sub"]
    ll = {p["key"]: (p["lon"], p["lat"]) for p in legacy.bundle_of("zhanguo")["places"]}
    out = {k: (*ll[k], J.qin_unit(e[1])) for e in c["fixed"] for k in e[0].split()}
    out.update({e[0]: (e[1], e[2], J.qin_unit(e[3])) for e in c["extra"]})
    return out


def load_seeds():
    import importlib.util
    p = C.REPO / "eras" / "hanmosanguo" / "content" / "seeds.py"
    spec = importlib.util.spec_from_file_location("hm_seeds", p)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    hm_en = {s["id"]: s for s in HM[1]["seeds"]}
    zt = zg_table()
    # 和战国卷、汉末卷共用的点（ZGP 里一直用到 184 年的）：只取一份，坐标、秦郡从战国卷读，东汉郡从汉末卷读
    both = {s["id"]: s for s in m.SEEDS if s["id"] in SD.ZGP and SD.ZGP[s["id"]] is None}
    for k in (k for k, end in SD.ZGP.items() if end is None):
        if k not in both or k not in zt or (both[k]["lon"], both[k]["lat"]) != zt[k][:2]:
            sys.exit(f"content/seeds.py 的 ZGP：「{k}」一直用到 184 年，汉末卷 content/seeds.py 与战国卷（content/seeds.txt，era.toml 的 sub.fixed、sub.extra）里都要有，坐标要相同")
    zll = {p["key"]: (p["lon"], p["lat"]) for p in legacy.bundle_of("zhanguo")["places"]}
    moved = [s["id"] for s in m.SEEDS if s.get("loc") and (s["lon"], s["lat"]) != zll.get(s["id"], (s["lon"], s["lat"]))]
    if moved:
        sys.exit("汉末卷 content/seeds.py 写了 loc 的点，坐标要和战国卷 content/seeds.txt 里同名的点相同：" + "、".join(moved))
    lone = [s["id"] for s in m.SEEDS if s.get("loc") and s["id"] in zt and s["id"] not in both and s["id"] not in SD.DROP]
    if lone:
        sys.exit("content/seeds.py 的 ZGP：汉末卷写了 loc、战国卷也有的点要写 None（不取的写进 DROP）：" + "、".join(lone))
    out = []
    for s in m.SEEDS:
        if s["id"] in SD.DROP or s["id"] in both or s["id"].startswith("汉·"):      # 两汉的县点在 SD.NEW 里，连西汉的属郡、起年一起读
            continue
        d = s["id"] if s["t"] == "z" else s["j"]
        e = hm_en.get(s["id"], {})
        # 名字照汉末卷成品，取 184 年的城名（郡治点写治所城名：东郡 → 濮阳），英文一起取；和它不同的、中途改名的写在 content/names.tsv
        # 按语不照搬：汉末卷的按语多写 184 年以后的事、东汉的治所，放在本卷会错位
        nm = e.get("nm") or [[0, e.get("n") or s["n"]]]
        o = dict(id=s["id"], n=nm[0][1], t="r" if s["id"] in SD.HIDE else s["t"], lon=s["lon"], lat=s["lat"], mod=s["mod"], note="", dj=d,
                 _en=dict(zip((n for _, n in nm), e.get("nme") or [e.get("ne")])), _hm=1)
        o.update({k: v for k, v in (("ne", o["_en"][o["n"]]), ("mode", e.get("mode"))) if v})
        if s.get("loc"):
            o["loc"] = True
        out.append(o)
    late_hm = {s["id"] for s in out if hm_en.get(s["id"], {}).get("v") is not None}      # 汉末卷写了起显的（185 年以后才有），本卷都不画
    if late_hm != SD.HIDE:
        sys.exit("content/names.tsv 的「不画」要和汉末卷 content/names.tsv 写了起显的点一致，不一致的：" + "、".join(sorted(late_hm ^ SD.HIDE)))
    have = {s["id"] for s in out}
    for s in SD.NEW:
        if s["id"] in have:
            sys.exit(f"归属点重名：{s['id']}")
        o = dict(id=s["id"], n=s["n"], t=s["t"], lon=s["lon"], lat=s["lat"], mod=s["mod"], note="", dj=None)
        if s.get("ne"): o["ne"] = s["ne"]
        if s.get("mode"): o["mode"] = s["mode"]
        if s.get("loc"): o["loc"] = True
        out.append(o)
    # 秦郡治所（只参与分区）
    for k, it in ZG_JUN.items():
        lon, lat = QIN_SEAT_LL.get(it["zhi"], (float(it["lon"]), float(it["lat"])))
        if any(abs(s["lon"] - lon) < .12 and abs(s["lat"] - lat) < .12 for s in out if not s["id"].startswith("汉·")):      # 两汉的县点前164 年起才参与
            continue
        out.append(dict(id=f"秦·{it['zhi']}", n=it["zhi"], t="r", lon=lon, lat=lat, mod="", note="", dj=None, qj=J.qin_unit(k)))
    # 借战国卷的点画秦郡界（只参与分区，不显示、不进全局地点表）；两卷在同一处的点，秦郡须一致
    for k, (lon, lat, j) in zt.items():
        for s in out:
            q = SD.QO.get(s["id"]) or QJ.QJ.get(s["id"]) or s.get("qj")
            if q and q != j and abs(s["lon"] - lon) < .05 and abs(s["lat"] - lat) < .05:
                sys.exit(f"「{s['id']}」的秦郡（{q}）与战国卷 era.toml 里同一处的「{k}」（{j}）不一致，两卷要写成一样")
    for k, end in SD.ZGP.items():
        if k not in zt:
            sys.exit(f"content/seeds.py 的 ZGP：战国卷 era.toml 的 sub.fixed、sub.extra 里没有「{k}」")
        lon, lat, j = zt[k]
        if any(s["id"] == f"秦·{k}" for s in out):
            sys.exit(f"归属点重名：秦·{k}")
        out.append(dict(id=f"秦·{k}", n=k, t="r", lon=lon, lat=lat, mod="", note="", dj=both[k]["j"] if k in both else None, qj=j,
                        loc=True, **({} if end is None else {"a": [None, end]})))
    for s in out:                                      # 点名沿革（content/names.tsv）
        L = SD.NAMES.get(s["id"])
        if not L:
            continue
        last, en = L[-1][1], s.get("_en", {})
        if s.get("_hm") and last.split("（")[0] != s["n"].split("（")[0]:
            sys.exit(f"content/names.tsv：「{s['id']}」184 年叫{last}，汉末卷 content/names.tsv 写的是{s['n']}，两卷要相同")
        if s.get("_hm") or len(L) == 1:                 # 本名：两卷都画的取 184 年的，本卷自己的点有几个名字的照 S() 里写的
            s["n"], s["ne"] = last, en.get(last) or EN.name(last)
        if len(L) > 1:
            s["nm"] = [[0 if i == 0 else y * 12, n] for i, (y, n) in enumerate(L)]      # 月序号，0 是起初
            s["nme"] = [en.get(n) or EN.name(n) for _, n in L]
    for s in out:                                      # 参与分区的年段 [起, 止)，没写的一头为 None；这里写年，出 source.json 时换成月序号
        if s["id"] in SD.SINCE:
            s["a"] = [SD.SINCE[s["id"]], (s.get("a") or [None, None])[1]]
        if s["id"] in SD.UNTIL:
            s["a"] = [(s.get("a") or [None])[0], SD.UNTIL[s["id"]]]
        if s["id"] in SD.SHOW and SD.SHOW[s["id"]] >= min([y for y, _ in SD.NAMES[s["id"]][1:]] + [SD.UNTIL.get(s["id"], 185)]):
            sys.exit(f"content/names.tsv：「{s['id']}」的起显不早于第一次改名或退出的那年，前面的名字永远画不出来")
        if s.get("a") and None not in s["a"] and s["a"][0] >= s["a"][1]:
            sys.exit(f"content/seeds.py 的 SINCE、UNTIL、ZGP：「{s['id']}」的起年不早于止年")
    ids = {s["id"] for s in out}
    for f, tabs in (("content/names.tsv", (SD.SHOW, SD.HIDE, SD.NAMES)), ("content/seeds.py 的沿革", (SD.TL, SD.XO, SD.DO, SD.QO, SD.SINCE, SD.UNTIL)), ("content/qinjun.py", (QJ.QJ,))):
        if unknown := [k for k in dict.fromkeys(k for t in tabs for k in t) if k not in ids]:
            sys.exit(f"{f} 里写了不存在的点：" + "、".join(unknown))
    late = [s["id"] for s in out if s["id"] in SD.SHOW and (s["t"] == "r" or s.get("loc") or not -212 < SD.SHOW[s["id"]] <= 184)]
    if late:
        sys.exit("content/names.tsv 的起显：只给页面上显示的点写，年份要在本卷以内：" + "、".join(late))
    unseen = [s["id"] for s in out if s["id"] in SD.NAMES and (s["t"] == "r" or s.get("loc"))]
    if unseen:
        sys.exit("content/names.tsv：这些点只参与分区，不显示：" + "、".join(unseen))
    badq = sorted(set(QJ.QJ.values()) - {J.qin_unit(k) for k in ZG_JUN})
    if badq:
        sys.exit("content/qinjun.py 里写了不存在的秦郡：" + "、".join(badq))
    # 两汉郡国名写错，那个点会自成一个单位；年份次序写乱，会取错郡国
    for tab, val, ok in (("XO", SD.XO, set(J.XIHAN) | set(J.XIHAN_EXTRA) | {"济北国"}), ("DO", SD.DO, {s["dj"] for s in out if s["dj"]} | set(J.DONGHAN_EXTRA) | set(J.SHENG))):
        for k, v in val.items():
            v = v if isinstance(v, list) else [(INF, v)]
            if any(j not in ok for _, j in v) or [y for y, _ in v] != sorted({y for y, _ in v}):
                sys.exit(f"content/seeds.py 的 {tab}（「汉·」开头的写在汉末卷 content/hanxian.tsv）：「{k}」的郡国名写错，或年份没有由早到晚：{v}")
    for s in out:
        s["tl"] = SD.TL.get(s["id"], [(INF, "@")])
        if s["id"] in SD.DO:
            s["dj"] = SD.DO[s["id"]]
        x = SD.XO.get(s["id"])
        if x is None and s["dj"]:
            x = J.XH_OF_DH.get(s["dj"], s["dj"])          # 东汉郡国按年代写的点（DO 是列表）须另写 XO
        s["xj"] = x if isinstance(x, list) else ([(INF, x)] if x else None)
        if s["id"] in SD.QO:
            s["qj"] = SD.QO[s["id"]]
        elif "qj" not in s:
            s["qj"] = QJ.QJ.get(s["id"])
    ll = {s["id"]: (s["lon"], s["lat"]) for s in out}
    moved = [a for a, b in SD.SAME.items() if ll.get(b) != next(((s["lon"], s["lat"]) for s in m.SEEDS if s["id"] == a), None)]
    if moved:
        sys.exit("content/seeds.py 的 SAME：汉末卷的这几点，坐标要和本卷同一处的点相同：" + "、".join(moved))
    # 某套郡制下没有归属的点，取最近的有归属的点
    for key in ("qj", "xj", "dj"):
        have = [s for s in out if s[key]]
        for s in out:
            if not s[key]:
                nb = min(have, key=lambda o: (o["lon"] - s["lon"]) ** 2 + (o["lat"] - s["lat"]) ** 2)
                s[key] = nb[key]
                s["_near_" + key] = nb["id"]
    return out


SEEDS = load_seeds()
if sorted(ND.jun(ND.ALLQ)) != sorted(J.qin_unit(k) for k in ZG_JUN):
    sys.exit("content/nodes.py 的 ALLQ 与战国卷的秦郡表不一致")
SI = {s["id"]: i for i, s in enumerate(SEEDS)}


def jun_at(s, node):
    sys_ = node["sys"]
    if sys_ == "Q":
        return s["qj"]
    if sys_ == "X":
        return tl_at(s["xj"], node["t"])
    x = tl_at(s["xj"], 2 * 12)                         # 元始二年属哪一郡国：东汉初还没有省并的十国照这个归
    if any(a * 12 <= node["t"] < b * 12 for a, b in J.SHENG.get(x, ())):
        return x
    return tl_at(s["dj"], node["t"]) if isinstance(s["dj"], list) else s["dj"]      # 按年代写的东汉郡国（永昌郡治：69 年以前属益州郡）


# ================================================================ 郡国沿革（content/yange.tsv）
DN = {j for s in SEEDS for j in ([x for _, x in s["dj"]] if isinstance(s["dj"], list) else [s["dj"]])} - (set(J.SHENG) - {"河间国"})      # 东汉郡国（省并的十国里只有河间国后来复置）
QIN = {J.qin_unit(k) for k in ZG_JUN}
KNOWN = set(J.XIHAN) | set(J.XIHAN_EXTRA) | DN | set(J.SHENG) | set(UN.KINGDOM_NOTE) | QIN      # 图上可以有的单位
NAMES = KNOWN | {n for h in J.YANGE.values() for _, _, n, _ in h["row"] if n}      # 加上只作当年名字的
for (_s, _k), _h in J.YANGE.items():
    _bad = [_k] if _k not in (set(J.XIHAN) | {"济北国"} if _s == "X" else DN | set(J.SHENG)) else []
    _bad += [u for _, u, _, _ in _h["row"] if u not in KNOWN]
    _bad += [n for _, _, n, _ in _h["row"] if n in KNOWN and n != "泗水郡"]      # 有同名单位的直接写那个单位；秦的泗水郡在别处，东汉初的泗水郡只能写成当年的名字
    _bad += [x for x in _h["src"] if x not in NAMES]
    if _bad:
        sys.exit(f"content/yange.tsv：{'西汉' if _s == 'X' else '东汉'}「{_k}」一行里，图上没有这个单位，或已有同名单位、不该写成「=」：{'、'.join(_bad)}")
for _t, _ks in (("content/jun.py 的 DH_ZHI、QIN_ZHI", {*J.DH_ZHI, *J.QIN_ZHI}), ("content/units.py 的 JUN_NOTE、QIN_NOTE", {*UN.JUN_NOTE, *UN.QIN_NOTE})):
    if _bad := sorted(_ks - KNOWN):
        sys.exit(f"{_t}：图上没有这些郡国：{'、'.join(_bad)}")


EARLY = QIN | {u for nd in ND.NODES if nd["sys"] == "Q" for u, _, _ in nd["groups"]}      # 秦、楚汉、汉初的节点也画的单位


def unit_of(j, node, grp, hit=None):
    """郡国 j 在这个节点画成哪个单位 → (单位, 政权, 当年的名字或 None)：分给群雄（groups）的归他们，其余照 content/yange.tsv 换成当年的。
    hit：收下 groups 里用到了的郡国名"""
    seen = []
    while j not in grp:
        h = J.YANGE.get((node["sys"], j))
        u, lab = next((u, lab) for y, u, lab, _ in reversed(h["row"]) if y is None or node["t"] >= y * 12) if h else (j, None)
        if u == j or lab and u not in grp:
            return u, node["cent"], lab
        seen.append(j)
        if u in seen:
            sys.exit(f"content/yange.tsv：{'、'.join(seen)} 互相指来指去")
        j = u
    if hit is not None:
        hit.add(j)
    return (*grp[j], None)


def lineage(k):
    """郡国 k 前164 年以来的沿革，西汉、东汉接成一条 → (chain, inside)
    chain   [[起年或 None, 当年的名字, 是不是属别的郡国, 东汉用字不同的写法]]，东汉起头的一项年份写 25
    inside  [(起年或 None, 止年, 王国)]：作大王国支郡的年段"""
    if k != "内史" and k in QIN - set(J.XIHAN) - DN:      # 两汉又用过的秦郡名（淮阳郡、邯郸郡、城阳郡）：看用它的那个郡国
        k = next((b for (_, b), h in J.YANGE.items() if any(u == k and not under for _, u, _, under in h["row"])), k)
    x = k if k in J.XIHAN or ("X", k) in J.YANGE else J.XH_OF_DH.get(k)
    if x != k and x in DN:                             # 由仍在的郡国分出来的（任城国、吴郡、属国），不算它的前身
        x = None
    d = k if k in DN else next((b for b, a in J.XH_OF_DH.items() if a == k), k if ("D", k) in J.YANGE else None)
    chain, inside = [], []
    for sys_, b in (("X", x), ("D", d)):
        if b is None:
            continue
        row = J.YANGE[sys_, b]["row"] if (sys_, b) in J.YANGE else [(None, b, None, "")]
        for i, (y, u, lab, under) in enumerate(row):
            if under:                                  # 属哪个郡国，写它当时的名字：起头的一项看设郡前夕，其余看并进去那年
                u, _, lab = unit_of(u, dict(sys=sys_, t=row[i + 1][0] * 12 - 1 if y is None else y * 12, cent=None), {})
            n = lab or u
            if under == "在":
                inside.append((y, row[i + 1][0], n))
                continue
            if chain and chain[-1][1:3] == [n, bool(under)]:
                continue
            if chain and EN.name(chain[-1][1]) == EN.name(n) and chain[-1][2] == bool(under):      # 两志用字不同的（丹扬、丹阳）不算改名，只注一句
                chain[-1][3] = n
                continue
            chain.append([None if not chain else 25 if y is None else y, n, bool(under), ""])
    src = (J.YANGE.get(("X", x)) or J.YANGE.get(("D", d)) or {}).get("src")
    if chain and chain[0][2] and src:
        chain[0][1] = "、".join(src)
    return chain, inside


def lineage_note(k):
    """说明里「沿革」一行（中, 英）；从头到尾没有变过的没有。秦、汉初也有这个单位的，写明从前164 年起"""
    chain, inside = lineage(k)
    if len(chain) < 2 and not inside:
        return "", ""
    T0, early = -164, k in EARLY and len(chain) > 1

    def en_list(n):
        e = ["the " * x.startswith("Kingdom") + x for x in map(EN.name, n.split("、"))]
        return ", ".join(e[:-1]) + (" and " if len(e) > 1 else "") + e[-1]
    zh, en = [], []
    for y, n, under, alt in chain if len(chain) > 1 else []:
        when = [] if y is None else ["东汉初"] if y == 25 else [ytxt(y)]
        whene = "" if y is None else " (early Eastern Han)" if y == 25 else f" ({ytxt(y, True)})"
        when += [f"东汉写作{alt}"] * bool(alt)
        zh.append(("原属" if y is None else "属") * under + n + f"（{'，'.join(when)}）" * bool(when))
        en.append(("originally " * (y is None) + f"part of {en_list(n)}" if under else EN.name(n)) + whene)
    zh, en = [" → ".join(zh)] * bool(zh), [" → ".join(en)] * bool(en)
    for a, b, n in inside:                             # 大王国的支郡，都在公元前
        a = T0 if a is None else a
        zh.append(f"{ytxt(a)}—{ytxt(b)} 年在{n}境内")
        en.append(f"within {en_list(n)} from {-a} to {ytxt(b, True)}")
    return "沿革" + f"（{ytxt(T0)} 年起）" * early + "：" + "；".join(zh) + "。", "History" + f" from {ytxt(T0, True)}" * early + ": " + "; ".join(en) + "."


# ================================================================ 单位
UNITS = UN.units()                       # 政权、部族
UK = {u["k"]: i for i, u in enumerate(UNITS)}


def add_unit(k, kind="zhen", **kw):
    if k in UK:
        return UK[k]
    UK[k] = len(UNITS)
    UNITS.append(dict(k=k, n=kw.get("n", k), kind=kind, note=kw.get("note", ""), ne=kw.get("ne", EN.name(k)),
                      notee=kw.get("notee", "")))
    return UK[k]


def jun_note(k):
    """郡国的说明：治所（秦、西汉、东汉不同的都写上）"""
    if k in J.XIHAN or k in J.XIHAN_EXTRA:
        seat, _, _, se = (J.XIHAN.get(k) or J.XIHAN_EXTRA[k])
        d, de, y = (*J.DH_ZHI.get(k, ("", "")), None)[:3]
        q, qe = J.QIN_ZHI.get(k, ("", ""))
        if q:                                          # 秦、汉初的节点也画这个郡，治所和西汉的不同
            if d:
                return (f"秦治{q}，西汉治{seat}，东汉{'又' * (d == q)}治{d}。",
                        f"Seat at {qe} under Qin, at {se} under the Western Han and at {de}{' again' * (d == q)} under the Eastern Han.")
            two = not UN.JUN_NOTE.get(k, ("",))[0].startswith("东汉治")      # 东汉没有搬（北地郡的写在 units.py）
            return f"秦治{q}，{'两汉' if two else '西汉'}治{seat}。", f"Seat at {qe} under Qin and at {se} under {'Han' if two else 'the Western Han'}."
        if d:
            return f"治{seat}，{f'{y} 年' if y else '东汉'}移治{d}。", f"Seat at {se}; moved to {de} {f'in {y}' if y else 'under the Eastern Han'}."
        return f"治{seat}。", f"Seat at {se}."
    if k in QIN:
        it = next(it for q, it in ZG_JUN.items() if J.qin_unit(q) == k)
        zh, en = UN.QIN_NOTE.get(k) or (it["note"], it.get("enote") or "")
        return zh + ("" if zh.endswith("。") else "。") + f"治{it['zhi']}。", en + f" Seat at {it.get('ezhi', '')}."
    if k in J.DONGHAN_EXTRA:
        seat, se = J.DONGHAN_EXTRA[k]
        return f"治{seat}。", f"Seat at {se}."
    if k in DH_SEAT:                      # 不能照郡治点的城名写的
        seat, se = DH_SEAT[k]
        return (f"治{seat}。", f"Seat at {se}.") if seat else ("", "")
    hm = next((s for s in SEEDS if s["id"] == k and s["t"] == "z"), None)
    if hm:
        return f"治{hm['n']}。", f"Seat at {hm.get('ne') or EN.name(hm['n'])}."
    return "", ""


DH_SEAT = {"清河国": ("清阳，东汉移治甘陵", "Qingyang; moved to Ganling under the Eastern Han"),      # 治所搬过的；点不在治所的；治所不详的
           "辽东属国": ("昌辽", "Changliao"), "张掖属国": ("", "")}


# ================================================================ 节点
def junction_text():
    """首尾节点的文字照搬邻卷"""
    import csv
    first, last = ND.NODES[0], ND.NODES[-1]
    z = ZG_LAST
    first.update(title=z["t"], desc=z["d"], title_en=z["te"], desc_en=z["de"], short=z["sh"], short_en=z["she"])
    h = HM_184
    last.update(era=h["era"], era_en=h["erae"], title=h["t"], desc=h["d"], title_en=h["te"], desc_en=h["de"])
    with open(C.REPO / "eras" / "hanmosanguo" / "short.tsv", encoding="utf8") as f:
        for r in csv.DictReader((l for l in f if not l.startswith("#")), delimiter="\t"):
            if r["节点"].strip() == "184":
                last.update(short=r["短标题"].strip(), short_en=r["英文"].strip())


junction_text()


def node_rows():
    rows = []
    for nd in ND.NODES:
        bad = sorted((set(nd["ext"]) | set(nd["seat"].values())) - set(SI))
        if bad:
            sys.exit(f"content/nodes.py 的 {nd['label']} 节点：ext、seat 里写了不存在的点：{'、'.join(bad)}")
        own, pol, lab = [None] * len(SEEDS), {}, {}      # lab：单位 → 当年的名字（None 为单位本名）
        grp, hit = {}, set()                       # 郡 → (单位, 政权)；用到了的郡
        for u, p, members in nd["groups"]:
            for m in members:
                if m in grp and nd["sys"] != "Q":
                    sys.exit(f"content/nodes*.py 的 {nd['label']} 节点：groups 里「{m}」写给了两家")
                grp[m] = (u, p)
        lost = set()
        for i, s in enumerate(SEEDS):
            a, b = s.get("a") or (None, None)
            if a is not None and nd["t"] < a * 12 or b is not None and nd["t"] >= b * 12:      # 这个节点不参与分区的点
                continue
            o = nd["ext"].get(s["id"], tl_at(s["tl"], nd["t"]))
            if o is None or o == "·":
                continue
            if o == "@":
                j = jun_at(s, nd)
                pr = nd["pred"](s) if nd.get("pred") else None
                u, p, n = (*pr, None) if pr else unit_of(j, nd, grp, hit)
                if p is None:
                    lost.add(j)
                    continue
                if lab.setdefault(u, n) != n:
                    sys.exit(f"content/yange.tsv：{nd['label']} 节点的单位「{u}」有两个名字：{lab[u] or u}、{n or u}")
            else:
                u, p = o, nd["polmap"].get(o, UN.SUB.get(o, o))
            own[i] = u
            pol[u] = p
        if nd["sys"] != "Q" and set(grp) - hit:   # 群雄名下写错了郡国名，那里会悄悄归了别人
            sys.exit(f"content/nodes*.py 的 {nd['label']} 节点：groups 里的这些郡国没有一个点：" + "、".join(sorted(set(grp) - hit)))
        if lost:                                   # 没有中原王朝的节点，漏分的郡会变成无主
            sys.exit(f"content/nodes.py 的 {nd['label']} 节点：这些郡没有分给任何一方：" + "、".join(sorted(lost)))
        for u in dict.fromkeys(pol.values()):          # 保持先后次序（集合的次序随哈希种子变，成品就不可复现）
            pol.setdefault(u, u)
        if nd.get("junction") == "hanmosanguo":       # 照搬汉末卷的单位（如乌桓）本卷此时可能没有归属点：归属照汉末卷写
            for k, pk in HM_184["pol"].items():        # 按汉末卷 source.json 里的归属（第 1 段不读疆域）
                uk = HM[1]["units"][int(k)]["k"]
                mine = ND.HM_UNIT.get(uk, uk)
                if uk != "汉" and mine in UK:
                    pk = HM[1]["units"][int(pk)]["k"]
                    pol.setdefault(mine, ND.HM_UNIT.get(pk, pk))
        lab = {**{u: n for u, n in lab.items() if n}, **nd["lab"]}
        same = [n for n, c in Counter(lab.get(u, UNITS[UK[u]]["n"] if u in UK else u) for u in dict.fromkeys(own) if u).items() if c > 1]
        if same:
            sys.exit(f"{nd['label']} 节点有两个单位写成同一个名字：" + "、".join(same))
        rows.append(dict(nd=nd, own=own, pol=pol, lab=lab))
    return rows


# ================================================================ 主程序
def main():
    rows = node_rows()
    for r in rows:                                 # 本卷用到的郡国单位（按点的次序，单位序号逐次构建不变）
        for u in dict.fromkeys(x for x in r["own"] if x):
            if u not in UK:
                zh, en = UN.KINGDOM_NOTE.get(u) or jun_note(u)
                if u in UN.JUN_NOTE:                   # 郡的得名、建郡年代
                    zh, en = zh + UN.JUN_NOTE[u][0], (en + " " if en else "") + UN.JUN_NOTE[u][1]
                zh, en = ("\n".join(x for x in (a, b) if x) for a, b in zip((zh, en), lineage_note(u)))      # 悬停只显示第一行，沿革点开才看见
                add_unit(u, "zhen", note=zh, notee=en)
        for u, p in r["pol"].items():
            if u not in UK or p not in UK:
                sys.exit(f"{r['nd']['label']}：单位 {u} 或政权 {p} 没有定义")
    base = json.loads((C.GEODATA / "base.json").read_text(encoding="utf8"))
    snaps = []
    for r in rows:
        nd = r["nd"]
        sn = dict(y=nd["t"], tp=nd["tp"], era=nd["era"], era2=nd.get("era2", ""), t=nd["title"], d=nd["desc"],
                  own=[UK[x] if x else -1 for x in r["own"]],
                  pol={UK[k]: UK[v] for k, v in r["pol"].items()},
                  lab={UK[k]: v for k, v in r["lab"].items() if k in UK},
                  seat={UK[k]: SI[v] for k, v in nd["seat"].items() if k in UK and v in SI},
                  h=[UK[k] for k in nd["h"] if k in UK],
                  erae=nd["era_en"], te=nd["title_en"], de=nd["desc_en"],
                  labe={UK[k]: nd["lab_en"][k] if k in nd["lab_en"] else EN.name(v) for k, v in r["lab"].items() if k in UK},
                  sh=nd["short"], she=nd["short_en"])
        if nd.get("era2_en"):
            sn["era2e"] = nd["era2_en"]
        snaps.append(sn)
        print(f"   {nd['label']:>10}  {len(set(x for x in r['own'] if x)):>3} 单位", flush=True)

    items, layers = IT.build(base, SEEDS, UK, ZG[1]["items"])
    first = next(s["y"] for s in snaps if s["y"] == label_t(*C.FIRST))
    bmap, regeo = layers.pop("base_map"), layers.pop("regeo")

    def remap(layer):                              # 底图图层的 it 换成本卷条目序号，删去的条目连同几何一并去掉
        out = []
        for x in layer:
            if "it" in x:
                if bmap.get(x["it"]) is None:
                    continue
                x = dict(x, it=bmap[x["it"]])
                if x["it"] in regeo:               # 改画的线（鸿沟与战国卷取同一走向）
                    x["p"] = enc(regeo[x["it"]])
            out.append(x)
        return out
    GEO = dict(land=base["land"], prov=base["prov"], border=base["border"], rivers=remap(base["rivers"]), lakes=remap(base["lakes"]),
               canals=remap(base["canals"]), deserts=remap(base["deserts"]), snaps=snaps, regions=[],
               ext=[C.VIEW[0], C.VIEW[1], C.VIEW[2], C.VIEW[3]], first=first,
               # 郡界注记的英文：郡国名；别名与非郡国单位的由 core/v1/engine_geom.py 出郡界注记时补
               zhoue={u["n"]: u["ne"] for u in UNITS if u["kind"] == "zhen"}, **layers)
    seeds_out = []
    for s in SEEDS:
        o = {k: s[k] for k in ("id", "n", "mod", "lon", "lat", "t")}
        if s.get("note"): o["note"] = s["note"]
        if s.get("a"):                                 # 参与分区的年段（月序号，同节点的 y）
            o["a"] = [None if x is None else x * 12 for x in s["a"]]
        if s["id"] in SD.SHOW:                         # 从哪年起在页面上显示（月序号）
            o["v"] = SD.SHOW[s["id"]] * 12
        if s.get("loc"):                               # 只为分区补的点（借战国卷的、汉末卷写 loc 的、本卷的县点）不进全局地点表
            o["global"] = False
        o["ne"] = s.get("ne") or EN.name(s["n"])
        if s.get("nm"):
            o["nm"], o["nme"] = s["nm"], s["nme"]
        o["mode"] = s.get("mode") or ""
        if s.get("notee"): o["notee"] = s["notee"]
        seeds_out.append(o)
    DATA = dict(units=[dict(k=u["k"], n=u["n"], kind=u["kind"], note=u["note"], ne=u["ne"], notee=u["notee"],
                            **({"x": 1} if u.get("x") else {})) for u in UNITS],
                seeds=seeds_out, items=items)
    C.BUILD.mkdir(exist_ok=True)
    dump = lambda o, q: q.write_text(json.dumps(o, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    dump(GEO, C.BUILD / "geo.json"); dump(DATA, C.BUILD / "data.json")
    print(f"   {len(snaps)} 个节点 · {len(items)} 条目 · {len(SEEDS)} 个归属点 · {len(UNITS)} 个单位")
    print("   " + " ".join(f"{k} {v}" for k, v in Counter(i['c'] for i in items).most_common()))
    shown = {n for s in SEEDS if s["t"] != "r" for n in (s["n"], *(x for _, x in s.get("nm") or []))}
    if auto := sorted(EN.AUTO & shown):
        print("   点名的英文按拼音自动拼出，看看有没有多音字，再写进 content/en_names_data.py：" + "、".join(f"{n} {EN.name(n)}" for n in auto))


if __name__ == "__main__":
    main()
