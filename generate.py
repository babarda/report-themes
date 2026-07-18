#!/usr/bin/env python3
"""Generate every theme format from the vendored OVP design-language tokens.

Reads tokens/DL-*.json (pinned copies from the Open Visualization
Protocol, see tokens/SOURCE.md) and writes, per language:

  themes/powerbi/<name>.json      Power BI report theme
  themes/matplotlib/<name>.mplstyle
  themes/plotly/<name>.json       plotly layout template
  themes/vega-lite/<name>.json    Vega-Lite config object
  themes/excel/<name>-theme.xml   Office theme1.xml (for zip-level swaps)
  themes/excel/<name>.thmx        Office theme package (Browse for Themes)
  themes/css/<name>.css           CSS custom properties
  assets/strips/<name>.svg        swatch strip for the README

Every color is a role from the token palette; nothing is invented here.
The categorical cycle mirrors the protocol's stacked-segment role order
(primary, muted, benchmark or hairline), then the sentiment roles
(positive, negative), then the language's own accent roles.

Usage:
  python generate.py          regenerate everything in place
  python generate.py --check  regenerate to a temp dir and fail on drift
"""

import io
import json
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROTOCOL_URL = "https://github.com/babarda/open-visualization-protocol"
PROTOCOL_REF = "v1.0"
PROTOCOL_COMMIT = "a4e50a3c74a3cc7416ee0cf560beb86a195f8d23"

# Accent roles a language may declare beyond the shared set, in the
# order they join the categorical cycle.
EXTRA_ROLES = ("warning", "info", "water", "indigo")

NEUTRAL_ROLES = ("background", "panel", "ink", "body", "hairline", "gridline")


def load_tokens():
    files = sorted((ROOT / "tokens").glob("DL-*.json"))
    return [json.loads(f.read_text(encoding="utf-8")) for f in files]


def slug(tok):
    return tok["name"].lower()


def first_family(stack):
    """'\\'EB Garamond\\',Georgia,serif' -> 'EB Garamond'."""
    return stack.split(",")[0].strip().strip("'\"")


def generic_family(stack):
    last = stack.split(",")[-1].strip()
    return last if last in ("serif", "sans-serif", "monospace") else "sans-serif"


def css_stack(stack):
    """Token stacks carry no spaces after commas; readable CSS does."""
    return ", ".join(part.strip() for part in stack.split(","))


def cycle(pal):
    """Categorical color cycle, protocol segment-role order first."""
    cols = [pal["primary"]]
    if "primaryDark" in pal:
        cols.append(pal["primaryDark"])
    cols.append(pal["muted"])
    cols.append(pal.get("benchmark", pal["hairline"]))
    cols += [pal["positive"], pal["negative"]]
    for role in EXTRA_ROLES:
        if role in pal:
            cols.append(pal[role])
    seen = set()
    return [c for c in cols if not (c in seen or seen.add(c))]


# ---------------------------------------------------------------- formats

def powerbi_theme(tok):
    pal = tok["palette"]
    display = first_family(tok["fonts"]["display"]["family"])
    body = first_family(tok["fonts"]["body"]["family"])

    def solid(color):
        return {"solid": {"color": color}}

    return {
        "name": tok["name"],
        "dataColors": cycle(pal),
        "foreground": pal["ink"],
        "background": pal["background"],
        "tableAccent": pal["primary"],
        "good": pal["positive"],
        "bad": pal["negative"],
        "neutral": pal.get("warning", pal["muted"]),
        "textClasses": {
            "callout": {"fontFace": display, "color": pal["ink"], "fontSize": 28},
            "title": {"fontFace": display, "color": pal["ink"], "fontSize": 14},
            "header": {"fontFace": body, "color": pal["ink"], "fontSize": 12},
            "label": {"fontFace": body, "color": pal["body"], "fontSize": 10},
        },
        "visualStyles": {
            "*": {
                "*": {
                    "background": [{"color": solid(pal["background"]),
                                    "transparency": 0}],
                    "border": [{"show": False,
                                "color": solid(pal["hairline"])}],
                    "title": [{"fontColor": solid(pal["ink"]),
                               "fontFamily": display,
                               "alignment": "left"}],
                    "labels": [{"color": solid(pal["body"])}],
                    "categoryAxis": [{"labelColor": solid(pal["body"]),
                                      "titleColor": solid(pal["body"]),
                                      "gridlineColor": solid(pal["gridline"])}],
                    "valueAxis": [{"labelColor": solid(pal["body"]),
                                   "titleColor": solid(pal["body"]),
                                   "gridlineColor": solid(pal["gridline"])}],
                    "legend": [{"labelColor": solid(pal["body"])}],
                }
            },
            "page": {
                "*": {
                    "background": [{"color": solid(pal["background"]),
                                    "transparency": 0}],
                }
            },
        },
    }


def mplstyle(tok):
    pal = tok["palette"]
    body_stack = tok["fonts"]["body"]["family"]
    generic = generic_family(body_stack)
    families = [first_family(p) for p in body_stack.split(",")[:-1]]
    families.append("DejaVu Serif" if generic == "serif" else "DejaVu Sans")

    def h(color):
        return color.lstrip("#")

    cyc = ", ".join(f"'{h(c)}'" for c in cycle(pal))
    lines = [
        f"# {tok['name']} ({tok['code']}) - {tok['philosophy']['motto']}",
        f"# Generated from the Open Visualization Protocol {PROTOCOL_REF} tokens.",
        f"figure.facecolor: {h(pal['background'])}",
        f"savefig.facecolor: {h(pal['background'])}",
        f"axes.facecolor: {h(pal['background'])}",
        f"text.color: {h(pal['ink'])}",
        f"axes.titlecolor: {h(pal['ink'])}",
        f"axes.labelcolor: {h(pal['body'])}",
        f"axes.edgecolor: {h(pal['hairline'])}",
        "axes.linewidth: 1.0",
        f"xtick.color: {h(pal['body'])}",
        f"ytick.color: {h(pal['body'])}",
        "axes.grid: True",
        "axes.axisbelow: True",
        f"grid.color: {h(pal['gridline'])}",
        "grid.linewidth: 1.0",
        "axes.spines.top: False",
        "axes.spines.right: False",
        f"axes.prop_cycle: cycler('color', [{cyc}])",
        f"font.family: {generic}",
        f"font.{'serif' if generic == 'serif' else 'sans-serif'}: "
        + ", ".join(families),
        "legend.frameon: False",
    ]
    return "\n".join(lines) + "\n"


def plotly_template(tok):
    pal = tok["palette"]
    axis = {
        "gridcolor": pal["gridline"],
        "linecolor": pal["hairline"],
        "zerolinecolor": pal["hairline"],
        "tickcolor": pal["hairline"],
        "tickfont": {"color": pal["body"]},
        "title": {"font": {"color": pal["body"]}},
    }
    return {
        "layout": {
            "colorway": cycle(pal),
            "paper_bgcolor": pal["background"],
            "plot_bgcolor": pal["background"],
            "font": {"family": css_stack(tok["fonts"]["body"]["family"]),
                     "color": pal["body"]},
            "title": {"font": {"family": css_stack(tok["fonts"]["display"]["family"]),
                               "color": pal["ink"]}},
            "xaxis": axis,
            "yaxis": axis,
            "legend": {"font": {"color": pal["body"]}},
            "colorscale": {
                "sequential": [[0, pal["background"]], [1, pal["primary"]]],
                "diverging": [[0, pal["negative"]],
                              [0.5, pal["background"]],
                              [1, pal["positive"]]],
            },
        }
    }


def vegalite_config(tok):
    pal = tok["palette"]
    body = css_stack(tok["fonts"]["body"]["family"])
    display = css_stack(tok["fonts"]["display"]["family"])
    axis = {
        "gridColor": pal["gridline"],
        "domainColor": pal["hairline"],
        "tickColor": pal["hairline"],
        "labelColor": pal["body"],
        "titleColor": pal["body"],
        "labelFont": body,
        "titleFont": body,
    }
    return {
        "background": pal["background"],
        "view": {"stroke": "transparent"},
        "range": {
            "category": cycle(pal),
            "ramp": [pal["background"], pal["primary"]],
            "heatmap": [pal["background"], pal["primary"]],
            "diverging": [pal["negative"], pal["background"], pal["positive"]],
        },
        "axis": axis,
        "legend": {"labelColor": pal["body"], "titleColor": pal["body"],
                   "labelFont": body, "titleFont": body},
        "title": {"font": display, "color": pal["ink"],
                  "fontSize": 16, "anchor": "start"},
    }


# Standard Office format scheme, unchanged in every generated theme.
FMT_SCHEME = """  <a:fmtScheme name="Office">
   <a:fillStyleLst>
    <a:solidFill><a:schemeClr val="phClr"/></a:solidFill>
    <a:gradFill rotWithShape="1"><a:gsLst>
     <a:gs pos="0"><a:schemeClr val="phClr"><a:lumMod val="110000"/><a:satMod val="105000"/><a:tint val="67000"/></a:schemeClr></a:gs>
     <a:gs pos="50000"><a:schemeClr val="phClr"><a:lumMod val="105000"/><a:satMod val="103000"/><a:tint val="73000"/></a:schemeClr></a:gs>
     <a:gs pos="100000"><a:schemeClr val="phClr"><a:lumMod val="105000"/><a:satMod val="109000"/><a:tint val="81000"/></a:schemeClr></a:gs>
    </a:gsLst><a:lin ang="5400000" scaled="0"/></a:gradFill>
    <a:gradFill rotWithShape="1"><a:gsLst>
     <a:gs pos="0"><a:schemeClr val="phClr"><a:satMod val="103000"/><a:lumMod val="102000"/><a:tint val="94000"/></a:schemeClr></a:gs>
     <a:gs pos="50000"><a:schemeClr val="phClr"><a:satMod val="110000"/><a:lumMod val="100000"/><a:shade val="100000"/></a:schemeClr></a:gs>
     <a:gs pos="100000"><a:schemeClr val="phClr"><a:lumMod val="99000"/><a:satMod val="120000"/><a:shade val="78000"/></a:schemeClr></a:gs>
    </a:gsLst><a:lin ang="5400000" scaled="0"/></a:gradFill>
   </a:fillStyleLst>
   <a:lnStyleLst>
    <a:ln w="6350" cap="flat" cmpd="sng" algn="ctr"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:prstDash val="solid"/><a:miter lim="800000"/></a:ln>
    <a:ln w="12700" cap="flat" cmpd="sng" algn="ctr"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:prstDash val="solid"/><a:miter lim="800000"/></a:ln>
    <a:ln w="19050" cap="flat" cmpd="sng" algn="ctr"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:prstDash val="solid"/><a:miter lim="800000"/></a:ln>
   </a:lnStyleLst>
   <a:effectStyleLst>
    <a:effectStyle><a:effectLst/></a:effectStyle>
    <a:effectStyle><a:effectLst/></a:effectStyle>
    <a:effectStyle><a:effectLst><a:outerShdw blurRad="57150" dist="19050" dir="5400000" algn="ctr" rotWithShape="0"><a:srgbClr val="000000"><a:alpha val="63000"/></a:srgbClr></a:outerShdw></a:effectLst></a:effectStyle>
   </a:effectStyleLst>
   <a:bgFillStyleLst>
    <a:solidFill><a:schemeClr val="phClr"/></a:solidFill>
    <a:solidFill><a:schemeClr val="phClr"><a:tint val="95000"/><a:satMod val="170000"/></a:schemeClr></a:solidFill>
    <a:gradFill rotWithShape="1"><a:gsLst>
     <a:gs pos="0"><a:schemeClr val="phClr"><a:tint val="93000"/><a:satMod val="150000"/><a:shade val="98000"/><a:lumMod val="102000"/></a:schemeClr></a:gs>
     <a:gs pos="50000"><a:schemeClr val="phClr"><a:tint val="98000"/><a:satMod val="130000"/><a:shade val="90000"/><a:lumMod val="103000"/></a:schemeClr></a:gs>
     <a:gs pos="100000"><a:schemeClr val="phClr"><a:shade val="63000"/><a:satMod val="120000"/></a:schemeClr></a:gs>
    </a:gsLst><a:lin ang="5400000" scaled="0"/></a:gradFill>
   </a:bgFillStyleLst>
  </a:fmtScheme>"""


def excel_theme(tok):
    pal = tok["palette"]
    accents = cycle(pal)
    # Austere languages reuse hex across roles (primary == negative in
    # LOGOS or TELOS); Office still needs six distinct-slot accents, so
    # pad from the remaining neutral roles without repeating a color.
    for role in ("gridline", "body", "panel", "ink", "background"):
        if len(accents) >= 6:
            break
        if role in pal and pal[role] not in accents:
            accents.append(pal[role])
    accents = accents[:6]

    def v(color):
        return color.lstrip("#")

    accent_xml = "".join(
        f'\n    <a:accent{i + 1}><a:srgbClr val="{v(c)}"/></a:accent{i + 1}>'
        for i, c in enumerate(accents))
    name = tok["name"]
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="{name}">
 <a:themeElements>
  <a:clrScheme name="{name}">
    <a:dk1><a:srgbClr val="{v(pal['ink'])}"/></a:dk1>
    <a:lt1><a:srgbClr val="{v(pal['background'])}"/></a:lt1>
    <a:dk2><a:srgbClr val="{v(pal['body'])}"/></a:dk2>
    <a:lt2><a:srgbClr val="{v(pal.get('panel', pal['hairline']))}"/></a:lt2>{accent_xml}
    <a:hlink><a:srgbClr val="{v(pal['primary'])}"/></a:hlink>
    <a:folHlink><a:srgbClr val="{v(pal['muted'])}"/></a:folHlink>
  </a:clrScheme>
  <a:fontScheme name="{name}">
   <a:majorFont><a:latin typeface="{first_family(tok['fonts']['display']['family'])}"/><a:ea typeface=""/><a:cs typeface=""/></a:majorFont>
   <a:minorFont><a:latin typeface="{first_family(tok['fonts']['body']['family'])}"/><a:ea typeface=""/><a:cs typeface=""/></a:minorFont>
  </a:fontScheme>
{FMT_SCHEME}
 </a:themeElements>
 <a:objectDefaults/>
 <a:extraClrLst/>
</a:theme>
"""


THMX_CONTENT_TYPES = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
    '<Default Extension="rels" '
    'ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
    '<Default Extension="xml" ContentType="application/xml"/>'
    '<Override PartName="/theme/theme/themeManager.xml" '
    'ContentType="application/vnd.openxmlformats-officedocument.themeManager+xml"/>'
    '<Override PartName="/theme/theme/theme1.xml" '
    'ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>'
    '</Types>')

THMX_ROOT_RELS = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/'
    'officeDocument/2006/relationships/officeDocument" '
    'Target="theme/theme/themeManager.xml"/>'
    '</Relationships>')

THMX_MANAGER = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<a:themeManager xmlns:a='
    '"http://schemas.openxmlformats.org/drawingml/2006/main"/>')

THMX_MANAGER_RELS = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/'
    'officeDocument/2006/relationships/theme" Target="theme1.xml"/>'
    '</Relationships>')


def thmx(theme_xml):
    """Deterministic Office theme package: stored entries, epoch dates."""
    members = [
        ("[Content_Types].xml", THMX_CONTENT_TYPES),
        ("_rels/.rels", THMX_ROOT_RELS),
        ("theme/theme/themeManager.xml", THMX_MANAGER),
        ("theme/theme/_rels/themeManager.xml.rels", THMX_MANAGER_RELS),
        ("theme/theme/theme1.xml", theme_xml),
    ]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
        for name, content in members:
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            # ZipInfo stamps the running OS by default, which breaks
            # byte-determinism across platforms; pin it.
            info.create_system = 0
            z.writestr(info, content.encode("utf-8"))
    return buf.getvalue()


def css_vars(tok):
    pal = tok["palette"]
    lines = [f"/* {tok['name']} ({tok['code']}) - {tok['philosophy']['motto']}",
             f"   Generated from the Open Visualization Protocol {PROTOCOL_REF} tokens. */",
             ":root {"]
    for role, color in pal.items():
        lines.append(f"  --theme-{role.lower()}: {color};")
    for i, c in enumerate(cycle(pal), 1):
        lines.append(f"  --theme-series-{i}: {c};")
    lines.append(f"  --theme-font-display: {css_stack(tok['fonts']['display']['family'])};")
    lines.append(f"  --theme-font-body: {css_stack(tok['fonts']['body']['family'])};")
    lines.append("}")
    return "\n".join(lines) + "\n"


def strip_svg(tok):
    """One labeled swatch strip: data cycle first, neutrals after."""
    pal = tok["palette"]
    cyc = cycle(pal)
    rest = [pal[r] for r in NEUTRAL_ROLES if r in pal and pal[r] not in cyc]
    role_of = {}
    for role, color in pal.items():
        role_of.setdefault(color, role)
    sw, gap, x0, y0 = 30, 4, 168, 8
    n = len(cyc) + len(rest)
    w = x0 + n * (sw + gap) + 8 + gap
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="46" '
             f'viewBox="0 0 {w} 46">',
             f'<rect width="{w}" height="46" fill="{pal["background"]}"/>',
             f'<rect x="0.5" y="0.5" width="{w - 1}" height="45" fill="none" '
             f'stroke="{pal["hairline"]}"/>',
             f'<text x="12" y="21" font-family="{tok["fonts"]["display"]["family"]}" '
             f'font-size="15" font-weight="600" fill="{pal["ink"]}">{tok["name"]}</text>',
             f'<text x="12" y="36" font-family="{tok["fonts"]["body"]["family"]}" '
             f'font-size="9" fill="{pal["body"]}">{tok["code"]}</text>']
    x = x0
    for i, c in enumerate(cyc + rest):
        parts.append(f'<rect x="{x}" y="{y0}" width="{sw}" height="30" fill="{c}" '
                     f'stroke="{pal["hairline"]}" stroke-width="0.5">'
                     f'<title>{role_of[c]} {c}</title></rect>')
        if i == len(cyc) - 1:
            x += 8
        x += sw + gap
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


# ---------------------------------------------------------------- driver

def emit(out_root, tokens):
    written = {}

    def put(rel, content):
        written[rel] = content

    for tok in tokens:
        s = slug(tok)
        put(f"themes/powerbi/{s}.json",
            json.dumps(powerbi_theme(tok), indent=2) + "\n")
        put(f"themes/matplotlib/{s}.mplstyle", mplstyle(tok))
        put(f"themes/plotly/{s}.json",
            json.dumps(plotly_template(tok), indent=2) + "\n")
        put(f"themes/vega-lite/{s}.json",
            json.dumps(vegalite_config(tok), indent=2) + "\n")
        theme_xml = excel_theme(tok)
        put(f"themes/excel/{s}-theme.xml", theme_xml)
        put(f"themes/excel/{s}.thmx", thmx(theme_xml))
        put(f"themes/css/{s}.css", css_vars(tok))
        put(f"assets/strips/{s}.svg", strip_svg(tok))

    for rel, content in written.items():
        path = out_root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content, encoding="utf-8", newline="\n")
    return written


def main():
    tokens = load_tokens()
    if len(tokens) != 16:
        sys.exit(f"expected 16 token files, found {len(tokens)}")

    if "--check" in sys.argv:
        with tempfile.TemporaryDirectory() as td:
            fresh = emit(Path(td), tokens)
        bad = []
        for rel, content in fresh.items():
            disk = ROOT / rel
            if not disk.exists():
                bad.append(f"MISSING {rel}")
            elif isinstance(content, bytes):
                if disk.read_bytes() != content:
                    bad.append(f"DRIFT   {rel}")
            elif disk.read_text(encoding="utf-8").replace("\r\n", "\n") != content:
                bad.append(f"DRIFT   {rel}")
        if bad:
            print("\n".join(bad))
            sys.exit(f"{len(bad)} generated file(s) out of date; run: python generate.py")
        print(f"CHECK PASSED: {len(fresh)} generated files match the tokens")
        return

    written = emit(ROOT, tokens)
    print(f"wrote {len(written)} files for {len(tokens)} languages")


if __name__ == "__main__":
    main()
