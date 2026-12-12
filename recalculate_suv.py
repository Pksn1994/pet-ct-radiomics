from pathlib import Path

import nibabel as nib
import numpy as np
import pydicom


def seconds(value):
    value = str(value)
    return (
        int(value[:2]) * 3600
        + int(value[2:4]) * 60
        + float(value[4:])
    )


project_dir = Path(__file__).parent
pet_headers = []

for path in (project_dir / "fdg_pet_ct_lesions").glob("*.dcm"):
    image = pydicom.dcmread(path, stop_before_pixels=True)
    if image.Modality == "PT":
        pet_headers.append(image)

first = pet_headers[0]
series_times = {str(image.SeriesTime) for image in pet_headers}

if len(series_times) != 1:
    raise ValueError("PET series times are inconsistent.")

reference_time = seconds(first.SeriesTime)
earliest_time = min(
    seconds(image.AcquisitionTime) for image in pet_headers
)

if reference_time != earliest_time:
    raise ValueError("Series time differs from earliest acquisition.")

if first.DecayCorrection != "START" or first.Units != "BQML":
    raise ValueError("Unexpected PET correction or units.")

tracer = first.RadiopharmaceuticalInformationSequence[0]
elapsed = reference_time - seconds(
    tracer.RadiopharmaceuticalStartTime
)

if elapsed < 0:
    raise ValueError("Check injection and acquisition dates.")

dose = float(tracer.RadionuclideTotalDose)
half_life = float(tracer.RadionuclideHalfLife)
weight = float(first.PatientWeight)

decayed_dose = dose * 0.5 ** (elapsed / half_life)
factor = weight * 1000 / decayed_dose

pet_paths = list(
    (project_dir / "nifti_defaced").rglob("PET.nii.gz")
)
if len(pet_paths) != 1:
    raise ValueError("Expected one PET volume.")

pet = nib.load(pet_paths[0])
data = (pet.get_fdata() * factor).astype(np.float32)
output = pet_paths[0].parent / "SUV_series_start.nii.gz"

nib.save(nib.Nifti1Image(data, pet.affine), output)

print("Reference time:", first.SeriesTime)
print("Seconds after injection:", elapsed)
print("SUV factor:", factor)
print("Saved:", output)