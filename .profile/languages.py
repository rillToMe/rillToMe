import json
import re
import xml.etree.ElementTree as ET
from html import escape
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen


config = json.loads(Path("profile.json").read_text(encoding="utf-8"))
query = urlencode({
    "username": config["login"],
    "layout": "compact",
    "langs_count": 6,
    "hide_border": "true",
})
url = f"https://github-readme-stats.vercel.app/api/top-langs/?{query}"
with urlopen(url, timeout=30) as response:
    source = ET.fromstring(response.read())
languages = []
for node in source.iter():
    if node.tag.endswith('}text'):
        match = re.fullmatch(r"(.+?)\s+(\d+(?:\.\d+)?)%", "".join(node.itertext()).strip())
        if match:
            languages.append((match[1], float(match[2])))
if len(languages) != 6 or not 99 <= sum(value for _, value in languages) <= 101:
    raise ValueError("Language API did not return six valid language percentages")

palettes = {
    "dark": ("#a78bfa", "#60a5fa", "#e6a17c", "#4dd4b0", "#f084c4", "#facc55"),
    "light": ("#7044cc", "#2167ba", "#b34d21", "#007c65", "#b52778", "#936400"),
}
for theme, colors in palettes.items():
    asset = Path(f"assets/stats-{theme}.svg")
    svg = asset.read_text(encoding="utf-8")
    foreground = re.search(r'<text[^>]*fill="([^"]+)"', svg).group(1)
    old_chart = re.search(r'<g id="language-chart">|<text[^>]*y="322(?:\.0)?"', svg)
    prefix = svg[:old_chart.start()] if old_chart else svg.removesuffix('</svg>')
    prefix = re.sub(r'height="\d+"', 'height="426"', prefix, count=1)
    prefix = re.sub(r'viewBox="0 0 840 \d+"', 'viewBox="0 0 840 426"', prefix, count=1)
    prefix = re.sub(r'(<rect width="840" height=")\d+', r'\g<1>426', prefix, count=1)
    parts = [f'<g id="language-chart"><text x="28" y="322" fill="{foreground}" style="font-size:14px;font-weight:600;">{escape(config["stats"]["languages"])}</text>']
    total = sum(value for _, value in languages)
    x = 28
    for index, (name, value) in enumerate(languages):
        width = 764 * value / total
        color = colors[index]
        parts.append(f'<rect x="{x:.2f}" y="334" width="{width:.2f}" height="14" rx="7" fill="{color}"/>')
        x += width + 4
        lx = 28 + index % 3 * 262
        ly = 367 + index // 3 * 26
        parts.append(f'<circle cx="{lx + 5}" cy="{ly}" r="5" fill="{color}"/><text x="{lx + 15}" y="{ly + 5}" fill="{foreground}" style="font-size:14px;font-weight:500;">{escape(name)} {value:.2f}%</text>')
    asset.write_text(prefix + ''.join(parts) + '</g></svg>', encoding="utf-8")

path = Path("README.md")
readme = path.read_text(encoding="utf-8")
readme = re.sub(r'\n<picture>[^\n]*alt="Most Used Languages"[^\n]*</picture>\n', '', readme)
path.write_text(readme, encoding="utf-8")
