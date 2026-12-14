"""Inspect PET timing fields used to check the SUV reference time."""

from pathlib import Path

import pydicom


project_dir = Path(__file__).parent
pet_headers = []

for path in (project_dir / "fdg_pet_ct_lesions").glob("*.dcm"):
    image = pydicom.dcmread(path, stop_before_pixels=True)

    if image.Modality == "PT":
        pet_headers.append(image)

if not pet_headers:
    raise ValueError("No PET DICOM files found.")

pet_headers.sort(
    key=lambda image: str(image.AcquisitionTime)
)

print("PET files:", len(pet_headers))

# Print distinct series-level values without listing every slice.
for name in [
    "Manufacturer",
    "Units",
    "DecayCorrection",
    "SeriesDate",
    "SeriesTime",
    "DecayCorrectionDateTime",
]:
    values = sorted({
        str(image.get(name, "Not present"))
        for image in pet_headers
    })
    print(name, ":", values)

# Siemens may store a separate scan-start reference.
private_values = set()

for image in pet_headers:
    element = image.get((0x0071, 0x1022))
    value = str(element.value) if element else "Not present"
    private_values.add(value)

print("Siemens private scan-start field:", sorted(private_values))

# Compare timing information at three points in the series.
for index in [0, len(pet_headers) // 2, len(pet_headers) - 1]:
    image = pet_headers[index]

    print("\nPET sample", index + 1)

    for name in [
        "AcquisitionDate",
        "AcquisitionTime",
        "FrameReferenceTime",
        "ActualFrameDuration",
        "DecayFactor",
    ]:
        print(name, ":", image.get(name, "Not present"))