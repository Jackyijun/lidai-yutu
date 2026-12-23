#!/usr/bin/env python3
"""历代舆图 · 缩略图生成器

从某张形势图自己的 index.html 里读出内嵌的 GEO / DATA，按该图自己的投影和色板，
把某一个时间节点的疆域重绘成一幅 360×270 的小图（SVG），供总览页的目录卡片使用。
首页现有各幅的参数写在 hub/thumbs.toml，python run.py --hub 照它全部重出、贴进首页（hub_redraw），python run.py --check 查有没有过期；
下面的命令行用来试一幅。
各卷都由统一模板出页面，数据是分层写法（节点里有 z/p/pol）；疆域几何放在共享池 GEO.pool 里的也能处理，
民国式（按月分节点，t 为月序号、标题存 ti，投影在 GEO.proj）也能处理。
春秋、战国两图加 --flat：按国平涂，不画政权外框，同这两图原来的缩略图。

注记中英两套都画：<g class="t-lab zh"> 用中文名，<g class="t-lab en"> 用该图数据里的英文名
（依次取当年别名 labe、地图短名 se、全称 ne，去掉括注；--flat 依次取 labe、ne），
中文注记取当年别名 lab 或单位名（去括注）；单位种类为 tribe 的部族、culture 的考古学文化（史前卷）、trad 的「文献所载」（夏商西周卷的夏）画淡色虚线。
节点若带 kd（本节点改单位种类，如两晋图的高句丽 313 年起由部族改按政权画）、
col（本节点覆盖单位的浅、深两色），按节点所记的画。
由总览页按当前语言显示其一。英文按估算字宽避让，长名在空格处折两行，放不下就不标。
图还没有英文时，用 --en 临时补英文注记；图出英文后去掉 --en 重生成。

用法
  python3 tools/thumbs.py 图的index.html --id zg --year -300 --flat
  python3 tools/thumbs.py 图的index.html --id ts --year 820 --mode zhen --box 95 127.5 19 46.5
  python3 tools/thumbs.py 图的index.html --id st --blank --box 99 125 21.5 43.5   # 编修中：只画底图

输出（写到 --out 目录，默认当前目录）
  thumb-<id>.svg        直接粘进总览页对应卷的 .thumb-in 里
  thumb-<id>.css.txt    两行颜色 token（浅色一行、深色一行，每个都以分号结尾），粘进总览页 :root 与两个深色块
  thumb-<id>.cap.txt    该节点的年份与中英标题，用来写缩略图说明 thumb-cap
参数
  --year / --node       取哪一年 / 第几个节点；都不填取该图打开时的节点
  --month 年.月         按月分节点的图（民国）按年月取节点，如 1937.12；秦汉卷楚汉之际的按月节点写纪年年.月，如 -206.2
  --box 西 东 南 北     缩略图取景的经纬框；缺省取该图视野（WEB.fits）里的 cn 或 all
  --mode zhen|pol       着色：二级单位（缺省）或政权
  --flat                按国平涂，不画政权外框（春秋、战国）
  --at "编号=x,y;…"     把注记挪到指定位置（缩略图上的像素），用于被说明框盖住的注记
  --en "编号=英文名;…"   补或改英文注记，优先于图里的英文名；编号即单位编号，也可写单位名（单位的 k）
"""
import argparse, json, math, os, re, sys

W, H = 360, 270
RAD = math.pi / 180
EN = {}  # --en 补的英文注记：编号 → 英文名
ZH = {}  # --zh 改的中文注记（如短名）：编号 → 中文名
FS = {}  # --fs 指定的中文注记字号：编号 → 字号（英文随之按 0.82 倍）
AT = {}  # --at 注记挪到的位置：编号 → (x, y)，缩略图上的像素
INFRAME = set()  # --inframe 注记点在取景框外时改标在框内那部分疆域里的单位
# 以上五项的单位写编号，或写该图数据里的单位名（units 的 k，各卷内不重复）


def names(units, u):
    return str(u), units[u].get("k")


def pick(opt, units, u):
    """单位 u 在某项（EN、ZH、FS、AT）里的值，编号、单位名都认；没有写就是 None"""
    return next((opt[k] for k in names(units, u) if k in opt), None)


def set_options(en=None, zh=None, fs=None, at=None, inframe=None):
    for opt, v in ((EN, en), (ZH, zh), (FS, fs), (AT, at)):
        opt.clear(); opt.update(v or {})
    INFRAME.clear(); INFRAME.update(inframe or ())


def check_options(units):
    known = {n for u in range(len(units)) for n in names(units, u)}
    if lost := sorted({*EN, *ZH, *FS, *AT, *INFRAME} - known):
        sys.exit(f"这张图没有单位：{'、'.join(lost)}")
    if bad := [k for k, v in AT.items() if len(v) != 2]:
        sys.exit(f"at 要写 x、y 两个数：{'、'.join(bad)}")


# ---------------------------------------------------------------- 读源码
def extract(path):
    s = open(path, encoding="utf8").read()
    out = {}
    dec = json.JSONDecoder()
    for name in ("GEO", "DATA"):
        m = re.search(r"const %s\s*=\s*" % name, s)
        if not m:
            sys.exit(f"{path} 里没有找到 const {name}")
        out[name], _ = dec.raw_decode(s, m.end())
    return s, out["GEO"], out["DATA"]


def source_center(src, geo=None):
    m0 = re.search(r"p0\s*=\s*([\d.]+)\s*\*\s*RAD", src)
    m1 = re.search(r"l0\s*=\s*([\d.]+)\s*\*\s*RAD", src)
    if m0 and m1:
        return float(m1.group(1)), float(m0.group(1))
    proj = (geo or {}).get("proj")  # 民国式：GEO.proj = [标准纬线1, 标准纬线2, 原点纬度, 中央经线]
    if proj and len(proj) == 4:
        return float(proj[3]), float(proj[2])
    sys.exit("源码里找不到投影中心（p0 / l0 或 GEO.proj）")


def source_box(src):
    """缺省取景：该图视野里的 cn（中国），没有就取 all（全域）。视野写在 WEB.fits（统一模板）"""
    m = re.search(r"const WEB\s*=\s*", src)
    if m:
        web, _ = json.JSONDecoder().raw_decode(src, m.end())
        fits = {f[0]: f[3] for f in web.get("fits", [])}
        for key in ("cn", "all"):
            if key in fits:
                return [float(v) for v in fits[key]]
    sys.exit("源码里找不到视野 cn 或 all（WEB.fits），请用 --box 指定取景")


def css_colors(src, prefix):
    """读 :root 与深色块里的 --<prefix>-N 色值。"""
    root = src[src.index(":root {"):src.index("@media (prefers-color-scheme")]
    dark_block = src[src.index("@media (prefers-color-scheme"):]
    dark_block = dark_block[:dark_block.index("}")]
    pat = r"--%s-(\d+):\s*(#[0-9A-Fa-f]{6})" % prefix
    return dict(re.findall(pat, root)), dict(re.findall(pat, dark_block))


# ---------------------------------------------------------------- 投影与取景
class Albers:
    def __init__(self, l0, p0):
        p1, p2 = 25 * RAD, 47 * RAD
        self.n = (math.sin(p1) + math.sin(p2)) / 2
        self.C = math.cos(p1) ** 2 + 2 * self.n * math.sin(p1)
        self.rho0 = math.sqrt(self.C - 2 * self.n * math.sin(p0 * RAD)) / self.n
        self.l0 = l0 * RAD

    def __call__(self, lon, lat):
        r = math.sqrt(max(self.C - 2 * self.n * math.sin(lat * RAD), 1e-9)) / self.n
        th = self.n * (lon * RAD - self.l0)
        return (r * math.sin(th) * 1000, -(self.rho0 - r * math.cos(th)) * 1000)


class View:
    def __init__(self, pr, box):
        lo0, lo1, la0, la1 = box
        pts = []
        for i in range(25):
            t = i / 24
            pts += [pr(lo0 + (lo1 - lo0) * t, la1), pr(lo0 + (lo1 - lo0) * t, la0),
                    pr(lo0, la0 + (la1 - la0) * t), pr(lo1, la0 + (la1 - la0) * t)]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        self.k = min(W / (x1 - x0), H / (y1 - y0))
        self.ox = (W - (x1 - x0) * self.k) / 2 - x0 * self.k
        self.oy = (H - (y1 - y0) * self.k) / 2 - y0 * self.k
        self.pr = pr
        a, b = self.ll((lo0 + lo1) / 2, 34), self.ll((lo0 + lo1) / 2, 35)
        self.ppd = math.hypot(a[0] - b[0], a[1] - b[1])

    def ll(self, lon, lat):
        x, y = self.pr(lon, lat)
        return (x * self.k + self.ox, y * self.k + self.oy)


# ---------------------------------------------------------------- 几何
def decode(flat):
    out, x, y = [], 0, 0
    for i in range(0, len(flat), 2):
        x += flat[i]; y += flat[i + 1]
        out.append((x / 100, y / 100))
    return out


def clip_ring(pts, m=6):
    def clip(poly, inside, inter):
        out = []
        for i in range(len(poly)):
            cur, prev = poly[i], poly[i - 1]
            if inside(cur):
                if not inside(prev): out.append(inter(prev, cur))
                out.append(cur)
            elif inside(prev):
                out.append(inter(prev, cur))
        return out
    ix = lambda xv: (lambda a, b: (xv, a[1] + (b[1] - a[1]) * (xv - a[0]) / (b[0] - a[0])))
    iy = lambda yv: (lambda a, b: (a[0] + (b[0] - a[0]) * (yv - a[1]) / (b[1] - a[1]), yv))
    poly = pts
    for inside, inter in ((lambda p: p[0] >= -m, ix(-m)), (lambda p: p[0] <= W + m, ix(W + m)),
                          (lambda p: p[1] >= -m, iy(-m)), (lambda p: p[1] <= H + m, iy(H + m))):
        if not poly: break
        poly = clip(poly, inside, inter)
    return poly


def simplify(pts, tol):
    """Douglas-Peucker，迭代实现。"""
    if len(pts) < 3: return pts
    keep = [False] * len(pts); keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        i0, i1 = stack.pop()
        a, b = pts[i0], pts[i1]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        best, bi = -1, None
        for i in range(i0 + 1, i1):
            p = pts[i]
            d = abs(dy * p[0] - dx * p[1] + b[0] * a[1] - b[1] * a[0]) / L if L > 1e-9 else math.hypot(p[0] - a[0], p[1] - a[1])
            if d > best: best, bi = d, i
        if bi is not None and best > tol:
            keep[bi] = True
            stack += [(i0, bi), (bi, i1)]
    return [p for p, k in zip(pts, keep) if k]


fmt = lambda p: f"{round(p[0], 1):g} {round(p[1], 1):g}"


def frame_anchor(view, rings, step=5, m=8):
    """注记点在取景框外时（大政权的不可达极点常在框外，统一引擎的注记点按整块疆域定），在框内的那部分里另找一点（--inframe）：
    格点上离疆域边界与框边都最远处。返回 (x, y, 到边界的距离，像素)；框内没有这块疆域就返回 None"""
    polys = []
    for r in rings:
        pts = clip_ring([view.ll(*q) for q in decode(r)], 0)
        if len(pts) >= 3:
            polys.append(simplify(pts + [pts[0]], .8)[:-1])
    if not polys: return None
    segs = [(a, b) for P in polys for a, b in zip(P, P[1:] + P[:1])]
    best = None
    for gy in range(m, H - m + 1, step):
        for gx in range(m, W - m + 1, step):
            inside = False
            for P in polys:
                j = len(P) - 1
                for i in range(len(P)):
                    (xi, yi), (xj, yj) = P[i], P[j]
                    if (yi > gy) != (yj > gy) and gx < (xj - xi) * (gy - yi) / (yj - yi) + xi:
                        inside = not inside
                    j = i
            if not inside: continue
            d = min(gx, W - gx, gy, H - gy)
            floor = best[2] if best else 0
            for (ax, ay), (bx, by) in segs:
                dx, dy = bx - ax, by - ay
                L2 = dx * dx + dy * dy
                t = 0 if L2 == 0 else max(0, min(1, ((gx - ax) * dx + (gy - ay) * dy) / L2))
                dd = math.hypot(gx - ax - t * dx, gy - ay - t * dy)
                if dd < d:
                    d = dd
                    if d <= floor: break
            if best is None or d > best[2]: best = (gx, gy, d)
    return best


def out_of_frame(x, y, m=10):
    return x < m or x > W - m or y < m or y > H - m


def ring_d(view, flat, tol=.55):
    pts = clip_ring([view.ll(*q) for q in decode(flat)])
    if len(pts) < 3: return ""
    s = simplify(pts + [pts[0]], tol)[:-1]
    if len(s) < 3: return ""
    xs, ys = [p[0] for p in s], [p[1] for p in s]
    if max(xs) - min(xs) < .8 and max(ys) - min(ys) < .8: return ""
    return "M" + "L".join(fmt(p) for p in s) + "Z"


def rings_d(view, rings, tol=.55):
    return "".join(ring_d(view, r, tol) for r in rings)


def line_d(view, flat, tol=.5):
    runs, cur = [], []
    for p in (view.ll(*q) for q in decode(flat)):
        if -10 <= p[0] <= W + 10 and -10 <= p[1] <= H + 10: cur.append(p)
        else:
            if len(cur) > 1: runs.append(cur)
            cur = []
    if len(cur) > 1: runs.append(cur)
    return "".join("M" + "L".join(fmt(p) for p in simplify(r, tol)) for r in runs)


def graticule(view, box):
    lo0, lo1, la0, la1 = box
    lons = range(int(lo0 // 5 * 5) - 5, int(lo1) + 10, 5)
    lats = range(int(la0 // 5 * 5) - 5, int(la1) + 10, 5)
    d = ""
    for lo in lons:
        d += "M" + "L".join(fmt(p) for p in simplify([view.ll(lo, la / 2) for la in range(lats[0] * 2, lats[-1] * 2 + 1)], .3))
    for la in lats:
        d += "M" + "L".join(fmt(p) for p in simplify([view.ll(lo / 2, la) for lo in range(lons[0] * 2, lons[-1] * 2 + 1)], .3))
    return d


# ---------------------------------------------------------------- 注记与组装
def place_labels(cands):
    """中文注记。cands: (x, y, 中文名, 字号, 颜色变量, 英文名, 内切半径)；只用前五项。"""
    placed, out = [], []
    for x, y, t, fs, var, *_ in sorted(cands, key=lambda c: -c[3]):
        n = len(t)
        ls = fs * (.32 if n <= 3 else .08)
        w = n * fs + (n - 1) * ls
        bx = (x - w / 2 - 2, y - fs / 2 - 2, x + w / 2 + 2, y + fs / 2 + 2)
        if bx[0] < 2 or bx[2] > W - 2 or bx[1] < 2 or bx[3] > H - 2: continue
        if any(not (bx[2] < b[0] or bx[0] > b[2] or bx[3] < b[1] or bx[1] > b[3]) for b in placed): continue
        placed.append(bx)
        out.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{fs:.1f}" letter-spacing="{ls:.2f}" '
                   f'style="fill:color-mix(in srgb,var({var}) 45%,var(--ink))">{t}</text>')
    return "".join(out)


# 西文衬线体（Iowan Old Style、Palatino 一类）的近似字宽，单位 em
_NARROW, _WIDE = set("iljtfrI.,'’·:;!()-"), set("mwMW")


def text_width(t, fs):
    w = 0
    for ch in t:
        if ch == " ": w += .25
        elif ch in _NARROW: w += .3
        elif ch in _WIDE: w += .82
        elif ch.isupper(): w += .68
        else: w += .5
    return w * fs


def en_lines(name, fs, room):
    """名字比疆域宽、又有空格时，在最靠中间的空格处折成两行。"""
    if text_width(name, fs) <= room or " " not in name:
        return [name]
    sp = [i for i, ch in enumerate(name) if ch == " "]
    i = min(sp, key=lambda k: abs(text_width(name[:k], 1) - text_width(name[k + 1:], 1)))
    return [name[:i], name[i + 1:]]


def place_labels_en(cands):
    """英文注记：按估算字宽避让，长名折两行，放不下就不标。"""
    placed, out = [], []
    for x, y, zh, fs_zh, var, en, rpx in sorted(cands, key=lambda c: -c[3]):
        if not en: continue
        fs = max(7.5, min(14, fs_zh * .82))
        lines = en_lines(en, fs, max(2.4 * rpx, 54))
        w = max(text_width(l, fs) for l in lines)
        h = fs * 1.08 * len(lines)
        bx = (x - w / 2 - 2, y - h / 2 - 1.5, x + w / 2 + 2, y + h / 2 + 1.5)
        if bx[0] < 2 or bx[2] > W - 2 or bx[1] < 2 or bx[3] > H - 2: continue
        if any(not (bx[2] < b[0] or bx[0] > b[2] or bx[3] < b[1] or bx[1] > b[3]) for b in placed): continue
        placed.append(bx)
        style = f'style="fill:color-mix(in srgb,var({var}) 45%,var(--ink))"'
        if len(lines) == 1:
            out.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{fs:.1f}" {style}>{_esc(en)}</text>')
        else:
            y0 = y - fs * .54
            spans = "".join(f'<tspan x="{x:.1f}" y="{y0 + i * fs * 1.08:.1f}">{_esc(l)}</tspan>' for i, l in enumerate(lines))
            out.append(f'<text font-size="{fs:.1f}" {style}>{spans}</text>')
    return "".join(out)


def _esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def short_en(name):
    """英文名去掉括注，作地图短名。"""
    return re.sub(r"\s*\(.*?\)", "", name or "").strip() or None


def terr_path(d, var, tribe=False, sub=False):
    cls = " ".join(c for c, on in (("tribe", tribe), ("sub", sub)) if on)
    return (f'<path{f" class={chr(34)}{cls}{chr(34)}" if cls else ""} d="{d}" '
            f'style="fill:var({var});stroke:color-mix(in srgb,var({var}) 62%,var(--ink))"/>')


def assemble(mid, land, grat, rivers, terr="", extra="", labels=""):
    return (f'<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" aria-hidden="true" focusable="false">'
            f'<defs><clipPath id="lc-{mid}"><path d="{land}"/></clipPath></defs>'
            f'<rect class="t-sea" width="{W}" height="{H}"/>'
            f'<path class="t-land" d="{land}"/>'
            f'<path class="t-grat" d="{grat}"/>'
            f'<g class="t-terr" clip-path="url(#lc-{mid})">{terr}</g>{extra}'
            f'<path class="t-coast" d="{land}"/>'
            f'<path class="t-river" d="{rivers}"/>'
            f'{labels}</svg>')


def label_groups(cands):
    """中、英两组注记，由页面按当前语言显示其一（.t-lab.zh / .t-lab.en）。"""
    if not cands: return ""
    return (f'<g class="t-lab zh" lang="zh-CN">{place_labels(cands)}</g>'
            f'<g class="t-lab en" lang="en">{place_labels_en(cands)}</g>')


def base(view, geo, box):
    land = "".join(rings_d(view, poly, .6) for poly in geo["land"])
    rivers = "".join(line_d(view, r["p"]) for r in geo["rivers"] if r.get("k") == "major")
    return land, graticule(view, box), rivers


def flat_model(mid, src, data, sn, view):
    """按国平涂（--flat，春秋、战国两图）：每国各用本色（部族淡色虚线），不画政权外框；奉周的诸侯也照本国画。
    注记一国可有几处（节点的 lz 是一串 [经, 纬, 面积, 半径]），取面积最大的一处；字号按注记点的半径定。"""
    units = data["units"]
    lc, dc = css_colors(src, "u")
    terr, cands, light, dark = "", [], [], []
    for k, rings in sn["z"].items():
        u = int(k)
        var = f"--{mid}-{u}"
        d = rings_d(view, rings)
        if not d: continue
        tribe = units[u]["kind"] in ("tribe", "culture", "trad") or units[u].get("k") == "义渠"     # 义渠：缩略图向来画作部族（图里按国画）
        terr += terr_path(d, var, tribe=tribe)
        light.append(f"{var}:{lc[k]}"); dark.append(f"{var}:{dc[k]}")
        anc = max(sn.get("lz", {}).get(k, []), key=lambda a: a[2], default=None)
        if anc:
            x, y = view.ll(anc[0], anc[1])
            r = anc[3] * view.ppd
            if INFRAME.intersection(names(units, u)) and out_of_frame(x, y) and (fa := frame_anchor(view, rings)):
                x, y, r = fa
            if to := pick(AT, units, u): x, y = to
            fs = pick(FS, units, u)
            fs = fs if fs is not None else max(7.5, min(17, r * .62))
            # 中文用当年别名或国名（去括注），英文用当年别名或国名的英文
            zh = pick(ZH, units, u) or sn.get("lab", {}).get(k) or re.sub(r"（.*?）", "", units[u]["n"])
            en = pick(EN, units, u) or short_en(sn.get("labe", {}).get(k) or units[u].get("ne"))
            if fs >= 8: cands.append((x, y, zh, fs, var, en, r))
    return terr, "", label_groups(cands), light, dark


def layered_model(mid, src, data, sn, view, mode):
    units = data["units"]
    lc, dc = css_colors(src, "u")
    # 两晋式：节点可改单位种类（kd，部族升为政权）与颜色（col，[浅, 深]，两卷颜色不同的政权逐节点渐变）
    kd = {int(k): v for k, v in sn.get("kd", {}).items()}
    kind = lambda u: kd.get(u) or units[u]["kind"]
    for k, (l, d) in sn.get("col", {}).items():
        lc[str(k)], dc[str(k)] = l, d
    pol = {int(k): v for k, v in sn["pol"].items()}
    multi = {int(k) for k in sn["p"]}
    terr, used = "", set()
    for k, rings in sn["z"].items():
        u = int(k); p = pol.get(u, u)
        if mode != "zhen" and p in multi: continue
        d = rings_d(view, rings)
        if d:
            terr += terr_path(d, f"--{mid}-{u}", tribe=kind(u) in ("tribe", "culture", "trad"), sub=p != u)
            used.add(u)
    if mode != "zhen":
        for k, rings in sn["p"].items():
            d = rings_d(view, rings)
            if d: terr += terr_path(d, f"--{mid}-{k}"); used.add(int(k))
    tops = sorted(set(pol.values()) | {int(k) for k in sn["z"]})
    outl, cands = "", []
    for p in tops:
        if pol.get(p, p) != p and p not in multi: continue
        key = str(p)
        rings = sn["p"].get(key) if p in multi else sn["z"].get(key)
        if rings and kind(p) not in ("tribe", "culture", "trad"):
            d = rings_d(view, rings, .5)
            if d: outl += f'<path class="t-polb{" strong" if p in multi else ""}" d="{d}"/>'
        anc = sn["lp"].get(key) if p in multi else sn["lz"].get(key)
        if anc:
            name = pick(ZH, units, p) or re.sub(r"[（(].*?[）)]", "", sn.get("lab", {}).get(key) or units[p]["n"])
            x, y = view.ll(anc[0], anc[1])
            rpx = anc[3] * view.ppd  # 注记点处的内切半径（像素）
            if INFRAME.intersection(names(units, p)) and out_of_frame(x, y) and rings and (fa := frame_anchor(view, rings)):
                x, y, rpx = fa
            if to := pick(AT, units, p): x, y = to
            fs = max(7.5, min(18, rpx * .5))
            if len(name) <= 2: fs = max(fs, min(10, rpx * .8))  # 一两字的短名能放进更小的疆域
            if p in multi: fs = max(fs, 15)
            # 字号不让注记宽过疆域太多：多单位政权的 15px 下限只在放得下时才用（民国卷的小政权多由几个单位合成）
            room = max(2.4 * rpx, 40)
            n = len(name)
            fs = min(fs, max(rpx * .5, room / (n + (n - 1) * (.32 if n <= 3 else .08))))
            if (v := pick(FS, units, p)) is not None: fs = v
            # 英文名：当年别名 labe → 地图短名 se → 全称 ne，去掉括注
            en = pick(EN, units, p) or short_en(sn.get("labe", {}).get(key) or units[p].get("se") or units[p].get("ne"))
            if fs >= 8.5: cands.append((x, y, name, fs, f"--{mid}-{p}", en, rpx)); used.add(p)
    light = [f"--{mid}-{u}:{lc[str(u)]}" for u in sorted(used)]
    dark = [f"--{mid}-{u}:{dc[str(u)]}" for u in sorted(used)]
    return terr, f'<g clip-path="url(#lc-{mid})">{outl}</g>', label_groups(cands), light, dark


def tongjian(t):
    """秦汉卷的月序号 → 纪年年、月：太初改历（前104）以前以十月为岁首，十至十二月记在下一年"""
    yr, m = divmod(t, 12)
    m += 1
    if m >= 10 and yr + 1 <= -104:
        yr += 1
    return yr, m


def build(path, mid, year=None, box=None, mode="zhen", blank=False, node=None, month=None, flat=False):
    if mode not in ("zhen", "pol"):
        sys.exit(f"mode 只能写 zhen 或 pol，现在是 {mode}")
    if box is not None and len(box) != 4:
        sys.exit("box 要写西、东、南、北四个数")
    if month is not None and not (isinstance(month, str) and re.fullmatch(r"-?\d+\.\d+", month)):
        sys.exit('month 要写 "年.月"（在 hub/thumbs.toml 里要带引号）')
    src, geo, data = extract(path)
    check_options(data["units"])
    box = box or source_box(src)
    view = View(Albers(*source_center(src, geo)), box)
    land, grat, rivers = base(view, geo, box)
    if blank:
        return assemble(mid, land, grat, rivers), "", "", ""
    snaps = geo["snaps"]
    monthly = bool(snaps) and "ti" in snaps[0]  # 民国式：节点按月，t 记月序号（年 × 12 + 月 − 1），标题存 ti
    mindex = bool(snaps) and "tp" in snaps[0]  # 秦汉式：节点的 y 就是月序号，tp 记按年（y）或按月（m）；显示按通鉴纪年
    if mindex:
        for s in snaps:
            s["_yr"], s["_m"] = tongjian(s["y"])
    if month and mindex:  # 秦汉卷楚汉之际按月：--month -206.2（纪年年.月）
        yy, mm = (int(v) for v in month.split("."))
        node = next((i for i, s in enumerate(snaps) if s["tp"] == "m" and (s["_yr"], s["_m"]) == (yy, mm)), None)
        if node is None:
            sys.exit(f"没有 {month} 的节点")
    elif month:  # 按月分节点的图用 --month 1937.12 指定
        yy, mm = (int(v) for v in month.split("."))
        node = next((i for i, s in enumerate(snaps) if s["y"] == yy and s.get("m") == mm), None)
        if node is None:
            sys.exit(f"没有 {month} 的节点")
    if node is not None:  # 同一年有几个节点时（如隋唐图按月分节点），用序号指定
        if not 0 <= node < len(snaps):
            sys.exit(f"节点序号应在 0 — {len(snaps) - 1} 之间")
        sn = snaps[node]
    else:
        if year is None:  # 缺省取该图打开时的节点：GEO.first 记年份，DATA.first 记序号
            if "first" in geo and monthly:  # GEO.first 记月序号
                year = next(s["y"] for s in snaps if s["t"] == geo["first"])
                node = next(i for i, s in enumerate(snaps) if s["t"] == geo["first"])
            elif "first" in geo:
                year = geo["first"]
            else:
                year = snaps[data.get("first", 0)]["y"] if isinstance(data, dict) else snaps[0]["y"]
        if mindex and node is None:  # --year 记纪年年份，取那一年按年的节点
            node = next((i for i, s in enumerate(snaps) if s["y"] == year or (s["tp"] == "y" and s["_yr"] == year)), None)
        sn = snaps[node] if node is not None else next((s for s in snaps if s["y"] == year), None)
    if sn is None:
        sys.exit(f"没有 {year} 年的节点；可选：{[s['y'] for s in snaps]}")
    pool = geo.get("pool")
    if pool:  # 汉末三国式：疆域几何存于共享池，节点里只记编号
        for key in ("z", "p"):
            sn[key] = {u: pool[v] if isinstance(v, int) else v for u, v in sn.get(key, {}).items()}
    if flat:
        terr, extra, labels, light, dark = flat_model(mid, src, data, sn, view)
    else:
        if any(v and isinstance(v[0], list) for v in sn.get("lz", {}).values()):   # 一国几处注记（春秋、战国）
            sys.exit("这张图的国名注记一国可有几处（春秋、战国），请加 --flat")
        terr, extra, labels, light, dark = layered_model(mid, src, data, sn, view, mode)
    y = sn["_yr"] if mindex else sn["y"]
    yz, ye = (f"前{-y}", f"{-y} BC") if y < 0 else (str(y), str(y))
    if mindex and sn["tp"] == "m":
        yz, ye = f"{yz}.{sn['_m']}", f"{ye}, month {sn['_m']}"
    if monthly:
        yz = ye = f"{y}.{sn['m']:02d}"
    cap = f"zh: {yz}  {sn['ti'] if monthly else sn['t']}\nen: {ye}  {sn.get('te') or ''}\n"  # 缩略图说明的中英原文，取自该节点
    return assemble(mid, land, grat, rivers, terr, extra, labels), "".join(f"{t};" for t in light), "".join(f"{t};" for t in dark), cap  # 每个 token 以分号结尾，整行粘进去不会吞掉下一行


# ---------------------------------------------------------------- 首页
def hub_redraw(text, root):
    """照 hub/thumbs.toml 把首页源文件 text 里的缩略图（SVG 与三处颜色行）换成按 root/docs/ 里现在的页面重绘的，别的字节不动。
    返回（新的文字，与原来不同的卷，说明文字与节点标题对不上的卷）；run.py 的 --hub 用它更新，--check 用它比对"""
    try:
        import tomllib
    except ImportError:
        import tomli as tomllib
    try:
        cfg = tomllib.loads((root / "hub" / "thumbs.toml").read_text(encoding="utf8"))["thumb"]
        ids = [t["id"] for t in cfg]
        [t["era"] for t in cfg]
    except (OSError, ValueError) as e:   # TOML 语法错是 ValueError 的一种
        sys.exit(f"hub/thumbs.toml 读不出来：{e}")
    except KeyError as e:
        sys.exit(f"hub/thumbs.toml 漏写了 {e.args[0]}（每段 [[thumb]] 都要有 id 与 era）")
    if sorted(ids) != sorted(re.findall(r'<clipPath id="lc-([\w-]+)">', text)):
        sys.exit("hub/thumbs.toml 的 id 与 hub/index.html 里的缩略图（clipPath 的 lc-〈id〉）不是一一对应")
    stale, caps = [], []
    for t in cfg:
        t = dict(t)
        mid, era = t.pop("id"), t.pop("era")
        set_options(**{k: t.pop(k) for k in ("en", "zh", "fs", "at", "inframe") if k in t})
        try:
            svg, light, dark, cap = build(root / "docs" / era / "index.html", mid, **t)
        except (SystemExit, OSError, TypeError, ValueError, KeyError, AttributeError) as e:
            sys.exit(f"hub/thumbs.toml 的 {era}：{e}")
        i = text.index(f'<clipPath id="lc-{mid}">')
        a, b = text.rindex("<svg ", 0, i), text.index("</svg>", i) + len("</svg>")
        new = text[:a] + svg + text[b:]
        for line in cap.splitlines():   # 说明文字里要有节点的年份与中英标题
            tag, year, title = re.match(r"(zh|en): (\S.*?)  (.*)", line).groups()
            box = new[a + len(svg):new.index("</div>", a + len(svg))]
            if era not in caps and (title and f">{_esc(title)}</b>" not in box or not re.search(rf"(?<!\d){re.escape(year)}(?!\d)", box)):
                caps.append(era)
        rows = iter((light, dark, dark))   # 依次是 :root 与两个深色块
        new, n = re.subn(rf"(/\* 缩略图 {mid} \*/)[^\n]*", lambda m: f"{m[1]} {next(rows, '')}", new)
        if n != 3:
            sys.exit(f"hub/index.html 里「/* 缩略图 {mid} */」的颜色行应有三处（:root 与两个深色块），现在 {n} 处")
        if new != text:
            stale.append(era)
        text = new
    return text, stale, caps


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="为历代舆图总览页生成某张形势图的缩略图")
    ap.add_argument("html")
    ap.add_argument("--id", required=True, help="短代号，用作颜色 token 前缀与 clipPath id，如 zg / ts / st")
    ap.add_argument("--year", type=int, help="取哪个节点；缺省取该图打开时的节点（GEO.first），没有则取第一个")
    ap.add_argument("--node", type=int, help="按序号取节点（从 0 起），同一年有多个节点时用")
    ap.add_argument("--month", help="按月分节点的图（民国）按年月取节点，如 1937.12")
    ap.add_argument("--box", type=float, nargs=4, metavar=("W", "E", "S", "N"))
    ap.add_argument("--mode", default="zhen", choices=["zhen", "pol"])
    ap.add_argument("--blank", action="store_true")
    ap.add_argument("--flat", action="store_true", help="按国平涂，不画政权外框（春秋、战国）")
    ap.add_argument("--en", default="", help='补或改英文注记，如 "0=Eastern Jin;73=Northern Wei"')
    ap.add_argument("--zh", default="", help='改中文注记（如用短名），如 "88=伪蒙疆;80=陕甘宁边区"')
    ap.add_argument("--fs", default="", help='指定中文注记字号，如 "88=10;80=9"，也可写单位名，如 "淮夷=8"；0 为不标')
    ap.add_argument("--at", default="", help='把注记挪到指定位置（缩略图上的像素，左上角为 0,0），如 "173=80,204"，也可写单位名；用于被说明框盖住的注记')
    ap.add_argument("--inframe", default="", help='注记点在框外时改标在框内的单位，如 "4;12"，也可写单位名')
    ap.add_argument("--out", default=".")
    a = ap.parse_args()
    pairs = lambda s, f: {k.strip(): f(v) for k, v in (kv.split("=", 1) for kv in s.split(";") if "=" in kv)}
    xy = lambda v: tuple(map(float, v.split(",")))
    set_options(pairs(a.en, str.strip), pairs(a.zh, str.strip), pairs(a.fs, float), pairs(a.at, xy),
                [k.strip() for k in a.inframe.split(";") if k.strip()])
    svg, light, dark, cap = build(a.html, a.id, a.year, a.box, a.mode, a.blank, a.node, a.month, a.flat)
    os.makedirs(a.out, exist_ok=True)
    open(os.path.join(a.out, f"thumb-{a.id}.svg"), "w", encoding="utf8").write(svg)
    open(os.path.join(a.out, f"thumb-{a.id}.css.txt"), "w", encoding="utf8").write(f"/* light */ {light}\n/* dark */ {dark}\n")
    if cap:
        open(os.path.join(a.out, f"thumb-{a.id}.cap.txt"), "w", encoding="utf8").write(cap)
    print(f"thumb-{a.id}.svg  {len(svg):,} bytes")
    if cap: print(cap, end="")
