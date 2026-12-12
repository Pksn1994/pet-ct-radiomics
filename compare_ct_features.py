"""Compare CT measurements after changing the mask boundary."""

from pathlib import Path
import csv

import nibabel as nib
import numpy as np
from scipy import ndimage


def calculate_features(values):
    return {
        "mean_ct": float(np.mean(values)),
        "median_ct": float(np.median(values)),
        "min_ct": float(np.min(values)),
        "max_ct": float(np.max(values)),
        "std_ct": float(np.std(values)),
    }


project_dir = Path(__file__).parent
selected_regions = [1, 3]

# Region 5 is excluded because a cut in CT content crosses its mask.
# Regions 2 and 4 were already excluded during the defacing checks.
files = list(
    (project_dir / "nifti_defaced")
    .rglob("CTres_linear.nii.gz")
)

if len(files) != 1:
    raise ValueError("Expected one linear-resampled CT volume.")

study_dir = files[0].parent
ct_image = nib.load(files[0])
seg_image = nib.load(study_dir / "SEG.nii.gz")

if ct_image.shape != seg_image.shape:
    raise ValueError("CT and segmentation shapes differ.")

if not np.allclose(
    ct_image.affine,
    seg_image.affine,
    rtol=0,
    atol=1e-4,
):
    raise ValueError("CT and segmentation transforms differ.")

ct = ct_image.get_fdata(dtype=np.float32)
mask_data = seg_image.get_fdata()

if not np.isin(mask_data, [0, 1]).all():
    raise ValueError("Expected a binary segmentation mask.")

labels, count = ndimage.label(
    mask_data == 1,
    structure=ndimage.generate_binary_structure(3, 3),
)

if count != 5:
    raise ValueError("Expected five regions in this study.")

structure = ndimage.generate_binary_structure(3, 1)
rows = []

print("CT file:", files[0].name)
print("Included original region IDs:", selected_regions)
print("Changes are signed intensity differences, not percentages.")

for region_id in selected_regions:
    original = labels == region_id
    original_values = ct[original]

    if not original_values.size or not np.isfinite(original_values).all():
        raise ValueError(f"Invalid CT values in Region {region_id}.")

    baseline = calculate_features(original_values)

    smaller = ndimage.binary_erosion(
        original,
        structure=structure,
        iterations=1,
    )
    larger = ndimage.binary_dilation(
        original,
        structure=structure,
        iterations=1,
    )

    masks = [
        ("smaller", smaller),
        ("original", original),
        ("larger", larger),
    ]

    print(f"\nRegion {region_id}")

    for mask_name, changed_mask in masks:
        values = ct[changed_mask]

        if not values.size:
            raise ValueError(
                f"Empty mask in Region {region_id}, {mask_name}."
            )

        if not np.isfinite(values).all():
            raise ValueError(
                f"Non-finite CT values in Region {region_id}, "
                f"{mask_name}."
            )

        features = calculate_features(values)
        print(f"\n{mask_name.capitalize()}: {values.size} voxels")

        for feature, value in features.items():
            difference = value - baseline[feature]

            rows.append([
                "PETCT_0011f3deaf",
                study_dir.name,
                files[0].name,
                "linear",
                region_id,
                mask_name,
                values.size,
                feature,
                value,
                difference,
            ])

            print(
                f"  {feature:10}: {value:.4f} "
                f"(difference {difference:+.4f})"
            )

output_dir = project_dir / "results_defaced"
output_dir.mkdir(exist_ok=True)

output_path = output_dir / "ct_feature_sensitivity_linear.csv"

with open(
    output_path,
    "w",
    newline="",
    encoding="utf-8",
) as file:
    writer = csv.writer(file)
    writer.writerow([
        "patient_id",
        "study_uid",
        "ct_file",
        "interpolation",
        "region_id",
        "mask",
        "voxel_count",
        "feature",
        "value",
        "difference_from_original",
    ])
    writer.writerows(rows)

print("\nSaved:", output_path)
print("Results include original Regions 1 and 3 only.")