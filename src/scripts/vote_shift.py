"""畫出每個角色討論前後的分數移動（構想書用圖）。

用法：uv run --with matplotlib python src/scripts/vote_shift.py
"""
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

from policysim.persona import GROUPS, load_souls

RUN = Path("examples/migrant-pregnancy-k20-R3")
OUT = Path("proposal/vote_shift.png")
KAI = Path.home() / "Library/Fonts/kaiu.ttf"
COLORS = {"利害關係人": "#257de0", "受影響的一般人": "#f47230", "旁觀者": "#00b894"}
MARKERS = {"利害關係人": "o", "受影響的一般人": "s", "旁觀者": "^"}
TEXT, MUTED, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"

if KAI.exists():
    font_manager.fontManager.addfont(str(KAI))
    plt.rcParams["font.family"] = font_manager.FontProperties(fname=str(KAI)).get_name()

group = {p.id: p.group for p in load_souls(RUN / "souls")}
rows = [r for r in csv.DictReader(open(RUN / "votes.csv", encoding="utf-8-sig"))
        if r["score0"] and r["score_final"]]
order = {g: i for i, g in enumerate(GROUPS)}


# 每一列是一個人：依最終分數、群組排序；x 軸是分數
rows.sort(key=lambda r: (int(r["score_final"]), int(r["score0"]), order[group[r["id"]]]))
fig, ax = plt.subplots(figsize=(7.2, 6.4), dpi=200)
for y, r in enumerate(rows):
    g = group[r["id"]]
    a, b = int(r["score0"]), int(r["score_final"])
    c = COLORS[g]
    if a != b:
        ax.annotate("", xy=(b, y), xytext=(a, y),
                    arrowprops=dict(arrowstyle="-|>", color=c, lw=2, shrinkA=6, shrinkB=7, mutation_scale=14))
    ax.scatter(a, y, s=90, marker=MARKERS[g], facecolor="white", edgecolor=c, linewidth=1.8, zorder=3)
    ax.scatter(b, y, s=60 if a == b else 80, marker=MARKERS[g], color=c, edgecolor="white", linewidth=1.2, zorder=4)

ax.set_xticks(range(1, 6), ["1\n強烈反對", "2\n反對", "3\n中立", "4\n支持", "5\n強烈支持"], fontsize=11, color=TEXT)
ax.set_yticks([])
ax.set_xlim(0.6, 5.4); ax.set_ylim(-0.8, len(rows) - 0.2)
ax.grid(axis="x", color=GRID, lw=0.8); ax.set_axisbelow(True)
for side in ("top", "right", "left"):
    ax.spines[side].set_visible(False)
ax.spines["bottom"].set_color(MUTED); ax.tick_params(length=0)
ax.set_ylabel("每一列是一個角色", fontsize=11, color=MUTED)
handles = [plt.Line2D([], [], marker=MARKERS[g], color=COLORS[g], ls="", markersize=8, label=g) for g in GROUPS]
handles += [plt.Line2D([], [], marker="o", ls="", markersize=8, markerfacecolor="white", markeredgecolor=MUTED,
                       label="空心：討論前"),
            plt.Line2D([], [], marker="o", ls="", markersize=8, color=MUTED, label="實心：討論後")]
ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=3, frameon=False, fontsize=10.5)
ax.set_title("20 個角色討論前後的分數（箭頭為改票）", fontsize=13, color=TEXT, pad=12)
fig.tight_layout()
fig.savefig(OUT, facecolor="white")
print(OUT)
