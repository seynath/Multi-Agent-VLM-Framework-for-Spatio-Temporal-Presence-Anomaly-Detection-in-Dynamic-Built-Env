"""Build figures for the CAVIAR real-data evaluation."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
EVAL = ROOT / "data" / "caviar" / "eval"

df = pd.read_csv(EVAL / "per_frame.csv")
per_clip = json.loads((EVAL / "per_clip.json").read_text())
agg = json.loads((EVAL / "aggregate.json").read_text())

# --- figure 1: per-clip precision / recall / count MAE
clips = sorted(per_clip, key=lambda c: per_clip[c]["recall"])
p = [per_clip[c]["person_precision"] for c in clips]
r = [per_clip[c]["person_recall"] for c in clips]
mae = [per_clip[c]["count_mae"] for c in clips]

fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))
axes[0].barh(clips, p, color="#2b6cb0"); axes[0].set_title("Person detection precision (IoU>=0.5)")
axes[1].barh(clips, r, color="#c53030"); axes[1].set_title("Person detection recall")
axes[2].barh(clips, mae, color="#744210"); axes[2].set_title("Per-frame |count error| (MAE)")
for ax in axes:
    ax.set_xlim(0, max(1.0, ax.get_xlim()[1]))
    ax.tick_params(axis="y", labelsize=8)
axes[0].axvline(agg["precision"], color="black", ls="--", lw=1)
axes[1].axvline(agg["recall"], color="black", ls="--", lw=1)
fig.suptitle(f"CAVIAR real footage — YOLOv8n person detection (12 clips, {len(df)} frames evaluated, every 5th frame)")
fig.tight_layout()
fig.savefig(EVAL / "fig_per_clip.png", dpi=150)

# --- figure 2: count error distribution + GT-count scatter
fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
err = df["count_err"].clip(-3, 3)
axes[0].hist(err, bins=[-3.5, -2.5, -1.5, -0.5, 0.5, 1.5, 2.5, 3.5],
             color="#2b6cb0", edgecolor="white")
axes[0].set_xticks(range(-3, 4)); axes[0].set_title("YOLO count − GT count (clipped ±3)")
axes[0].set_xlabel("count error per frame"); axes[0].set_ylabel("frames")
jitter = pd.Series(range(len(df))) % 7 * 0.06
axes[1].scatter(df["n_gt"], df["n_dt"] + jitter, s=4, alpha=0.25, color="#c53030")
lim = max(df["n_gt"].max(), df["n_dt"].max()) + 1
axes[1].plot([0, lim], [0, lim], "k--", lw=1)
axes[1].set_xlabel("GT person count"); axes[1].set_ylabel("YOLO person count")
axes[1].set_title("GT vs YOLO counts per frame (jittered)")
fig.tight_layout()
fig.savefig(EVAL / "fig_counts.png", dpi=150)

print("wrote", EVAL / "fig_per_clip.png", "and", EVAL / "fig_counts.png")
print("aggregate:", agg)
