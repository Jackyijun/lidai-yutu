# -*- coding: utf-8 -*-
"""清代形势图 · 构建参数。

改这里会影响底图的范围与精度；史料内容（归属、节点、条目等）在 content/ 目录。改完参数后重新运行 `python run.py`。
疆域由单仓的统一疆域引擎推算（era.toml 的 [engine]），颜色由单仓的 global/palette.toml 定。
归属点读宋元卷、元明卷（eras/songyuan/、eras/yuanming/，只读），1644 年衔接节点的归属照元明卷末节点；
1842 年起改用民国卷的点（eras/minguo-xinzhongguo/content/seeds/，只读），1910 年 8 月衔接节点与民国卷首节点核对。
"""
import tomllib
from pathlib import Path

# ---------------------------------------------------------------- 路径
ROOT = Path(__file__).resolve().parent.parent
REPO = ROOT.parent.parent
CONTENT = ROOT / "content"          # 手写的史料内容
GEODATA = ROOT / "geodata"          # 底图数据（里面的文件都是指向单仓 geodata/ 的符号链接）
NE_DIR = GEODATA / "ne"             # Natural Earth 1:10m GeoJSON
PROV_JSON = GEODATA / "prov.json"   # 今中国省界（简化）
BUILD = ROOT / "build"              # 中间产物 geo.json / data.json；本卷的产物是 ROOT / "source.json"
SONGYUAN = REPO / "eras" / "songyuan"   # 宋元卷：它的归属点（content/seeds.txt）元明卷共用，本卷也读
YUANMING = REPO / "eras" / "yuanming"   # 元明卷：明清共用它的点（content/seeds.txt、names.txt），1644 年节点照它（source.json）
MINGUO = REPO / "eras" / "minguo-xinzhongguo"   # 民国卷：1842 年起用它的点（content/seeds/*.txt），1910 年 8 月节点照它（source.json）

# ---------------------------------------------------------------- 底图来源（同宋元卷，固定到一个提交）
NE_COMMIT = "ca96624a56bd078437bca8184e78163e5039ad19"
NE_BASE = f"https://raw.githubusercontent.com/nvkelso/natural-earth-vector/{NE_COMMIT}/geojson"
NE_FILES = [
    "ne_10m_land",                        # 海陆
    "ne_10m_minor_islands",               # 小岛
    "ne_10m_lakes",                       # 湖泊
    "ne_10m_lakes_historic",              # 历史湖泊（咸海旧岸、罗布泊）
    "ne_10m_rivers_lake_centerlines",     # 河流
    "ne_10m_admin_0_countries_chn",       # 今国界（中国视角版本）
    "ne_10m_geography_regions_polys",     # 山地、沙漠多边形
]

# ---------------------------------------------------------------- 范围与投影
# 全图范围：同民国卷（26°E—180°、11°S—72°N），推算范围另扣去欧洲、非洲（era.toml [engine] 的 exclude）。
_ENGINE = tomllib.loads((ROOT / "era.toml").read_text(encoding="utf8"))["engine"]
EXTENT = tuple(_ENGINE["box"])        # 西, 东, 南, 北
EXCLUDE = _ENGINE.get("exclude", [])
# 底图范围：陆地、河湖、今国界画到这里。东界到 180°（民国卷把西经部分平移接到 215°，本卷的 build.py 没有那一段；180° 以东由全球底图画）
BASE_EXTENT = (5.0, 180.0, -30.0, 82.0)
PROJ = (25.0, 47.0, 32.0, 103.0)      # 旧版页面的投影参数（本卷没有旧版，只为写法与各卷一致；同民国卷）
FIRST = 1759                          # 首屏节点（年份）：平定回部，疆域定型（方案第一节第 9 项）

# ---------------------------------------------------------------- 底图简化（同宋元卷、元明卷）
SIMPLIFY_LAND = 0.018
LAND_MIN_AREA = 0.004
LAND_HOLE_MIN_AREA = 0.01
SIMPLIFY_BORDER = 0.02
SIMPLIFY_RIVER = 0.015
SIMPLIFY_LAKE = 0.01
RIVER_MAX_SCALERANK = 6   # 未命名河流保留到这一级（数字越小越大）

# ---------------------------------------------------------------- 英文
# 第 3 批（清前期）只译名称，按语与节点概述的英文第 5 批补：缺译暂时放过（过期仍报错），第 5 批去掉这一项
DRAFT_MISSING = True
