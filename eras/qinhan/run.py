# -*- coding: utf-8 -*-
"""秦汉形势图 · 构建本卷的第 1 段：python run.py → source.json（单仓的 core/ 再由它出 v1 与新页面）。

  python run.py            史料 → 归属、文字与条目 → source.json（不含疆域）
  python run.py --html     只重新汇编 source.json（build/ 已有上一次的结果时用）
  python run.py --base     先重新生成底图 geodata/base.json（改了 src/basemap.py 时用）

疆域同其余八卷，由统一引擎推算（core/engine），结果存为 eras/qinhan/engine.json；在仓库根目录用 python run.py qinhan
构建：出 source.json → 转成 v1 数据包 → 推算疆域 → 生成 v1 时换进去（core/v1/engine_geom.py，衔接节点照搬邻卷）。
"""
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"


def step(title, script, args=()):
    print(f"\n== {title} ==")
    t0 = time.time()
    if subprocess.run([sys.executable, str(script), *args], cwd=ROOT).returncode != 0:
        sys.exit(f"失败：{title}")
    print(f"   用时 {time.time() - t0:.1f}s")


def main():
    a = sys.argv[1:]
    if "--base" in a:
        step("底图", SRC / "basemap.py")
    if "--html" not in a:
        step("归属与条目", SRC / "build.py")
    step("汇编 source.json", SRC / "assemble.py")
    print(f"\n完成：{ROOT / 'source.json'}")


if __name__ == "__main__":
    main()
