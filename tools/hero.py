#!/usr/bin/env python3
"""Render the README hero: four themes, each doing its day job.

AGRAW gets a board-pack cost bridge, KATA a progress S-curve, SENTINEL
a control-room feed, MIZAN a balance readout. Every panel is matplotlib
loading the shipped .mplstyle; accent colors are the theme's own roles
read from tokens/. Not in the drift gate: PNG bytes vary across
matplotlib versions and fonts. Rerun after a token update:
python tools/hero.py
"""

import json
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
SIZE = dict(figsize=(4.6, 3.0), dpi=144)

TOKENS = {json.loads(f.read_text(encoding="utf-8"))["name"].lower():
          json.loads(f.read_text(encoding="utf-8"))["palette"]
          for f in (ROOT / "tokens").glob("DL-*.json")}


def style(name):
    return str(ROOT / "themes" / "matplotlib" / f"{name}.mplstyle")


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / f"hero-{name}.png")
    plt.close(fig)
    print(f"hero-{name}.png")


def title(ax, text):
    ax.set_title(text, loc="left", fontsize=11, pad=10)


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

# SENTINEL: the control-room feed -------------------------------------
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
