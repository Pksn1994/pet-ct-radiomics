"""Check DICOM segmentation positions against the converted mask."""

from pathlib import Path

import nibabel as nib
import numpy as np
import pydicom


def get_sequence_item(frame, shared, name):
    if hasattr(frame, name):
        return getattr(frame, name)[0]
    if hasattr(shared, name):
        return getattr(shared, name)[0]
    raise ValueError(f"Missing geometry information: {name}")


project_dir = Path(__file__).parent
dicom_dir = project_dir / "fdg_pet_ct_lesions"

seg_files = []
pet_headers = []

for path in sorted(dicom_dir.glob("*.dcm")):
    image = pydicom.dcmread(path, stop_before_pixels=True)

    if image.Modality == "SEG":
        seg_files.append(path)
    elif image.Modality == "PT":
        pet_headers.append(image)

if len(seg_files) != 1 or not pet_headers:
    raise ValueError("Expected one SEG object and a PET series.")

seg = pydicom.dcmread(seg_files[0])
frames = seg.pixel_array
shared = seg.SharedFunctionalGroupsSequence[0]
frame_info = seg.PerFrameFunctionalGroupsSequence

if len(seg.SegmentSequence) != 1:
    raise ValueError("This check expects one segmentation label.")

if len(frames) != len(frame_info):
    raise ValueError("Frame count and frame metadata differ.")

study_ids = {str(image.StudyInstanceUID) for image in pet_headers}
if study_ids != {str(seg.StudyInstanceUID)}:
    raise ValueError("PET and SEG study identifiers differ.")

reference_ids = {
    str(image.FrameOfReferenceUID) for image in pet_headers
}
if reference_ids != {str(seg.FrameOfReferenceUID)}:
    raise ValueError("PET and SEG coordinate reference identifiers differ.")

nifti_files = list(
    (project_dir / "nifti_defaced").rglob("SEG.nii.gz")
)
if len(nifti_files) != 1:
    raise ValueError("Expected one converted NIfTI mask.")

mask_image = nib.load(nifti_files[0])
saved_mask = mask_image.get_fdata() == 1
inverse_affine = np.linalg.inv(mask_image.affine)

expected_mask = np.zeros(saved_mask.shape, dtype=bool)

outside_count = 0
largest_offset = 0.0
dicom_voxels = 0
segment_numbers = set()

for frame, info in zip(frames, frame_info):
    position = get_sequence_item(
        info, shared, "PlanePositionSequence"
    )
    orientation = get_sequence_item(
        info, shared, "PlaneOrientationSequence"
    )
    measures = get_sequence_item(
        info, shared, "PixelMeasuresSequence"
    )

    origin = np.asarray(
        position.ImagePositionPatient, dtype=float
    )
    directions = np.asarray(
        orientation.ImageOrientationPatient, dtype=float
    )
    spacing = np.asarray(
        measures.PixelSpacing, dtype=float
    )

    segment_numbers.add(
        int(info.SegmentIdentificationSequence[0]
            .ReferencedSegmentNumber)
    )

    row, column = np.where(frame != 0)
    dicom_voxels += len(row)

    if not len(row):
        continue

    # DICOM coordinates use LPS.
    # PixelSpacing lists row spacing, then column spacing.
    points = (
        origin
        + column[:, None] * spacing[1] * directions[:3]
        + row[:, None] * spacing[0] * directions[3:]
    )

    # NiBabel's world coordinates use RAS.
    points[:, :2] *= -1

    homogeneous = np.column_stack(
        [points, np.ones(len(points))]
    )
    voxel_positions = (
        inverse_affine @ homogeneous.T
    ).T[:, :3]

    indices = np.rint(voxel_positions).astype(int)
    offset = np.max(np.abs(voxel_positions - indices))
    largest_offset = max(largest_offset, float(offset))

    inside = np.all(
        (indices >= 0)
        & (indices < np.asarray(saved_mask.shape)),
        axis=1,
    )
    outside_count += int(np.count_nonzero(~inside))

    valid = indices[inside]
    expected_mask[tuple(valid.T)] = True

missing = np.count_nonzero(expected_mask & ~saved_mask)
extra = np.count_nonzero(saved_mask & ~expected_mask)

print("SEG frames:", len(frames))
print("Referenced segment numbers:", sorted(segment_numbers))
print("DICOM foreground voxels:", dicom_voxels)
print("Mapped unique foreground voxels:", expected_mask.sum())
print("Saved NIfTI foreground voxels:", saved_mask.sum())
print("Foreground voxels outside NIfTI grid:", outside_count)
print("Largest offset from voxel centre:", largest_offset)
print("Missing foreground voxels in saved mask:", missing)
print("Extra foreground voxels in saved mask:", extra)

if (
    outside_count == 0
    and largest_offset < 0.01
    and missing == 0
    and extra == 0
    and dicom_voxels == int(expected_mask.sum())
):
    print("\nPASS: foreground positions match the DICOM geometry.")
else:
    print("\nREVIEW: the converted mask needs further investigation.")