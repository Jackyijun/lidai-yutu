# -*- coding: utf-8 -*-
"""历代舆图 · 单仓构建入口。

  python run.py                    各卷全部构建：各卷第 1 段 → 统一引擎推算疆域 → v1 数据 → 新页面，再更新首页；产物收进 docs/
  python run.py zhanguo songyuan   只构建这几卷（短名见 python run.py --list）；照搬它们衔接节点的卷也一并重出 v1 与页面，
                                   第 1 段读它们整套归属的卷（宋元卷 → 元明卷）连第 1 段、疆域一起重算
  python run.py --html             各卷第 1 段只重新汇编、不重算疆域（须先完整构建过一次）
  python run.py --draft            英文有缺译或过期时也照常生成（缺译处显示中文），只供预览
  python run.py --web              不重算各卷，只由 eras/<短名>/source.json 与 engine.json 重建全局表、v1 数据和新页面
  python run.py --v1               只重建全局表（global/）与各卷 v1 数据包（build/v1/），不出页面
  python run.py --geo              重新生成地形晕渲与全球底图（geodata/relief/、geodata/world/），再出新页面；
                                   改了 core/geo/config.toml 里投影、分档、底图的参数后用。第一次运行会下载晕渲原图（约 42 MB）
  python run.py --hub              只更新首页：hub/index.html → docs/index.html
  python run.py --check            不构建，只核对 docs/、各卷 engine.json 与首页源文件是否最新
  python run.py --list             列出各卷短名

构建分三段（《规范-数据与构建》第一节）：
  1. 各卷自己的构建脚本 eras/<短名>/run.py 出归属、文字、条目与底图，存为 eras/<短名>/source.json（入库，是数据来源；
     不含疆域与配色）；
  2. core/v1/registry.py 由各卷 source.json 重建全局表，core/v1/build.py 转成 v1 数据包并套用第 3 步的改正（build/v1/，不入库）；
  3. core/web/assemble.py 由 v1 数据生成新页面 docs/<短名>/index.html（共用时间轴、深链接等，见 core/web/）；
     统一投影、全球底图、地形晕渲（第 4 步）由 core/geo/ 预先生成到 geodata/relief/、geodata/world/（入库），出页面时并入。
疆域由统一疆域引擎（core/engine/）按 v1 数据里的归属推算：各卷的 era.toml [engine] 都写 geometry = "engine"，结果存为
eras/<短名>/engine.json（入库），第 2 段生成 v1 时换进去（core/v1/engine_geom.py；衔接节点按 global/junctions.toml 照搬为准的一卷，
为准一卷的一块对上本卷几个单位时照搬外廓、内部按本卷单位细分）。秦汉卷 2026-11 起不再两遍构建。
颜色由 global/palette.toml 定（core/v1/overlay.py）。各卷原来的疆域计算与旧版页面 2026-11 架构整理第三批起退役。
"""
import argparse, hashlib, shutil, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DOCS = ROOT / "docs"

# (短名, 图名, 起止)；顺序即卷次
ERAS = [
    ("chunqiu",             "春秋列国形势图",             "前770—前476"),
    ("zhanguo",             "战国列国形势图",             "前475—前212"),
    ("qinhan",              "秦汉形势图",                 "前212—184"),
    ("hanmosanguo",         "汉末三国形势图",             "184—280"),
    ("liangjin-nanbeichao", "两晋十六国南北朝形势图",     "280—581"),
    ("suitang",             "隋至盛唐形势图",             "581—755"),
    ("tangsong",            "唐宋之际形势图",             "755—979"),
    ("songyuan",            "宋辽夏金元形势图",           "979—1279"),
    ("yuanming",            "元明形势图",                 "1279—1368"),
    ("minguo-xinzhongguo",  "民国至新中国初期形势图",     "1911—1954"),
]
SLUGS = [e[0] for e in ERAS]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None


# 第 1 段要读邻卷 source.json 的卷 → 读哪几卷：秦汉卷照搬战国卷末节点、汉末卷首节点的文字；元明卷读宋元卷的归属点与
# 1279 年节点的整套归属。这些卷放在所读的卷之后构建
READS = {"qinhan": ("zhanguo", "hanmosanguo"), "yuanming": ("songyuan",)}
# 所读的卷重建时，这几卷第 1 段也跟着重跑。秦汉卷读邻卷的文字、汉末卷 184 年的所属政权与点、战国卷的秦郡，暂不跟
# （衔接审定只查得出疆域）；元明卷读宋元卷整套归属，跟着重跑，--check 另有 stale_reader 核对
RERUN_WITH = ("yuanming",)


def build_order(slugs):
    """要构建的卷：补上跟着重跑的卷（按 READS 传递），排成所读的卷在前（拓扑序，同层按卷序）"""
    todo = list(slugs)
    changed = True
    while changed:
        changed = False
        for r in RERUN_WITH:
            if r not in todo and set(READS[r]) & set(todo):
                todo.append(r); changed = True
    out, left = [], set(todo)
    while left:
        ready = sorted((s for s in left if not set(READS.get(s, ())) & left), key=SLUGS.index)
        if not ready:
            sys.exit("READS 里有循环依赖：" + "、".join(sorted(left)))
        out += ready
        left -= set(ready)
    return out


def stale_reader(slug):
    """元明卷第 1 段读宋元卷：宋元卷的归属点、1279 年节点（归属、所属政权、别名、治所、斜线、标题、概述）与元明卷 1279 年
    对不上的（宋元卷改了，元明卷第 1 段没重跑），返回说明；对得上返回 None"""
    if slug != "yuanming" or not all((ROOT / "eras" / s / "source.json").exists() for s in ("songyuan", "yuanming")):
        return None
    import json
    sy, ym = (json.loads((ROOT / "eras" / s / "source.json").read_text(encoding="utf8")) for s in ("songyuan", "yuanming"))
    a, b = sy["geo"]["snaps"][-1], ym["geo"]["snaps"][0]
    ka, kb = [u["k"] for u in sy["data"]["units"]], [u["k"] for u in ym["data"]["units"]]
    sa, sb = sy["data"]["seeds"], ym["data"]["seeds"]
    def early(x):                                 # 1280 年以前的名称沿革（元明卷 names.txt 只在其后接写）
        nm, nme = x.get("nm") or [[0, x["n"]]], x.get("nme") or [x.get("ne")]
        k = len([n for n in nm if n[0] < 1280])
        return nm[:k], nme[:k]
    pt = lambda x: (x["id"], x["lon"], x["lat"], x.get("t"), x.get("mod"), x.get("mode"), x.get("ne"), early(x))
    own = [l.split()[0] for l in (ROOT / "eras" / "yuanming" / "content" / "seeds.txt").read_text(encoding="utf8").splitlines()
           if l.strip() and not l.lstrip().startswith("#")]
    if [pt(x) for x in sa] != [pt(x) for x in sb[:len(sa)]] or [x["id"] for x in sb[len(sa):]] != own:
        return "宋元卷的归属点改了，元明卷第 1 段没重跑（python run.py yuanming）"
    units = {ka[int(u)] for u in a["pol"]} | {ka[v] for v in a["pol"].values()}   # 占点的单位与它们的所属政权
    sub = lambda d, ks, f=lambda v: v: {ks[int(k)]: f(v) for k, v in d.items() if ks[int(k)] in units}
    same = ([ka[u] if u >= 0 else None for u in a["own"]] == [kb[u] if u >= 0 else None for u in b["own"][:len(sa)]]
            and sub(a["pol"], ka, lambda v: ka[v]) == sub(b["pol"], kb, lambda v: kb[v])
            and sub(a["lab"], ka) == sub(b["lab"], kb) and sub(a.get("labe", {}), ka) == sub(b.get("labe", {}), kb)
            and sub(a["seat"], ka, lambda v: sa[v]["id"]) == sub(b["seat"], kb, lambda v: sb[v]["id"])
            and {ka[i] for i in a["h"]} == {kb[i] for i in b["h"] if kb[i] in units}
            and all(a.get(k) == b.get(k) for k in ("t", "d", "te", "de")))
    return None if same else "宋元卷 1279 年节点改了，元明卷第 1 段没重跑（python run.py yuanming）"


def build_era(slug, html=False, draft=False):
    """第 1 段：各卷自己的构建脚本 → eras/<短名>/source.json"""
    d = ROOT / "eras" / slug
    (d / "build").mkdir(exist_ok=True)   # 有的卷（如唐宋）默认 build/ 已存在，全新克隆时没有
    args = [sys.executable, "run.py"] + (["--html"] if html else []) + (["--draft"] if draft else [])
    print(f"\n==== {slug} ====", flush=True)
    t0 = time.time()
    r = subprocess.run(args, cwd=d)
    if r.returncode != 0:
        sys.exit(f"失败：{slug}")
    print(f"==== {slug} 完成（{time.time() - t0:.0f}s）→ eras/{slug}/source.json", flush=True)


def run_core(eras, web=True, geo=False, lenient=False):
    """第 2、3 段：全局表 → v1 数据 →（地形晕渲与全球底图）→ 新页面。
    lenient：已换到引擎的卷 engine.json 过期或缺了，这一遍先不带疆域（重算疆域之前出 v1、供引擎读归属用）"""
    steps = [("v1/registry.py", ["--lenient"] if lenient else []), ("v1/build.py", eras + (["--lenient"] if lenient else []))]
    if geo: steps += [("geo/relief.py", eras), ("geo/world.py", eras)]
    if web: steps += [("web/assemble.py", eras)]
    for script, extra in steps:
        r = subprocess.run([sys.executable, str(ROOT / "core" / script)] + extra, cwd=ROOT)
        if r.returncode != 0:
            sys.exit(f"失败：core/{script}")


def migrated_eras():
    """疆域取统一引擎结果的卷（era.toml [engine] geometry = "engine"；2026-11 起各卷都是）"""
    try:
        import tomllib
    except ImportError:
        import tomli as tomllib
    return [s for s in SLUGS if tomllib.loads((ROOT / "eras" / s / "era.toml").read_text(encoding="utf8")).get("engine", {}).get("geometry") == "engine"]


def engine_pages(slugs, html=False):
    """按刚出的归属重算疆域 → eras/<短名>/engine.json（入库），第 2 段生成 v1 时换进去"""
    todo = [s for s in slugs if s in migrated_eras()]
    if not todo or html:
        return
    run_core([], web=False, lenient=True)
    for slug in todo:
        r = subprocess.run([sys.executable, str(ROOT / "core" / "engine" / "build.py"), slug], cwd=ROOT)
        if r.returncode != 0:
            sys.exit(f"失败：core/engine/build.py {slug}")
        shutil.copyfile(ROOT / "build" / "engine" / f"{slug}.json", ROOT / "eras" / slug / "engine.json")
        print(f"==== {slug} 疆域 → eras/{slug}/engine.json", flush=True)


def dependents(slugs):
    """以这几卷为准、照搬它们衔接节点的另一卷（global/junctions.toml 里 kind = "shared" 的）：为准的一卷重算了疆域，
    照搬它的卷 v1 与页面也要重出，否则 --check 查不出（它只比各卷自己的输入）"""
    try:
        import tomllib
    except ImportError:
        import tomli as tomllib
    t = tomllib.loads((ROOT / "global" / "junctions.toml").read_text(encoding="utf8"))
    out = []
    for j in t.get("junction", []):
        if j.get("kind") == "shared" and j.get("owner") in slugs:
            other = j["to"] if j["owner"] == j["from"] else j["from"]
            if other not in slugs and other not in out:
                out.append(other)
    return out


def build_hub():
    shutil.copyfile(ROOT / "hub" / "index.html", DOCS / "index.html")
    print("首页 → docs/index.html")


def check():
    sys.path.insert(0, str(ROOT / "core" / "web"))
    sys.path.insert(0, str(ROOT / "core" / "v1"))
    sys.path.insert(0, str(ROOT / "core" / "engine"))
    import json
    import assemble
    import data as DA
    bad = 0
    for slug, title, years in ERAS:
        src, pub = ROOT / "eras" / slug / "source.json", DOCS / slug / "index.html"
        v1 = ROOT / "build" / "v1" / f"{slug}.json"
        notes = []
        if not src.exists():
            notes.append("缺 source.json"); bad += 1
        if not pub.exists():
            notes.append("docs/ 里缺这一卷"); bad += 1
        elif not v1.exists():
            notes.append("还没生成 v1 数据（无从比对新页面）")
        else:
            b = json.loads(v1.read_text(encoding="utf8"))
            if assemble.render(slug, b) != pub.read_text(encoding="utf8"):
                notes.append("docs/ 不是由当前 v1 数据生成的"); bad += 1
            if slug in migrated_eras():
                eng = ROOT / "eras" / slug / "engine.json"
                if not eng.exists() or json.loads(eng.read_text(encoding="utf8"))["meta"].get("input") != DA.fingerprint(slug, b):
                    notes.append("engine.json 不是按当前归属算的（python run.py " + slug + " 重算）"); bad += 1
        if src.exists() and (msg := stale_reader(slug)):
            notes.append(msg); bad += 1
        print(f"  {slug:20s} {title}（{years}）  {'；'.join(notes) or '一致'}")
    hub = "一致" if sha(DOCS / "index.html") == sha(ROOT / "hub" / "index.html") else "不一致"
    if hub != "一致":
        bad += 1
    print(f"  {'hub':20s} 历代舆图首页  {hub}")
    return bad


def main():
    ap = argparse.ArgumentParser(description="历代舆图单仓构建")
    ap.add_argument("eras", nargs="*", metavar="短名", help="只构建这几卷；不写则全部")
    ap.add_argument("--html", action="store_true", help="各卷第 1 段只重新汇编、不重算疆域")
    ap.add_argument("--draft", action="store_true", help="英文缺译时也照常生成")
    ap.add_argument("--web", action="store_true", help="不重算各卷，只重建全局表、v1 数据和新页面")
    ap.add_argument("--v1", action="store_true", help="只重建全局表与 v1 数据包")
    ap.add_argument("--geo", action="store_true", help="重新生成地形晕渲与全球底图，再出新页面")
    ap.add_argument("--hub", action="store_true", help="只更新首页")
    ap.add_argument("--check", action="store_true", help="只核对 docs/ 与各卷 engine.json 是否最新")
    ap.add_argument("--list", action="store_true", help="列出各卷短名")
    a = ap.parse_args()
    if a.list:
        for slug, title, years in ERAS:
            print(f"{slug:20s} {title}（{years}）")
        return
    if a.check:
        sys.exit(1 if check() else 0)
    unknown = [e for e in a.eras if e not in SLUGS]
    if unknown:
        sys.exit(f"没有这一卷：{'、'.join(unknown)}（python run.py --list 查看）")
    if a.v1 or a.web or a.geo:
        run_core(a.eras, web=a.web or a.geo, geo=a.geo)
        return
    DOCS.mkdir(exist_ok=True)
    (DOCS / ".nojekyll").touch()
    if not a.hub:
        todo = build_order(a.eras or SLUGS)
        for slug in todo:
            build_era(slug, a.html, a.draft)
        engine_pages(todo, a.html)
        run_core(todo + [d for d in dependents(todo) if d not in todo] if a.eras else [])
    build_hub()


if __name__ == "__main__":
    main()
