from pathlib import Path
import csv

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np


project_dir = Path(__file__).parent
results_dir = project_dir / "results_defaced"

with open(
    results_dir / "pet_feature_sensitivity.csv",
    newline="",
    encoding="utf-8",
) as file:
    rows = list(csv.DictReader(file))

features = [
    ("mean_suv", "Mean SUV"),
    ("median_suv", "Median SUV"),
    ("max_suv", "Maximum SUV"),
    ("std_suv", "Standard deviation"),
]

regions = [1, 3, 5]
positions = np.arange(len(regions))
width = 0.35

fig, axes = plt.subplots(
    2, 2, figsize=(10, 7), sharey=True
)

for ax, (feature, title) in zip(axes.flat, features):
    for mask_name, offset, color in [
        ("smaller", -width / 2, "steelblue"),
        ("larger", width / 2, "darkorange"),
    ]:
        changes = []

        for region_id in regions:
            matches = [
                row for row in rows
                if int(row["region_id"]) == region_id
                and row["mask"] == mask_name
                and row["feature"] == feature
            ]

            if len(matches) != 1:
                raise ValueError(
                    f"Expected one result for "
                    f"Region {region_id}, {mask_name}, {feature}"
                )

            changes.append(float(matches[0]["change_pct"]))

        bars = ax.bar(
            positions + offset,
            changes,
            width=width,
            color=color,
            label=mask_name.capitalize(),
        )

        ax.bar_label(
            bars,
            labels=[f"{value:+.1f}" for value in changes],
            padding=3,
            fontsize=8,
        )

    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_xticks(
        positions,
        [f"Region {region}" for region in regions],
    )
    ax.set_title(title)
    ax.set_ylim(-80, 160)
    ax.set_ylabel("Change from original (%)")
    ax.grid(axis="y", alpha=0.2)
    ax.set_axisbelow(True)

axes[0, 0].legend()
fig.suptitle("PET measurements after shrinking and expanding the masks")
fig.tight_layout()

output_path = results_dir / "pet_feature_sensitivity.png"
fig.savefig(output_path, dpi=200)
plt.close(fig)

print("Saved:", output_path)