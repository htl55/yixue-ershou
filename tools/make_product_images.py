"""生成商品 SVG 插画（本地文件，无外部依赖）。"""
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "app" / "static" / "img"
OUT.mkdir(parents=True, exist_ok=True)

# (文件名, 主色, 辅色, emoji, 背景渐变)
ITEMS = [
    ("math_book.svg", "#4c7dd0", "#2b5aa0", "📐", ("#e8effa", "#d4e2f6")),
    ("python_book.svg", "#3f9d5a", "#2b7a42", "🐍", ("#e7f3ec", "#d3ecdd")),
    ("linear_book.svg", "#8a6fd0", "#6a4fb0", "📘", ("#efeafa", "#ded2f4")),
    ("ipad.svg", "#5b6b7d", "#3d4c5c", "💻", ("#edf1f5", "#dbe3ea")),
    ("mouse.svg", "#d05a5a", "#a83d3d", "🖱️", ("#faecec", "#f2d8d8")),
    ("band.svg", "#3aa0a8", "#267a82", "⌚", ("#e8f5f6", "#d3eaec")),
    ("lamp.svg", "#e0a23c", "#b97f1e", "💡", ("#faf3e4", "#f3e6c8")),
    ("boxes.svg", "#7a9464", "#5d7a48", "📦", ("#eef4e8", "#dfead3")),
    ("racket.svg", "#3c8ec4", "#2a6e9e", "🏸", ("#e9f2f9", "#d5e5f2")),
    ("basketball.svg", "#d98a3d", "#b06a20", "🏀", ("#faeee0", "#f3dfc4")),
    ("backpack.svg", "#4da88f", "#31806a", "🎒", ("#e7f3ef", "#d2e9e0")),
    ("shoes.svg", "#c46a9e", "#9e4a7c", "👟", ("#f8ecf4", "#f0d9e9")),
    ("default.svg", "#8aa0b5", "#64809b", "🛒", ("#eef2f6", "#dde5ec")),
]

TPL = """<svg xmlns="http://www.w3.org/2000/svg" width="480" height="360" viewBox="0 0 480 360">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{c1}"/>
      <stop offset="1" stop-color="{c2}"/>
    </linearGradient>
  </defs>
  <rect width="480" height="360" fill="url(#bg)"/>
  <circle cx="404" cy="64" r="86" fill="{main}" opacity="0.14"/>
  <circle cx="58" cy="308" r="110" fill="{main}" opacity="0.10"/>
  <rect x="132" y="88" width="216" height="168" rx="26" fill="#ffffff" opacity="0.88"/>
  <text x="240" y="196" font-size="92" text-anchor="middle">{emoji}</text>
  <text x="240" y="286" font-size="24" font-weight="bold" fill="{main}" text-anchor="middle">{label}</text>
</svg>
"""

LABELS = {
    "math_book.svg": "高等数学教材",
    "python_book.svg": "Python 编程",
    "linear_book.svg": "线性代数",
    "ipad.svg": "iPad 平板",
    "mouse.svg": "游戏鼠标",
    "band.svg": "小米手环",
    "lamp.svg": "宿舍台灯",
    "boxes.svg": "收纳三件套",
    "racket.svg": "羽毛球拍",
    "basketball.svg": "篮球",
    "backpack.svg": "双肩书包",
    "shoes.svg": "运动跑鞋",
    "default.svg": "易学二手",
}

for fname, main, dark, emoji, (c1, c2) in ITEMS:
    svg = TPL.format(c1=c1, c2=c2, main=main, emoji=emoji, label=LABELS[fname])
    (OUT / fname).write_text(svg, encoding="utf-8")
    print("write", fname)

print("done:", len(ITEMS), "svg files ->", OUT)
