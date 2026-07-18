#!/usr/bin/env python3
"""Render the README gallery: nine themes, each doing its day job.

Hero grid: AGRAW cost bridge, KATA S-curve, LOGOS scatter with fit,
SHILPA heatmap, MIZAN balance readout, SENTINEL control feed (the one
dark panel). Second row: NOROSHI KPI bullets, ABRID slope, EVIDENTIA
dumbbell. Every panel is matplotlib loading the shipped .mplstyle;
accent colors are the theme's own roles read from tokens/. Not in the
drift gate: PNG bytes vary across matplotlib versions and fonts.
Rerun after a token update: python tools/hero.py
"""

import json
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
SIZE = dict(figsize=(4.6, 3.0), dpi=144)

TOKENS = {}
for f in (ROOT / "tokens").glob("DL-*.json"):
    tok = json.loads(f.read_text(encoding="utf-8"))
    TOKENS[tok["name"].lower()] = tok["palette"]


def style(name):
    return str(ROOT / "themes" / "matplotlib" / f"{name}.mplstyle")


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / f"hero-{name}.png")
    plt.close(fig)
    print(f"hero-{name}.png")


def title(ax, text):
    ax.set_title(text, loc="left", fontsize=11, pad=10)


def mix(c1, c2, t):
    def ch(a, b):
        return round(int(a, 16) + (int(b, 16) - int(a, 16)) * t)
    return "#" + "".join(f"{ch(c1[i:i + 2], c2[i:i + 2]):02X}"
                         for i in (1, 3, 5))


# AGRAW: the board-pack cost bridge -----------------------------------
with plt.style.context(style("agraw")):
    pal = TOKENS["agraw"]
    steps = [("Budget", 100), ("Scope", +12), ("Savings", -9),
             ("FX", +5), ("Forecast", None)]
    fig, ax = plt.subplots(**SIZE)
    running = 0
    bottoms, heights, colors, labels, cum = [], [], [], [], []
    for label, v in steps:
        if label == "Budget":
            bottoms.append(0); heights.append(v)
            colors.append(pal["ink"]); labels.append(f"{v}")
            running = v
        elif v is None:
            bottoms.append(0); heights.append(running)
            colors.append(pal["primary"]); labels.append(f"{running}")
        else:
            bottoms.append(running if v > 0 else running + v)
            heights.append(abs(v))
            colors.append(pal["negative"] if v > 0 else pal["positive"])
            labels.append(f"{v:+d}")
            running += v
        cum.append(running)
    xs = range(len(steps))
    for x, b, h, c, lab in zip(xs, bottoms, heights, colors, labels):
        ax.bar(x, h, 0.62, bottom=b, color=c)
        ax.text(x, b + h + 2.5, lab, ha="center", fontsize=9,
                color=pal["ink"])
    for i in range(1, len(steps)):
        ax.plot([i - 1 + 0.31, i - 0.31], [cum[i - 1], cum[i - 1]],
                color=pal["hairline"], linewidth=1)
    ax.set_xticks(list(xs), [s[0] for s in steps])
    ax.set_ylim(0, 130)
    ax.grid(axis="x", visible=False)
    title(ax, "Forecast lands at 108 after scope growth")
    save(fig, "agraw")

# KATA: the weekly S-curve --------------------------------------------
with plt.style.context(style("kata")):
    pal = TOKENS["kata"]
    months = ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"]
    planned = [2, 6, 12, 20, 31, 44, 57, 68, 78, 87, 94, 100]
    actual = [2, 5, 10, 17, 27, 38, 50, 62]
    fig, ax = plt.subplots(**SIZE)
    ax.plot(range(len(planned)), planned, color=pal["muted"],
            linewidth=2, label="Planned")
    ax.plot(range(len(actual)), actual, color=pal["primary"],
            linewidth=2.5, label="Actual")
    ax.fill_between(range(len(actual)), actual, color=pal["primary"],
                    alpha=0.12, linewidth=0)
    ax.axvline(7, color=pal["hairline"], linewidth=1, linestyle=(0, (4, 3)))
    ax.annotate("62 vs 68 plan", xy=(7, 62), xytext=(8.2, 40),
                fontsize=9, color=pal["ink"],
                arrowprops=dict(arrowstyle="-", color=pal["hairline"]))
    ax.set_xticks(range(12), months)
    ax.set_ylim(0, 105)
    ax.legend(loc="upper left", fontsize=8)
    title(ax, "Progress trails plan by 6 points")
    save(fig, "kata")

# LOGOS: the analyst's scatter with fit -------------------------------
with plt.style.context(style("logos")):
    pal = TOKENS["logos"]
    load = [42, 48, 51, 55, 58, 61, 63, 66, 70, 73, 77, 81, 84, 88, 92]
    cost = [118, 112, 114, 106, 103, 104, 98, 96, 92, 90, 86, 84, 80, 79, 74]
    out_x, out_y = 68, 117
    fig, ax = plt.subplots(**SIZE)
    ax.scatter(load, cost, s=34, color=pal["muted"], zorder=3)
    a, b = -0.86, 152.6
    ax.plot([40, 94], [a * 40 + b, a * 94 + b], color=pal["primary"],
            linewidth=2, zorder=2)
    ax.scatter([out_x], [out_y], s=44, color=pal["primary"], zorder=4)
    ax.annotate("Plant 7", xy=(out_x, out_y), xytext=(74, 116),
                fontsize=9, color=pal["ink"])
    ax.set_xlabel("Load factor, %", fontsize=9)
    ax.set_ylabel("Cost per unit", fontsize=9)
    title(ax, "Unit cost falls as load rises; Plant 7 is the outlier")
    save(fig, "logos")

# SHILPA: the technical heatmap ---------------------------------------
with plt.style.context(style("shilpa")):
    pal = TOKENS["shilpa"]
    crews = ["Crew A", "Crew B", "Crew C", "Crew D"]
    weeks = [f"W{i}" for i in range(1, 7)]
    vals = [[92, 95, 90, 94, 96, 97],
            [88, 90, 91, 89, 92, 94],
            [90, 87, 84, 61, 58, 79],
            [85, 88, 90, 91, 90, 93]]
    cmap = LinearSegmentedColormap.from_list(
        "shilpa", [pal["background"], pal["primary"]])
    fig, ax = plt.subplots(**SIZE)
    ax.imshow(vals, cmap=cmap, aspect="auto", vmin=50, vmax=100)
    for i, row in enumerate(vals):
        for j, v in enumerate(row):
            ax.text(j, i, v, ha="center", va="center", fontsize=9,
                    color=pal["background"] if v > 82 else pal["ink"])
    ax.set_xticks(range(6), weeks)
    ax.set_yticks(range(4), crews)
    ax.grid(visible=False)
    for spine in ax.spines.values():
        spine.set_visible(False)
    title(ax, "Crew C stalls in weeks 4 and 5")
    save(fig, "shilpa")

# MIZAN: the balance readout ------------------------------------------
with plt.style.context(style("mizan")):
    pal = TOKENS["mizan"]
    rows = [("Residents", 34), ("Merchants", 22), ("Visitors", 18),
            ("Press", 6), ("Transit board", -8), ("Heritage league", -19)]
    fig, ax = plt.subplots(**SIZE)
    ys = range(len(rows))[::-1]
    for y, (label, v) in zip(ys, rows):
        ax.barh(y, v, 0.58,
                color=pal["positive"] if v > 0 else pal["negative"])
        ax.text(v + (1.5 if v > 0 else -1.5), y, f"{v:+d}",
                va="center", ha="left" if v > 0 else "right",
                fontsize=9, color=pal["ink"])
        ax.text(-1.5 if v > 0 else 1.5, y, label, va="center",
                ha="right" if v > 0 else "left", fontsize=9,
                color=pal["body"])
    ax.axvline(0, color=pal["ink"], linewidth=1)
    ax.set_xlim(-40, 46)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.grid(visible=False)
    for spine in ax.spines.values():
        spine.set_visible(False)
    title(ax, "Support outweighs objections three to one")
    save(fig, "mizan")

# SENTINEL: the control-room feed (the one dark panel) ----------------
with plt.style.context(style("sentinel")):
    pal = TOKENS["sentinel"]
    hours = list(range(24))
    load = [52, 48, 45, 44, 47, 55, 63, 74, 82, 79, 73, 70,
            68, 71, 77, 85, 88, 81, 72, 66, 60, 57, 54, 50]
    fig, ax = plt.subplots(**SIZE)
    ax.step(hours, load, where="mid", color=pal["primary"], linewidth=2)
    ax.fill_between(hours, load, step="mid", color=pal["primary"],
                    alpha=0.15, linewidth=0)
    ax.axhline(80, color=pal["benchmark"], linewidth=1,
               linestyle=(0, (4, 3)))
    ax.text(0.3, 82, "limit 80", fontsize=8, color=pal["benchmark"])
    breaches = [(h, v) for h, v in zip(hours, load) if v > 80]
    ax.scatter(*zip(*breaches), color=pal["negative"], zorder=3, s=24)
    ax.set_xticks([0, 6, 12, 18, 23], ["00", "06", "12", "18", "23"])
    ax.set_ylim(30, 100)
    title(ax, "Load breached the limit twice, 08:00 and 16:00")
    save(fig, "sentinel")

# NOROSHI: the KPI bullets --------------------------------------------
with plt.style.context(style("noroshi")):
    pal = TOKENS["noroshi"]
    kpis = [("Welds done", 74, 85, 100),
            ("Tests passed", 91, 88, 100),
            ("Punch closed", 52, 70, 100)]
    bands = [mix(pal["ink"], pal["background"], t) for t in (0.90, 0.82, 0.74)]
    fig, ax = plt.subplots(**SIZE)
    for i, (label, actual, target, top) in enumerate(kpis):
        y = len(kpis) - 1 - i
        for w, c in zip((top, top * 0.85, top * 0.6), bands):
            ax.barh(y, w, 0.6, color=c, zorder=1)
        behind = actual < target
        ax.barh(y, actual, 0.22,
                color=pal["primary"] if behind else pal["positive"],
                zorder=3)
        ax.plot([target, target], [y - 0.3, y + 0.3], color=pal["ink"],
                linewidth=2, zorder=4)
        ax.text(-2, y, label, ha="right", va="center", fontsize=9,
                color=pal["body"])
        ax.text(top + 2, y, f"{actual}", va="center", fontsize=9,
                color=pal["primary"] if behind else pal["positive"])
    ax.set_xlim(-30, 112)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_yticks([])
    ax.grid(visible=False)
    for spine in ax.spines.values():
        spine.set_visible(False)
    title(ax, "Two of three KPIs sit behind target")
    save(fig, "noroshi")

# ABRID: the slope ----------------------------------------------------
with plt.style.context(style("abrid")):
    pal = TOKENS["abrid"]
    rows = [("Road", 46, 33), ("Rail", 24, 41), ("Barge", 15, 13),
            ("Air", 9, 6), ("Other", 6, 7)]
    fig, ax = plt.subplots(**SIZE)
    for label, y0, y1 in rows:
        key = label == "Rail"
        c = pal["primary"] if key else pal["muted"]
        ax.plot([0, 1], [y0, y1], color=c, linewidth=2.5 if key else 1.6,
                zorder=3 if key else 2)
        ax.scatter([0, 1], [y0, y1], color=c, s=22,
                   zorder=4 if key else 2)
        ax.text(-0.04, y0, f"{label} {y0}", ha="right", va="center",
                fontsize=9, color=pal["ink"] if key else pal["body"])
        ax.text(1.04, y1, f"{y1}", ha="left", va="center", fontsize=9,
                color=pal["ink"] if key else pal["body"])
    ax.set_xlim(-0.45, 1.2)
    ax.set_xticks([0, 1], ["2019", "2025"])
    ax.set_yticks([])
    ax.grid(visible=False)
    for spine in ax.spines.values():
        spine.set_visible(False)
    title(ax, "Rail overtakes road as the lead mode")
    save(fig, "abrid")

# EVIDENTIA: the dumbbell ---------------------------------------------
with plt.style.context(style("evidentia")):
    pal = TOKENS["evidentia"]
    rows = [("Site F", 41, 26), ("Site B", 38, 27), ("Site D", 35, 30),
            ("Site A", 33, 25), ("Site E", 29, 22), ("Site C", 24, 20)]
    fig, ax = plt.subplots(**SIZE)
    for i, (label, before, after) in enumerate(rows):
        y = len(rows) - 1 - i
        ax.plot([after, before], [y, y], color=pal["hairline"],
                linewidth=2, zorder=1)
        ax.scatter([before], [y], color=pal["muted"], s=36, zorder=3)
        ax.scatter([after], [y], color=pal["primary"], s=44, zorder=4)
        ax.text(before + 1, y, str(before), va="center", fontsize=8,
                color=pal["body"])
        ax.text(after - 1, y, str(after), va="center", ha="right",
                fontsize=8, color=pal["ink"])
    ax.set_yticks(range(len(rows)), [r[0] for r in rows][::-1])
    ax.set_xlim(12, 48)
    ax.set_xlabel("Cycle time, days", fontsize=9)
    ax.scatter([], [], color=pal["muted"], label="2024 audit")
    ax.scatter([], [], color=pal["primary"], label="2026 audit")
    ax.legend(loc="lower right", fontsize=8)
    title(ax, "Every site cut cycle time between audits")
    save(fig, "evidentia")
