"""Compare PET entropy across mask sizes and SUV bin widths."""

from pathlib import Path
import csv

import nibabel as nib
import numpy as np
from scipy import ndimage


def histogram_entropy(values, bin_width):
    # Keep the bin origin fixed at zero for every mask.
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
mask_data = seg_image.get_fdata()

if not np.isin(mask_data, [0, 1]).all():
    raise ValueError("Expected a binary segmentation mask.")

labels, count = ndimage.label(
    mask_data == 1,
    structure=ndimage.generate_binary_structure(3, 3),
)

sizes = np.bincount(labels.ravel())[1:]

if not np.array_equal(sizes, [103, 59, 280, 41, 816]):
    raise ValueError("Unexpected region sizes for this study.")

structure = ndimage.generate_binary_structure(3, 1)
bin_widths = [0.25, 0.5, 1.0]
rows = []

for region_id in [1, 3, 5]:
    original = labels == region_id

    masks = [
        ("smaller", ndimage.binary_erosion(
            original, structure=structure, iterations=1
        )),
        ("original", original),
        ("larger", ndimage.binary_dilation(
            original, structure=structure, iterations=1
        )),
    ]

    print(f"\nRegion {region_id}")

    for bin_width in bin_widths:
        original_values = pet[original].astype(np.float64)

        if not np.isfinite(original_values).all():
            raise ValueError("Original mask contains non-finite PET values.")

        baseline_entropy, _ = histogram_entropy(
            original_values, bin_width
        )

        for mask_name, changed_mask in masks:
            values = pet[changed_mask].astype(np.float64)

            if not values.size or not np.isfinite(values).all():
                raise ValueError(
                    f"Invalid values: Region {region_id}, {mask_name}"
                )

            entropy, occupied_bins = histogram_entropy(
                values, bin_width
            )
            difference = entropy - baseline_entropy

            rows.append([
                "PETCT_0011f3deaf",
                study_dir.name,
                files[0].name,
                region_id,
                mask_name,
                values.size,
                bin_width,
                0,
                occupied_bins,
                entropy,
                difference,
            ])

            print(
                f"Width {bin_width:.2f} | {mask_name:8} | "
                f"{values.size} voxels | "
                f"entropy {entropy:.4f} bits | "
                f"difference {difference:+.4f} bits"
            )

output_dir = project_dir / "results_defaced"
output_dir.mkdir(exist_ok=True)
output = output_dir / "pet_entropy_mask_sensitivity.csv"

with open(output, "w", newline="", encoding="utf-8") as file:
    writer = csv.writer(file)
    writer.writerow([
        "patient_id",
        "study_uid",
        "pet_file",
        "region_id",
        "mask",
        "voxel_count",
        "bin_width_suv",
        "bin_origin_suv",
        "occupied_bins",
        "histogram_entropy_bits",
        "difference_from_original_bits",
    ])
    writer.writerows(rows)

print("\nSaved:", output)