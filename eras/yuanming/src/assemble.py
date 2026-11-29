# -*- coding: utf-8 -*-
"""把 build/geo.json、build/data.json 与 content/en/ 的英文汇编成本卷的 source.json（单仓第 1 段的产物）。

  python src/assemble.py           严格：有缺译或过期的英文就报错退出
  python src/assemble.py --draft   草稿：缺译、过期处临时显示中文，只给警告
第 2 批补齐英文按语以前 config.DRAFT = True：缺译不报错（暂显中文），过期的英文照常报错。

source.json 是旧版页面里内嵌的 GEO、DATA，不含疆域与配色：疆域由统一疆域引擎推算（本卷的 engine.json），
颜色由单仓的 global/palette.toml 定，新页面由单仓 core/web/ 生成（架构整理第三批起本卷不再出页面）。
"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C
import i18n
sys.path.insert(0, str(C.ROOT.parent.parent / "core" / "v1"))
import legacy

def check_english(geo, data, draft):
    """draft：True 缺译、过期都放过（--draft）；"missing" 只放过缺译（config.DRAFT）；False 都报错"""
    missing, stale, unlocked = i18n.check(geo, data)
    from collections import Counter
    bad = missing + stale
    if unlocked:
        print(f"   提醒：{len(unlocked)} 条英文未登记指纹（改完英文后运行 python tools/i18n.py lock）")
    if not bad:
        print("   英文：齐全")
        return
    msg = (f"英文缺译 {len(missing)} 条、过期 {len(stale)} 条："
           + "、".join(f"{f} {n}" for f, n in Counter(f for f, _, _ in bad).items())
           + "。运行 python tools/i18n.py todo 查看清单。")
    if not draft or (draft == "missing" and stale):
        sys.exit("   " + msg + "\n   如只想先看效果，用 python run.py --html --draft（缺译处显示中文）。")
    print("   草稿模式，" + msg)


def junction_english():
    """与宋元卷共用的英文须与宋元卷相同：1279 年节点的 t、d（年号本卷另写）、共用点的今地与名称（seeds.json，本卷 names.txt
    加的名称除外）、宋元卷 1279 年用到的别名（labels.json）、时间轴短标题的 1279 行。宋元卷改了英文，这里照抄"""
    en = lambda root, f: json.loads((root / "content" / "en" / f).read_text(encoding="utf8"))
    bad = []
    mine, theirs = en(C.ROOT, "snaps.json").get("1279", {}), en(C.SONGYUAN, "snaps.json").get("1279", {})
    bad += [f"snaps.json 1279 的 {k}" for k in ("t", "d") if mine.get(k) != theirs.get(k)]
    ms, ts = en(C.ROOT, "seeds.json"), en(C.SONGYUAN, "seeds.json")
    for k, t in ts.items():
        m = ms.get(k, {})
        if m.get("mod") != t.get("mod"):
            bad.append(f"seeds.json {k} 的 mod")
        bad += [f"seeds.json {k} 的名称 {n}" for n, e in (t.get("n") or {}).items() if (m.get("n") or {}).get(n) != e]
    sy = json.loads((C.SONGYUAN / "source.json").read_text(encoding="utf8"))["geo"]["snaps"][-1]
    ml, tl = en(C.ROOT, "labels.json"), en(C.SONGYUAN, "labels.json")
    bad += [f"labels.json {l}" for l in sorted(set(sy["lab"].values())) if ml.get(l) != tl.get(l)]
    row = lambda root: next((l for l in (root / "short.tsv").read_text(encoding="utf8").splitlines() if l.startswith("1279\t")), None)
    if row(C.ROOT) != row(C.SONGYUAN):
        bad.append("short.tsv 的 1279 行")
    if bad:
        sys.exit("   与宋元卷共用的英文不同（照抄宋元卷 content/en/ 与 short.tsv）：" + "、".join(bad[:20]) + ("…" if len(bad) > 20 else ""))


def main():
    draft = True if "--draft" in sys.argv[1:] else "missing" if C.DRAFT else False   # 英文按语第 2 批补齐以前，缺译处暂显中文
    junction_english()
    geo = json.loads((C.BUILD / "geo.json").read_text(encoding="utf8"))
    data = json.loads((C.BUILD / "data.json").read_text(encoding="utf8"))
    check_english(geo, data, draft)
    geo, data = i18n.attach(geo, data)
    geo["first"] = C.FIRST
    out = C.ROOT / "source.json"
    legacy.write_source(out, geo, data, inline=False)
    print("wrote", out, out.stat().st_size // 1024, "KB")

if __name__ == "__main__":
    main()
