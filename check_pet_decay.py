"""Check consistency of PET frame timing and decay factors."""

from pathlib import Path
import math

import pydicom


project_dir = Path(__file__).parent
dicom_dir = project_dir / "fdg_pet_ct_lesions"

offsets = []
series_dates = set()
series_times = set()
private_dates = set()

for path in sorted(dicom_dir.glob("*.dcm")):
    image = pydicom.dcmread(path, stop_before_pixels=True)

    if image.Modality != "PT":
        continue

    if image.DecayCorrection != "START":
        raise ValueError("Expected decay correction to START.")

    tracer = image.RadiopharmaceuticalInformationSequence[0]
    half_life = float(tracer.RadionuclideHalfLife)
    decay_factor = float(image.DecayFactor)

    # DICOM frame reference time is recorded in milliseconds.
    frame_time = float(image.FrameReferenceTime) / 1000

    if half_life <= 0 or decay_factor <= 0:
        raise ValueError("Invalid half-life or decay factor.")

    # Recover the decay-reference offset from the series time.
    decay_interval = (
        half_life * math.log(decay_factor) / math.log(2)
    )
    reference_offset = frame_time - decay_interval
    offsets.append(reference_offset)

    series_dates.add(str(image.SeriesDate))
    series_times.add(str(image.SeriesTime))

    private_field = image.get((0x0071, 0x1022))
    if private_field is not None:
        private_dates.add(str(private_field.value))

if not offsets:
    raise ValueError("No PET slices were found.")

largest_offset = max(abs(value) for value in offsets)

lines = [
    "PET decay-reference consistency check",
    f"PET slices checked: {len(offsets)}",
    f"Series dates: {sorted(series_dates)}",
    f"Series times: {sorted(series_times)}",
    f"Private scan-start values: {sorted(private_dates)}",
    f"Smallest reference offset: {min(offsets):.6f} seconds",
    f"Largest reference offset: {max(offsets):.6f} seconds",
    f"Largest absolute offset: {largest_offset:.6f} seconds",
]

# Allow for rounding of the stored decay factors.
if largest_offset < 1:
    lines.append(
        "Frame timing and decay factors agree with the "
        "series reference within one second."
    )
else:
    lines.append(
        "Frame timing and decay factors need further review."
    )

lines.extend([
    "",
    "This checks internal timing consistency only.",
    "It does not resolve the private-field date discrepancy.",
    "It does not independently validate absolute SUV calibration.",
])

report = "\n".join(lines)
print(report)

output_dir = project_dir / "results_defaced"
output_dir.mkdir(exist_ok=True)
output = output_dir / "pet_decay_reference_check.txt"
output.write_text(report + "\n", encoding="utf-8")

print("\nSaved:", output)