"""Explore PET histogram entropy with different SUV bin widths."""

from pathlib import Path
import csv

import nibabel as nib
import numpy as np
from scipy import ndimage


def histogram_entropy(values, bin_width):
    # All bins start from a common SUV origin of zero.
    bin_numbers = np.floor(values / bin_width).astype(np.int64)
    _, counts = np.unique(bin_numbers, return_counts=True)

    probabilities = counts / counts.sum()
    entropy = -np.sum(probabilities * np.log2(probabilities))

    return float(entropy), len(counts)


project_dir = Path(__file__).parent
files = list(
    (project_dir / "nifti_defaced")
    .rglob("SUV_series_start.nii.gz")
)

if len(files) != 1:
    raise ValueError("Expected one converted PET study.")

study_dir = files[0].parent
pet_image = nib.load(files[0])
seg_image = nib.load(study_dir / "SEG.nii.gz")

if pet_image.shape != seg_image.shape or not np.allclose(
    pet_image.affine, seg_image.affine, rtol=0, atol=1e-4
):
    raise ValueError("PET and segmentation grids differ.")

pet = pet_image.get_fdata(dtype=np.float32)
mask = seg_image.get_fdata() == 1

labels, count = ndimage.label(
    mask,
    structure=ndimage.generate_binary_structure(3, 3),
)

sizes = np.bincount(labels.ravel())[1:]

if not np.array_equal(sizes, [103, 59, 280, 41, 816]):
    raise ValueError("Unexpected region sizes for this study.")

bin_widths = [0.25, 0.5, 1.0]
rows = []

# Keep the masks unchanged to isolate the bin-width experiment.
for region_id in [1, 3, 5]:
    values = pet[labels == region_id].astype(np.float64)

    if not values.size or not np.isfinite(values).all():
        raise ValueError(f"Invalid PET values in Region {region_id}.")

    print(f"\nRegion {region_id}: {values.size} voxels")

    for bin_width in bin_widths:
        entropy, occupied_bins = histogram_entropy(
            values, bin_width
        )

        rows.append([
            "PETCT_0011f3deaf",
            study_dir.name,
            files[0].name,
            region_id,
            values.size,
            bin_width,
            0,
            occupied_bins,
            entropy,
        ])

        print(
            f"Bin width {bin_width:.2f} SUV: "
            f"{occupied_bins} occupied bins, "
            f"entropy = {entropy:.4f} bits"
        )

output_dir = project_dir / "results_defaced"
output_dir.mkdir(exist_ok=True)
output = output_dir / "pet_discretization.csv"

with open(output, "w", newline="", encoding="utf-8") as file:
    writer = csv.writer(file)
    writer.writerow([
        "patient_id",
        "study_uid",
        "pet_file",
        "region_id",
        "voxel_count",
        "bin_width_suv",
        "bin_origin_suv",
        "occupied_bins",
        "histogram_entropy_bits",
    ])
    writer.writerows(rows)

print("\nSaved:", output)