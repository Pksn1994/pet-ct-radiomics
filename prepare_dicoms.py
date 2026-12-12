from pathlib import Path
import shutil

import pydicom


project_dir = Path(__file__).parent
source_dir = project_dir / "fdg_pet_ct_lesions"
output_dir = project_dir / "dicom_sorted"

counts = {}

for path in sorted(source_dir.glob("*.dcm")):
    image = pydicom.dcmread(path, stop_before_pixels=True)

    folder = (
        output_dir
        / str(image.PatientID)
        / str(image.StudyInstanceUID)
        / str(image.SeriesInstanceUID)
    )
    folder.mkdir(parents=True, exist_ok=True)

    destination = folder / path.name
    if not destination.exists():
        shutil.copy2(path, destination)

    modality = str(image.Modality)
    counts[modality] = counts.get(modality, 0) + 1

for modality, count in sorted(counts.items()):
    print(f"{modality}: {count} files")

print("Prepared DICOM folders in:", output_dir)