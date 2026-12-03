"""两卷键不同的同一政权（global/decisions.toml 的 [polities] merge，元明清第 6 批）。

清卷第 1 段（eras/qing/src/build.py）核对 1910 年 8 月衔接节点、根 run.py 的 --check（stale_late）都用这里，免得各存一份对照表。
merge 的各组按并查集连通（一组可有同一卷的几条，几组也可经第三卷的引用连在一起）。"""
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent


def cross_keys(a, b):
    """{a 卷的单位键: {b 卷里同属一个全局政权的单位键, …}}，只列两卷都有、键不同的"""
    dec = tomllib.loads((ROOT / "global" / "decisions.toml").read_text(encoding="utf8"))
    groups = dec.get("polities", {}).get("merge", [])
    parent = {}
    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for g in groups:
        for r in g[1:]:
            parent[find(r)] = find(g[0])
    comp = {}
    for r in list(parent):
        comp.setdefault(find(r), set()).add(r)
    out = {}
    for refs in comp.values():
        ka = {r.split(":", 1)[1] for r in refs if r.startswith(a + ":")}
        kb = {r.split(":", 1)[1] for r in refs if r.startswith(b + ":")}
        for k in ka:
            if kb - {k}:
                out.setdefault(k, set()).update(kb)
    return out
