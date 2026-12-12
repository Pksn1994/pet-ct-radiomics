from pathlib import Path

import nibabel as nib
from nilearn.image import resample_to_img


project_dir = Path(__file__).parent
files = list(
    (project_dir / "nifti_defaced").rglob("CT.nii.gz")
)

if len(files) != 1:
    raise ValueError("Expected one CT volume.")

study_dir = files[0].parent
ct = nib.load(files[0])
pet = nib.load(study_dir / "PET.nii.gz")

linear_ct = resample_to_img(
    ct,
    pet,
    interpolation="linear",
    fill_value=-1024,
)

output = study_dir / "CTres_linear.nii.gz"
nib.save(linear_ct, output)

print("Saved:", output)