from pathlib import Path

import nibabel as nib
import numpy as np
from scipy import ndimage


project_dir = Path(__file__).parent
files = list(
    (project_dir / "nifti_defaced")
    .rglob("SUV_series_start.nii.gz")
)

if len(files) != 1:
    raise ValueError("Expected one converted study.")

study_dir = files[0].parent
pet = nib.load(files[0]).get_fdata(dtype=np.float32)
mask = nib.load(study_dir / "SEG.nii.gz").get_fdata() == 1

labels, count = ndimage.label(
    mask,
    structure=ndimage.generate_binary_structure(3, 3),
)

if count != 5:
    raise ValueError("Expected five regions in this study.")

structure = ndimage.generate_binary_structure(3, 1)

for region_id in [1, 3, 5]:
    original = labels == region_id
    expanded = ndimage.binary_dilation(
        original, structure=structure, iterations=1
    )
    added = expanded & ~original

    # Zero PET values flag possible removed content.
    # They do not prove that a voxel was removed by defacing.
    zero_count = np.count_nonzero(pet[added] == 0)
    invalid_count = np.count_nonzero(
        ~np.isfinite(pet[expanded])
    )
    overlap = added & (labels > 0) & (labels != region_id)

    print(f"\nRegion {region_id}")
    print("Added voxels:", np.count_nonzero(added))
    print("Added voxels with zero PET:", zero_count)
    print("Non-finite PET values in expanded mask:", invalid_count)
    print("Added voxels in another region:", np.count_nonzero(overlap))