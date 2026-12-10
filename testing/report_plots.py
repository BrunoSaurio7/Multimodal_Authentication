from dataclasses import dataclass, field
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import numpy as np

RESULTS_DIR = Path(__file__).resolve().parents[1] / "results"

@dataclass
class FaceScores:
    name: str
    scores: list[float] = field(default_factory=list)
    unavailable: int = 0

    @property
    def total(self):
        return len(self.scores) + self.unavailable

    def accepted(self, threshold):
        return sum(1 for distance in self.scores if distance <= threshold)

def save_report_plots(groups, threshold, directory):
    directory.mkdir(parents=True, exist_ok=True)
    colors = ("#2166AC", "#B35806", "#6A51A3")

    fig, ax = plt.subplots(figsize=(8.5, 4.6), layout="constrained")
    for group, color in zip(groups, colors):
        scores = np.sort(group.scores)
        if scores.size == 0:
            continue

        distances = np.concatenate(([0], scores, [2]))
        shares = np.concatenate(
            ([0], np.arange(1, scores.size + 1) / scores.size, [1])
        )
        ax.step(
            distances, shares, where="post", color=color, linewidth=2,
            label=f"{group.name} (n={scores.size})",
        )

    ax.axvline(
        threshold, color="#303030", linestyle="--",
        label=f"Fixed threshold ({threshold:.4f})",
    )
    ax.set(
        xlim=(0, 2), ylim=(0, 1.02), xlabel="LBP L1 distance",
        ylabel="Share of scored attempts", title="Cumulative score distributions",
    )
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.grid(axis="y", alpha=0.25)
    ax.legend(loc="lower right")
    fig.savefig(directory / "score_distributions.png", dpi=240)
    plt.close(fig)

    groups = [group for group in groups if group.total]
    positions = np.arange(len(groups))
    totals = np.array([group.total for group in groups])
    accepted = np.array([group.accepted(threshold) for group in groups])
    unavailable = np.array([group.unavailable for group in groups])
    rejected = totals - accepted - unavailable

    fig, ax = plt.subplots(figsize=(8.5, 3.8), layout="constrained")
    start = np.zeros(len(groups))
    for label, counts, color in (
        ("Accepted", accepted, "#2166AC"),
        ("Rejected by distance", rejected, "#64748B"),
        ("Rejected before matching", unavailable, "#B35806"),
    ):
        share = counts / totals
        ax.barh(positions, share, left=start, color=color, label=label)
        for index, fraction in enumerate(share):
            if fraction >= 0.10:
                ax.text(
                    start[index] + fraction / 2, index, f"{fraction:.0%}",
                    ha="center", va="center", color="white", fontsize=9,
                )
        start += share

    ax.set_yticks(positions, [f"{g.name}\n(n={g.total})" for g in groups])
    ax.invert_yaxis()
    ax.set(xlim=(0, 1), xlabel="Share of all attempts", title="Decision outcomes")
    ax.xaxis.set_major_formatter(PercentFormatter(1))
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=3)
    fig.savefig(directory / "decision_outcomes.png", dpi=240)
    plt.close(fig)