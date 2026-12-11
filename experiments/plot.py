"""Rebuild the three-panel course figure from the scoring output."""

import json
import shutil
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch

root = Path(__file__).resolve().parent
data = json.loads((root / "metrics.json").read_text("utf8"))
font = next(
    (
        x
        for x in ["Microsoft YaHei", "Noto Sans CJK SC", "SimHei", "Arial Unicode MS"]
        if x in {f.name for f in font_manager.fontManager.ttflist}
    ),
    None,
)
if not font:
    raise RuntimeError("Install a Chinese font (Microsoft YaHei or Noto Sans CJK SC).")
plt.rcParams.update(
    {
        "font.family": font,
        "font.size": 10,
        "text.color": "#243246",
        "axes.labelcolor": "#243246",
        "xtick.color": "#34485f",
        "ytick.color": "#52667c",
        "pdf.fonttype": 42,
        "svg.fonttype": "none",
    }
)
colors = ["#9aa9b8", "#83abc7", "#275e88"]
keys = ["Vanilla LLM", "Single-Pass", "SubmitGuard"]
vals = [data[i] for i in keys]
fig, axs = plt.subplots(1, 3, figsize=(10.3, 3.18), gridspec_kw={"width_ratios": [1.08, 1.36, 1]})
fig.subplots_adjust(left=0.054, right=0.993, bottom=0.14, top=0.72, wspace=0.29)
for i, (ax, name) in enumerate(
    zip(axs, ["分组完成率（各 10 项）", "问题检出（%）", "经复核的修复成功率"])
):
    ax.set_title("(" + chr(97 + i) + ")  " + name, loc="left", fontweight="bold", fontsize=12, pad=8)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color("#899bb0")
    ax.set_ylim(0, 1.22)
    ax.set_yticks([0, 0.5, 1], ["0", "50%", "100%"])
    ax.tick_params(length=0, pad=5, labelsize=9.5)
    ax.grid(axis="y", color="#dde5ed", linewidth=0.7)
    ax.set_axisbelow(True)


def bar(ax, x, y, color, label, w=0.56, fs=10.5):
    ax.bar(x, y, color=color, width=w)
    ax.text(x, y + 0.03, label, ha="center", va="bottom", fontsize=fs, fontweight="bold")


for j, group in enumerate("ABC"):
    for i, x in enumerate(vals):
        if i == 0 and j:
            continue
        num = x["by_group"][group]
        bar(axs[0], j + (i - 1 - (0.5 if j else 0)) * 0.29, num / 10, colors[i], str(num), 0.25, 10)
axs[0].set_xticks(range(3), ["核验", "修复", "迁移"])
axs[0].set_xlim(-0.53, 2.47)
for j, metric in enumerate(["precision", "recall", "f1"]):
    for i, x in enumerate(vals):
        v = x[metric]
        bar(axs[1], j + (i - 1) * 0.283, v, colors[i], f"{v * 100:.0f}", w=0.245, fs=8.8)
axs[1].set_xticks(range(3), ["精确率", "召回率", "F1"])
axs[1].set_xlim(-0.51, 2.51)
for i, x in enumerate(vals[1:]):
    bar(axs[2], i, x["repair_rate"], colors[i + 1], f"{x['verified_repairs']}/{x['attempted']}", 0.52)
axs[2].set_xlim(-0.58, 1.58)
axs[2].set_xticks([0, 1], ["单轮", "完整"])
fig.legend(
    handles=[
        Patch(facecolor=c, label=l)
        for c, l in zip(colors, ["普通模型（仅诊断）", "单轮工具", "SubmitGuard（完整）"])
    ],
    loc="upper center",
    bbox_to_anchor=(0.5, 1.012),
    ncol=3,
    frameon=False,
    fontsize=10.6,
    handlelength=1.35,
    handleheight=0.87,
    columnspacing=3.3,
)
(root / "figures").mkdir(exist_ok=True)
for ext in ("svg", "pdf", "png"):
    path = root.parent / "figures" / ("fig5_performance." + ext)
    fig.savefig(path, dpi=360, facecolor="white")
    if ext == "png":
        shutil.copyfile(path, root / "figures" / path.name)
