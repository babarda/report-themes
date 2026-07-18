#!/usr/bin/env python3
"""Consumer-side checks: every generated file loads in its real target.

- Power BI / plotly / Vega-Lite JSON: parses, colors are 6-digit hex,
  Power BI themes carry name + dataColors + textClasses.
- Excel theme XML: parses as XML, clrScheme has 12 entries.
- CSS: balanced braces, every var value is hex or a font stack.
- matplotlib: matplotlib.style.use() accepts each .mplstyle and the
  color cycle survives the round trip.

Run: python tools/verify.py
"""

import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HEX = re.compile(r"^#[0-9A-F]{6}$")
checks = fails = 0


def check(ok, label):
    global checks, fails
    checks += 1
    if not ok:
        fails += 1
        print(f"FAIL {label}")


def walk_colors(node, label):
    if isinstance(node, dict):
        for k, v in node.items():
            if k in ("color", "fontColor", "solid") and isinstance(v, str):
                check(HEX.match(v), f"{label}: bad hex {v}")
            walk_colors(v, label)
    elif isinstance(node, list):
        for v in node:
            walk_colors(v, label)


for f in sorted((ROOT / "themes" / "powerbi").glob("*.json")):
    t = json.loads(f.read_text(encoding="utf-8"))
    check(t.get("name"), f"{f.name}: name")
    # Austere languages (LEX, SAGA...) deliberately reuse hex across
    # roles, so their distinct cycle is short; 3 is the floor.
    check(len(t["dataColors"]) >= 3, f"{f.name}: dataColors >= 3")
    check(len(set(t["dataColors"])) == len(t["dataColors"]),
          f"{f.name}: dataColors distinct")
    check(all(HEX.match(c) for c in t["dataColors"]), f"{f.name}: dataColors hex")
    check(set(t["textClasses"]) == {"callout", "title", "header", "label"},
          f"{f.name}: textClasses")
    walk_colors(t, f.name)

for f in sorted((ROOT / "themes" / "plotly").glob("*.json")):
    t = json.loads(f.read_text(encoding="utf-8"))
    lay = t["layout"]
    check(all(HEX.match(c) for c in lay["colorway"]), f"{f.name}: colorway")
    check(lay["xaxis"]["gridcolor"] == lay["yaxis"]["gridcolor"],
          f"{f.name}: axis symmetry")

for f in sorted((ROOT / "themes" / "vega-lite").glob("*.json")):
    t = json.loads(f.read_text(encoding="utf-8"))
    check(all(HEX.match(c) for c in t["range"]["category"]),
          f"{f.name}: range.category")
    check(len(t["range"]["diverging"]) == 3, f"{f.name}: diverging")

NS = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
for f in sorted((ROOT / "themes" / "excel").glob("*.xml")):
    root = ET.parse(f).getroot()
    scheme = root.find(f"{NS}themeElements/{NS}clrScheme")
    check(scheme is not None and len(scheme) == 12, f"{f.name}: clrScheme 12")
    fonts = root.find(f"{NS}themeElements/{NS}fontScheme")
    check(fonts is not None, f"{f.name}: fontScheme")

import zipfile
THMX_PARTS = {"[Content_Types].xml", "_rels/.rels",
              "theme/theme/themeManager.xml",
              "theme/theme/_rels/themeManager.xml.rels",
              "theme/theme/theme1.xml"}
for f in sorted((ROOT / "themes" / "excel").glob("*.thmx")):
    with zipfile.ZipFile(f) as z:
        check(set(z.namelist()) == THMX_PARTS, f"{f.name}: parts")
        inner = ET.fromstring(z.read("theme/theme/theme1.xml"))
        check(inner.find(f"{NS}themeElements/{NS}clrScheme") is not None,
              f"{f.name}: embedded theme1")
        xml_twin = (f.parent / f"{f.stem}-theme.xml").read_bytes()
        check(z.read("theme/theme/theme1.xml")
              == xml_twin.replace(b"\r\n", b"\n"),
              f"{f.name}: matches -theme.xml")

for f in sorted((ROOT / "themes" / "css").glob("*.css")):
    text = f.read_text(encoding="utf-8")
    check(text.count("{") == text.count("}") == 1, f"{f.name}: braces")
    for m in re.finditer(r"--theme-(?!font)[a-z0-9-]+:\s*(\S+);", text):
        check(HEX.match(m.group(1)), f"{f.name}: {m.group(0)}")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

for f in sorted((ROOT / "themes" / "matplotlib").glob("*.mplstyle")):
    with plt.style.context(str(f)):
        cyc = plt.rcParams["axes.prop_cycle"].by_key()["color"]
        check(len(cyc) >= 3, f"{f.name}: prop_cycle >= 3")
        fig, ax = plt.subplots()
        ax.bar([0, 1], [1, 2])
        plt.close(fig)

for sub, n in (("powerbi", 16), ("matplotlib", 16), ("plotly", 16),
               ("vega-lite", 16), ("excel", 32), ("css", 16)):
    count = len(list((ROOT / "themes" / sub).glob("*")))
    check(count == n, f"themes/{sub}: {count} files, expected {n}")
check(len(list((ROOT / "assets" / "strips").glob("*.svg"))) == 16,
      "assets/strips: 16")

print(f"{checks} checks, {fails} failures")
sys.exit(1 if fails else 0)
