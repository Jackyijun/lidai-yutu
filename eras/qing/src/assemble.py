# -*- coding: utf-8 -*-
"""清代形势图：把 build/geo.json、build/data.json 与 content/en/ 的英文汇编成本卷的 source.json（单仓第 1 段的产物）。

  python src/assemble.py           严格：有缺译或过期的英文就报错退出
  python src/assemble.py --draft   草稿：缺译、过期处临时显示中文，只给警告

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
    """draft：True 缺译、过期都放过（--draft）；"missing" 只放过缺译；False 都报错"""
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
    """与邻卷共用的英文须与邻卷相同：1644 年节点（与元明卷）、1910 年 8 月节点（与民国卷，民国卷的键写 1910.08）的 t、d，
    时间轴短标题的那一行；1910 年 8 月节点的年号也同民国卷。共用点与别名的英文本卷直接读元明卷的（src/i18n.py 的 BASE），不另存"""
    en = lambda root, f: json.loads((root / "content" / "en" / f).read_text(encoding="utf8"))
    bad = []
    for key, other, okey, ks, who in (("1644", C.YUANMING, "1644", ("t", "d"), "元明卷"), ("1910.8", C.MINGUO, "1910.08", ("era", "t", "d"), "民国卷")):
        mine, theirs = en(C.ROOT, "snaps.json").get(key, {}), en(other, "snaps.json").get(okey, {})
        bad += [f"snaps.json {key} 的 {k}（照{who}）" for k in ks if mine.get(k) != theirs.get(k)]
        row = lambda root: next((l for l in (root / "short.tsv").read_text(encoding="utf8").splitlines() if l.startswith(key + "\t")), None)
        if row(C.ROOT) != row(other):
            bad.append(f"short.tsv 的 {key} 行（照{who}）")
    if bad:
        sys.exit("   与邻卷共用的英文不同（照抄邻卷 content/en/ 与 short.tsv）：" + "、".join(bad))


def main():
    draft = "--draft" in sys.argv[1:] or ("missing" if getattr(C, "DRAFT_MISSING", False) else False)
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
