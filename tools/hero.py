#!/usr/bin/env python3
"""Render the README hero: one chart, same data, four themes.

Each panel is produced by matplotlib loading the shipped .mplstyle,
nothing else. Not part of the drift gate: PNG bytes vary across
matplotlib versions and installed fonts. Rerun manually after a token
update: python tools/hero.py
"""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"]
PLANNED = [40, 52, 61, 74, 90, 104]
ACTUAL = [38, 50, 63, 71, 84, 92]

for name in ("agraw", "logos", "sentinel", "mizan"):
    style = ROOT / "themes" / "matplotlib" / f"{name}.mplstyle"
    with plt.style.context(str(style)):
        fig, ax = plt.subplots(figsize=(4.6, 3.0), dpi=144)
        x = range(len(MONTHS))
        w = 0.38
        ax.bar([i - w / 2 for i in x], PLANNED, w, label="Planned")
        ax.bar([i + w / 2 for i in x], ACTUAL, w, label="Actual")
        ax.set_xticks(list(x), MONTHS)
        ax.set_title(f"Deliveries per month  ·  {name.upper()}",
                     loc="left", fontsize=11)
        ax.legend(loc="upper left", fontsize=8)
        fig.tight_layout()
        fig.savefig(OUT / f"hero-{name}.png")
        plt.close(fig)
        print(f"hero-{name}.png")
