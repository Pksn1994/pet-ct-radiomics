from pathlib import Path
import csv

import nibabel as nib
import numpy as np
from scipy import ndimage


def calculate_features(values):
    return {
        "mean_suv": float(np.mean(values)),
        "median_suv": float(np.median(values)),
        "max_suv": float(np.max(values)),
        "std_suv": float(np.std(values)),
    }


project_dir = Path(__file__).parent
files = list(
    (project_dir / "nifti_defaced")
    .rglob("SUV_series_start.nii.gz")
)

if len(files) != 1:
    raise ValueError("Expected one converted study.")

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

if count != 5:
    raise ValueError("Expected five regions in this study.")

structure = ndimage.generate_binary_structure(3, 1)
rows = []

for region_id in [1, 3, 5]:
    original = labels == region_id
    baseline = calculate_features(pet[original])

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

    for mask_name, changed_mask in masks:
        values = pet[changed_mask]

        if not values.size or not np.isfinite(values).all():
            raise ValueError(
                f"Invalid values in Region {region_id}, {mask_name}"
            )

        features = calculate_features(values)

        for feature, value in features.items():
            reference = baseline[feature]
            change = (
                100 * (value - reference) / reference
                if reference != 0 else np.nan
            )

            rows.append([
                "PETCT_0011f3deaf",
                study_dir.name,
                region_id,
                mask_name,
                values.size,
                feature,
                value,
                change,
            ])

            print(
                f"{mask_name:8} {feature:10}: "
                f"{value:.4f} ({change:+.2f}%)"
            )

output_dir = project_dir / "results_defaced"
output_dir.mkdir(exist_ok=True)
output_path = output_dir / "pet_feature_sensitivity.csv"

with open(output_path, "w", newline="", encoding="utf-8") as file:
    writer = csv.writer(file)
    writer.writerow([
        "patient_id",
        "study_uid",
        "region_id",
        "mask",
        "voxel_count",
        "feature",
        "value",
        "change_pct",
    ])
    writer.writerows(rows)

print("\nSaved:", output_path)