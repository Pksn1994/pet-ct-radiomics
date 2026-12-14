"""Plot entropy changes across mask sizes and SUV bin widths."""

from pathlib import Path
import csv

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt


project_dir = Path(__file__).parent
results_dir = project_dir / "results_defaced"

with open(
    results_dir / "pet_entropy_mask_sensitivity.csv",
    newline="",
    encoding="utf-8-sig",
) as file:
    rows = list(csv.DictReader(file))

regions = [1, 3, 5]
bin_widths = [0.25, 0.5, 1.0]

fig, axes = plt.subplots(
    1, 3, figsize=(13, 4), sharey=True
)

for ax, region_id in zip(axes, regions):
    for mask_name, color, marker in [
        ("smaller", "steelblue", "o"),
        ("larger", "darkorange", "s"),
    ]:
        differences = []

        for bin_width in bin_widths:
            matches = [
                row for row in rows
                if int(row["region_id"]) == region_id
                and row["mask"] == mask_name
                and float(row["bin_width_suv"]) == bin_width
            ]

            if len(matches) != 1:
                raise ValueError(
                    f"Expected one result for Region {region_id}, "
                    f"{mask_name}, bin width {bin_width}"
                )

            differences.append(
                float(matches[0]["difference_from_original_bits"])
            )

        ax.plot(
            bin_widths,
            differences,
            color=color,
            marker=marker,
            label=mask_name.capitalize(),
        )

    ax.axhline(
        0,
        color="black",
        linestyle="--",
        linewidth=0.8,
    )
    ax.set_xticks(bin_widths)
    ax.set_xlabel("SUV bin width")
    ax.set_title(f"Region {region_id}")
    ax.grid(alpha=0.25)

axes[0].set_ylabel("Entropy difference from original (bits)")
axes[0].legend()

fig.suptitle("PET entropy changes after shrinking and expanding masks")
fig.tight_layout(rect=(0, 0, 1, 0.93))

output_path = results_dir / "pet_entropy_mask_sensitivity.png"
fig.savefig(output_path, dpi=200)
plt.close(fig)

print("Saved:", output_path)