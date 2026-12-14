"""Plot PET histogram entropy for different SUV bin widths."""

from pathlib import Path
import csv

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt


project_dir = Path(__file__).parent
results_dir = project_dir / "results_defaced"

with open(
    results_dir / "pet_discretization.csv",
    newline="",
    encoding="utf-8-sig",
) as file:
    rows = list(csv.DictReader(file))

fig, ax = plt.subplots(figsize=(7, 5))

for region_id in [1, 3, 5]:
    region_rows = [
        row for row in rows
        if int(row["region_id"]) == region_id
    ]

    region_rows.sort(
        key=lambda row: float(row["bin_width_suv"])
    )

    widths = [
        float(row["bin_width_suv"]) for row in region_rows
    ]
    entropies = [
        float(row["histogram_entropy_bits"])
        for row in region_rows
    ]

    ax.plot(
        widths,
        entropies,
        marker="o",
        label=f"Region {region_id}",
    )

ax.set_xticks([0.25, 0.5, 1.0])
ax.set_xlabel("SUV bin width")
ax.set_ylabel("Histogram entropy (bits)")
ax.set_title("PET histogram entropy at different bin widths")
ax.legend()
ax.grid(alpha=0.25)

fig.tight_layout()

output_path = results_dir / "pet_discretization.png"
fig.savefig(output_path, dpi=200)
plt.close(fig)

print("Saved:", output_path)