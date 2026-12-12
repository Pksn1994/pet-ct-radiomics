"""
Convert the downloaded autoPET DICOM study to NIfTI.

Adapted from:
https://github.com/lab-midas/TCIA_processing

The mask orientation step follows the original dataset script.
"""

from pathlib import Path
import shutil
import sys
import tempfile

import dicom2nifti
import nibabel as nib
import nilearn.image
import numpy as np
import pydicom


def find_studies(data_dir):
    study_dirs = []

    for patient_dir in sorted(data_dir.iterdir()):
        if patient_dir.is_dir():
            for study_dir in sorted(patient_dir.iterdir()):
                if study_dir.is_dir():
                    study_dirs.append(study_dir)

    return study_dirs


def identify_modalities(study_dir):
    modalities = {}

    for series_dir in sorted(study_dir.iterdir()):
        if not series_dir.is_dir():
            continue

        files = sorted(series_dir.glob("*.dcm"))
        if not files:
            continue

        image = pydicom.dcmread(
            files[0], stop_before_pixels=True
        )
        modality = str(image.Modality)

        if modality in modalities:
            raise ValueError(
                f"More than one {modality} series in {study_dir}"
            )

        modalities[modality] = series_dir

    for modality in ["CT", "PT", "SEG"]:
        if modality not in modalities:
            raise ValueError(
                f"Missing {modality} series in {study_dir}"
            )

    return modalities


def convert_ct(ct_dir, output_dir):
    print("Converting CT...")

    with tempfile.TemporaryDirectory() as temporary_dir:
        dicom2nifti.convert_directory(
            str(ct_dir),
            temporary_dir,
            compression=True,
            reorient=True,
        )

        files = list(Path(temporary_dir).glob("*.nii.gz"))
        if len(files) != 1:
            raise ValueError(
                f"Expected one CT volume, found {len(files)}"
            )

        shutil.copy2(files[0], output_dir / "CT.nii.gz")


def time_in_seconds(value):
    value = str(value)
    hours = float(value[:2])
    minutes = float(value[2:4])
    seconds = float(value[4:])

    return hours * 3600 + minutes * 60 + seconds


def calculate_suv_factor(pet_dir):
    first_file = sorted(pet_dir.glob("*.dcm"))[0]
    image = pydicom.dcmread(
        first_file, stop_before_pixels=True
    )

    if str(image.get("Units", "")) != "BQML":
        raise ValueError(
            "This SUV calculation expects PET units of BQML."
        )

    tracer = image.RadiopharmaceuticalInformationSequence[0]

    total_dose = float(tracer.RadionuclideTotalDose)
    half_life = float(tracer.RadionuclideHalfLife)
    weight = float(image.PatientWeight)

    start_time = time_in_seconds(
        tracer.RadiopharmaceuticalStartTime
    )
    acquisition_time = time_in_seconds(
        image.AcquisitionTime
    )
    elapsed_time = acquisition_time - start_time

    if elapsed_time < 0:
        raise ValueError(
            "Acquisition time is earlier than injection time. "
            "Check the dates before calculating SUV."
        )

    if total_dose <= 0 or half_life <= 0 or weight <= 0:
        raise ValueError(
            "Dose, half-life and patient weight must be positive."
        )

    decayed_dose = total_dose * 0.5 ** (
        elapsed_time / half_life
    )
    factor = 1000 * weight / decayed_dose

    print("PET decay correction:", image.get(
        "DecayCorrection", "Not specified"
    ))
    print("Time after injection (seconds):", elapsed_time)
    print("SUV conversion factor:", factor)

    return factor


def convert_pet(pet_dir, output_dir):
    print("Converting PET...")
    suv_factor = calculate_suv_factor(pet_dir)

    with tempfile.TemporaryDirectory() as temporary_dir:
        dicom2nifti.convert_directory(
            str(pet_dir),
            temporary_dir,
            compression=True,
            reorient=True,
        )

        files = list(Path(temporary_dir).glob("*.nii.gz"))
        if len(files) != 1:
            raise ValueError(
                f"Expected one PET volume, found {len(files)}"
            )

        pet_path = output_dir / "PET.nii.gz"
        shutil.copy2(files[0], pet_path)

    pet = nib.load(pet_path)
    suv_data = (
        pet.get_fdata() * suv_factor
    ).astype(np.float32)

    suv = nib.Nifti1Image(suv_data, pet.affine)
    nib.save(suv, output_dir / "SUV.nii.gz")


def convert_mask(seg_dir, output_dir):
    print("Converting segmentation...")

    files = sorted(seg_dir.glob("*.dcm"))
    if len(files) != 1:
        raise ValueError(
            f"Expected one SEG file, found {len(files)}"
        )

    mask = pydicom.dcmread(files[0])
    mask_data = mask.pixel_array

    # This orientation step comes from the dataset authors.
    mask_data = np.transpose(mask_data, (2, 1, 0))

    shared = mask.SharedFunctionalGroupsSequence[0]
    orientation = (
        shared.PlaneOrientationSequence[0]
        .ImageOrientationPatient
    )

    if np.isclose(float(orientation[4]), 1.0):
        mask_data = np.flip(mask_data, axis=1)

    pet = nib.load(output_dir / "PET.nii.gz")

    if mask_data.shape != pet.shape:
        raise ValueError(
            f"Mask shape {mask_data.shape} differs "
            f"from PET shape {pet.shape}"
        )

    segmentation = nib.Nifti1Image(
        mask_data.astype(np.uint8),
        pet.affine,
    )
    nib.save(segmentation, output_dir / "SEG.nii.gz")


def resample_ct(output_dir):
    print("Resampling CT to the PET grid...")

    ct = nib.load(output_dir / "CT.nii.gz")
    pet = nib.load(output_dir / "PET.nii.gz")

    resampled_ct = nilearn.image.resample_to_img(
        ct,
        pet,
        interpolation="continuous",
        fill_value=-1024,
    )

    nib.save(
        resampled_ct,
        output_dir / "CTres.nii.gz",
    )


def convert_study(study_dir, output_root):
    modalities = identify_modalities(study_dir)

    output_dir = (
        output_root
        / study_dir.parent.name
        / study_dir.name
    )
    output_dir.mkdir(parents=True, exist_ok=True)

    print()
    print("Patient:", study_dir.parent.name)
    print("Output:", output_dir)

    convert_ct(modalities["CT"], output_dir)
    convert_pet(modalities["PT"], output_dir)
    convert_mask(modalities["SEG"], output_dir)
    resample_ct(output_dir)

    print("Study conversion finished.")


def main():
    if len(sys.argv) != 3:
        raise SystemExit(
            "Usage: python tcia_dicom_to_nifti.py "
            "INPUT_FOLDER OUTPUT_FOLDER"
        )

    data_dir = Path(sys.argv[1])
    output_root = Path(sys.argv[2])

    if not data_dir.is_dir():
        raise FileNotFoundError(data_dir)

    studies = find_studies(data_dir)
    if not studies:
        raise ValueError("No study folders were found.")

    print("Studies found:", len(studies))

    for study_dir in studies:
        convert_study(study_dir, output_root)

    print()
    print("Conversion complete. Check the images before analysis.")


if __name__ == "__main__":
    main()