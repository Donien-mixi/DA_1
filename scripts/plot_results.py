#!/usr/bin/env python3
"""Generate publication-ready figures directly from benchmarks/results/ablation_summary.json."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description="Plot DA_1 Ablation Study figures from evaluation JSON.")
    parser.add_argument("--input", default="benchmarks/results/ablation_summary.json")
    parser.add_argument("--out-dir", default="reports/figures")
    args = parser.parse_args()

    in_path = REPO_ROOT / args.input if not Path(args.input).is_absolute() else Path(args.input)
    out_dir = REPO_ROOT / args.out_dir if not Path(args.out_dir).is_absolute() else Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    data = json.loads(in_path.read_text(encoding="utf-8"))
    modes = list(data["modes"].keys())
    labels = [
        "Baseline\n(Fixed + Frame)",
        "Fixed +\nMonotonic Clock",
        "Proposed\n(Auto-Cal + Pose +\nOne-Euro + Hysteresis)",
    ][: len(modes)]

    recalls = [data["modes"][m]["overall"]["event_recall"] * 100.0 for m in modes]
    fprs = [data["modes"][m]["overall"]["fpr_per_hour"] for m in modes]

    # Figure 1: Dual bar chart comparing Event Recall (%) and FPR/hour
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.6), dpi=160)
    x = np.arange(len(modes))
    colors = ["#94a3b8", "#3b82f6", "#16a34a"][: len(modes)]

    bars1 = ax1.bar(x, recalls, color=colors, width=0.55)
    ax1.axhline(90.0, color="#dc2626", linestyle="--", linewidth=1.2, label="KPI Target (90%)")
    ax1.set_ylim(0, 112)
    ax1.set_ylabel("Event Recall (%)")
    ax1.set_title("Event Recall by Configuration")
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=9)
    ax1.legend(loc="lower right", fontsize=8)
    for b, val in zip(bars1, recalls):
        ax1.text(b.get_x() + b.get_width() / 2, val + 2.0, f"{val:.1f}%", ha="center", va="bottom", fontweight="bold")

    bars2 = ax2.bar(x, fprs, color=colors, width=0.55)
    ax2.axhline(1.0, color="#dc2626", linestyle="--", linewidth=1.2, label="KPI Limit (<= 1.0 FPR/h)")
    ax2.set_ylim(0, max(max(fprs) * 1.25, 2.0))
    ax2.set_ylabel("False Positives per Hour (FPR/h)")
    ax2.set_title("False Positive Rate (Lower is Better)")
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, fontsize=9)
    ax2.legend(loc="upper right", fontsize=8)
    for b, val in zip(bars2, fprs):
        ax2.text(b.get_x() + b.get_width() / 2, val + max(fprs) * 0.03 + 0.05, f"{val:.2f}", ha="center", va="bottom", fontweight="bold")

    fig.suptitle("DA_1 DMS Ablation Study (Subject-Disjoint Test Split)", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig1_path = out_dir / "ablation_recall_vs_fpr.png"
    fig.savefig(fig1_path)
    plt.close(fig)

    print(f"PLOT_OK | saved={fig1_path.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
