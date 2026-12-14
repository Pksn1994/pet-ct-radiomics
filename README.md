# PET/CT Radiomics

I used one public PET/CT study to explore how segmentation boundaries and image-processing settings affect quantitative measurements. This is an independent learning project following my MSc in Applied Physics.

This version covers basic PET and CT intensity statistics, mask erosion and dilation, PET histogram entropy and a comparison of CT interpolation settings. It is a single-patient exploratory study. I have not calculated spatial texture features or built a clinical prediction model.

## Aim

I wanted to see how measurements change when I change the mask boundary or the way image intensities are grouped into histogram bins. I also checked the conversion from DICOM to NIfTI before interpreting the results.

## Data and tools

I used the defaced DICOM release of **FDG-PET-CT-Lesions**, downloaded through the Imaging Data Commons on 12 December 2026.

- Patient: `PETCT_0011f3deaf`
- Study UID: `1.3.6.1.4.1.14519.5.2.1.4219.6651.389860614478618826979455610445`
- Download: 391 CT images, 326 PET images and one segmentation object with 326 frames
- [Dataset and access information](https://www.cancerimagingarchive.net/collection/fdg-pet-ct-lesions/)
- [Dataset DOI](https://doi.org/10.7937/gkr0-xv29) and [data paper](https://doi.org/10.1038/s41597-022-01718-3)
- [IDC collection](https://portal.imaging.datacommons.cancer.gov/collections/fdg_pet_ct_lesions/)

The defaced DICOM release is listed under CC BY 4.0. Please follow the dataset's citation and use requirements. The scan files are not included in this repository. The figures were made from these images, with outlines added.

I used Python 3.12.3 in Ubuntu through WSL, with NumPy, pydicom, dicom2nifti, NiBabel, Nilearn, SciPy and Matplotlib. Package versions are recorded in `requirements-wsl.txt`. The conversion script was adapted from the dataset authors' [TCIA_processing code](https://github.com/lab-midas/TCIA_processing), provided under the MIT licence. Its attribution and licence should be retained when redistributing adapted code.

I previously analysed the prepared NIfTI release. After losing my local copy, I downloaded and converted the defaced DICOM version of the same study. Earlier results at the repository root are separate from the current results in `results_defaced` and should not be mixed with them.

## Conversion and checks

I converted CT, PET and segmentation to NIfTI and resampled CT to the PET grid. The analysis reads `SUV_series_start.nii.gz` and `CTres_linear.nii.gz`. All three analysis images have dimensions of 400 × 400 × 326 and matching spatial transforms.

The supplied mask contains 1,299 foreground voxels across 23 slices. Mapping the DICOM segmentation's foreground positions into the NIfTI grid reproduced all 1,299 voxels, with no missing, extra or out-of-grid voxels. The largest offset from a voxel centre was approximately 0.000027 voxels. This checks mask conversion geometry, not clinical segmentation accuracy or anatomical PET/CT alignment.

### SUV reference time

The PET images have units of BQML and report `DecayCorrection = START`. I calculated body-weight SUV using a weight of 68 kg, an injected activity of 327 MBq and a half-life of 6,586.2 seconds. I used the series reference time of 13:10:23, which matched the earliest acquisition time. The injection time was 12:10:00, giving 3,623 seconds and an SUV factor of approximately 0.000304477.

Across all 326 PET slices, frame-reference times and decay factors agreed with the series reference within 0.264 seconds. However, the Siemens private scan-start field has a date one day earlier than the series date, despite the same time of day. I have not resolved this discrepancy. The timing check supports internal consistency but does not independently validate absolute SUV calibration. Absolute SUVs differ from the earlier prepared NIfTI results.

### Regions used

I identified five connected regions using 26-connectivity in 3D. Region numbers are algorithm labels, not a ranking by size or confirmed separate clinical lesions.

| Region | Original voxels | PET | CT |
|---|---:|---|---|
| 1 | 103 | Included | Included provisionally |
| 2 | 59 | Excluded | Excluded |
| 3 | 280 | Included | Included provisionally |
| 4 | 41 | Excluded | Excluded |
| 5 | 816 | Included | Excluded |

PET content was removed within Regions 2 and 4. Region 5 was also excluded from CT because a sharp cut in CT content crossed its mask. I excluded whole regions rather than selectively deleting low-valued voxels.

Expanded PET masks for Regions 1, 3 and 5 contained no non-finite values. Their added voxels had no zero PET values or overlap with another labelled region. These checks do not establish that all image content and alignment are correct.

![PET and CT region views](results_defaced/pet_ct_regions.png)

PET is on the left and linear-resampled CT on the right. All regions remain visible for context, with exclusions marked separately for each modality. Each region is shown on its slice with the most mask voxels. Crops are not all at the same scale. Slice indices start at zero.

## Settings

| Step | Setting |
|---|---|
| Connected components | 26-connectivity in 3D |
| Mask changes | One erosion or dilation step using face-sharing neighbours |
| Histogram bin widths | 0.25, 0.5 and 1.0 SUV, common origin of zero |
| Entropy | `-sum(p * log2(p))`, occupied-bin frequencies, no sample-size bias correction |
| Standard deviation | Population calculation, NumPy default |
| Current CT resampling | Linear interpolation to the PET grid, fill value −1,024 |
| PET / CT overview display | 0–10 SUV / −150 to 250 CT intensity units |

Measurements use unclipped image values. Erosion and dilation follow the voxel grid and do not move boundaries by a uniform distance in millimetres. New SUV and mask NIfTI headers report unknown spatial units, while the CT header reports mm. I have not made this metadata consistent or reported physical volumes.

## PET results

The retained original PET masks contain 1,199 voxels in total. Their pooled mean SUV was **6.407161**, median **5.097994**, maximum **19.113062** and standard deviation **3.815290**. All selected values were finite.

### Mask changes

Mean and median SUV increased after shrinking and decreased after expanding in all three retained regions. The median changed more than the mean in these comparisons. Maximum SUV stayed unchanged because a highest-value voxel remained within each smaller mask and expansion added no higher value. This does not establish general robustness of maximum SUV.

![PET measurements after mask changes](results_defaced/pet_feature_sensitivity.png)

For Region 5:

| Mask | Voxels | Mean SUV | Change |
|---|---:|---:|---:|
| Smaller | 432 | 9.964 | +40.28% |
| Original | 816 | 7.103 | 0.00% |
| Larger | 1,305 | 5.016 | −29.38% |

Shrinking left only 19 voxels in Region 1. Changes in included tissue and sample size therefore matter when interpreting the results. Percentage changes for the retained regions matched the earlier analysis to rounding, but a common SUV scale factor cancels in percentage changes, so this is not an independent calibration check.

### Bin width and histogram entropy

I first kept the masks unchanged and varied the bin width. Histogram entropy decreased as bins became wider in all three regions.

![PET entropy at different bin widths](results_defaced/pet_discretization.png)

I then repeated the calculation for smaller, original and larger masks. Differences below are relative to the original mask at the same bin width.

![PET entropy after mask changes](results_defaced/pet_entropy_mask_sensitivity.png)

For Region 1, shrinking changed entropy by **−1.0477 bits** at 0.25 SUV and **+0.0181 bits** at 1.0 SUV. Even the direction of the difference depended on bin width in this example. The smaller mask contained only 19 voxels, so sample size also affects interpretation. Histogram entropy describes the intensity distribution, not the spatial arrangement of voxels or tumour biology.

## CT results

The first CT resampling used continuous interpolation. It introduced values outside the source range: approximately −1,378 to 3,185 compared with −1,024 to 3,023 in the source CT. Linear interpolation avoided this overshoot, giving a range of −1,024 to approximately 2,913.

Changing interpolation did not explain the whole Region 5 difference from the earlier release. Its mean was 10.56 with continuous interpolation and 11.73 with linear interpolation, compared with 70.33 previously. Inspection showed 37 voxels near −1,024 along a sharp cut inside the mask. This suggested removed content, although the exact origin of the cut was not established. I therefore excluded Region 5 from CT analysis.

I compared mean, median, minimum, maximum and standard deviation for Regions 1 and 3 using linear-resampled CT. I used signed intensity differences, since percentage changes are difficult to interpret for negative or near-zero baselines.

![CT measurements after mask changes](results_defaced/ct_feature_sensitivity_linear.png)

Mean and median CT intensity increased after shrinking and decreased after expanding in both regions. Expanding Region 3 also lowered its minimum and increased its standard deviation. The chart panels use different vertical scales.

For Region 3:

| Mask | Voxels | Mean CT intensity | Difference |
|---|---:|---:|---:|
| Smaller | 85 | 16.70 | +24.51 |
| Original | 280 | −7.81 | 0.00 |
| Larger | 558 | −53.20 | −45.39 |

CT Regions 1 and 3 are retained provisionally. The current CT files are `ct_region_statistics_linear.csv` and `ct_feature_sensitivity_linear.csv`. Older CT summaries without `linear` in their names are superseded diagnostic outputs.

## Running the workflow

The scripts currently expect this specific study. Download its CT, PT and SEG series from the IDC collection, using the patient and study identifiers above, and save the flat DICOM download in `fdg_pet_ct_lesions` beside the scripts.

In Ubuntu, create an environment and install the recorded packages:

```bash
python3 -m venv ~/pet-ct-radiomics-venv
~/pet-ct-radiomics-venv/bin/python -m pip install -r requirements-wsl.txt
```

Run preparation and conversion in order:

```bash
~/pet-ct-radiomics-venv/bin/python prepare_dicoms.py
~/pet-ct-radiomics-venv/bin/python tcia_dicom_to_nifti.py ./dicom_sorted ./nifti_defaced
~/pet-ct-radiomics-venv/bin/python recalculate_suv.py
~/pet-ct-radiomics-venv/bin/python resample_ct_linear.py
```

Then run the analysis and plotting scripts:

```bash
~/pet-ct-radiomics-venv/bin/python inspect_images.py
~/pet-ct-radiomics-venv/bin/python compare_pet_features.py
~/pet-ct-radiomics-venv/bin/python plot_feature_sensitivity.py
~/pet-ct-radiomics-venv/bin/python compare_ct_features.py
~/pet-ct-radiomics-venv/bin/python plot_ct_sensitivity.py
~/pet-ct-radiomics-venv/bin/python test_pet_discretization.py
~/pet-ct-radiomics-venv/bin/python plot_pet_discretization.py
~/pet-ct-radiomics-venv/bin/python test_pet_entropy_masks.py
~/pet-ct-radiomics-venv/bin/python plot_pet_entropy_masks.py
```

The conversion checks are `check_seg_geometry.py`, `check_pet_reference.py`, `check_pet_decay.py` and `check_expanded_masks.py`. Run them with the same environment. They check specific properties and do not certify the full conversion.

On my laptop, commands can also be run from PowerShell, for example:

```powershell
wsl /home/footuser/pet-ct-radiomics-venv/bin/python ./inspect_images.py
```

Replace the environment path with your own. The scripts save figures without opening plot windows. `analyse_defaced.py`, if present, is an earlier duplicate and is not required.

## Main outputs

Current outputs are saved in `results_defaced`.

| Files | Contents |
|---|---|
| `analysis_notes.txt` | Input files, region selections and settings |
| `pet_mask_statistics.csv`, `pet_region_statistics.csv` | Pooled and regional PET statistics |
| `selected_regions_mask_sensitivity.csv`, `region5_mask_sensitivity.csv` | Mean SUV after mask changes |
| `pet_feature_sensitivity.csv` and `.png` | PET measurement comparison |
| `pet_discretization.csv` and `.png` | Entropy at different bin widths |
| `pet_entropy_mask_sensitivity.csv` and `.png` | Combined entropy experiment |
| `ct_region_statistics_linear.csv` | CT statistics for Regions 1 and 3 |
| `ct_feature_sensitivity_linear.csv` and `.png` | CT mask-change comparison |
| `pet_decay_reference_check.txt` | Internal timing check and its limits |
| `pet_ct_regions.png`, `region_locations.csv` | Region views and slice locations for all five regions |
| `mask_voxels_per_slice.csv` | Counts for the complete supplied mask |

The main script also saves PET and CT slice overviews, a PET histogram and the Region 5 mask-change figure. Overviews retain excluded regions for context.

## Limitations

- This is one scan. Regions from the same patient are not independent patient samples.
- Defacing removed image content. CT region selection remains provisional, and anatomical alignment and coverage have not been fully validated.
- Absolute SUV calibration is not independently validated. The private-field date discrepancy remains unresolved.
- Mask foreground geometry matched for this study, but the dataset-specific converter has not been validated for other studies.
- Erosion and dilation changed voxel counts substantially. Histogram entropy also depends on bin width and sample size.
- Spatial-unit metadata remains inconsistent. No physical-volume or uniform-distance boundary measurements are reported.
- No clinical conclusions, prediction model or general claim of feature robustness is made.

## Conclusion

In this scan, changing the mask boundary changed several PET and CT measurements. PET entropy also depended on histogram bin width, and combining the two settings sometimes changed the direction of the measured difference.

The conversion work showed why numerical checks need to be considered alongside the images. Linear CT interpolation removed overshoot but could not restore missing image content. Checking DICOM geometry supported the mask conversion, while the PET timing check supported internal consistency without establishing absolute SUV calibration.

The planned experiments for this single-patient version are complete. Future work could include independent SUV validation, fuller CT coverage review, consistent spatial units, spatial texture features and more patients. The present results are exploratory and are not intended for clinical decisions.

## Future extensions

- Repeat the analysis with more patients to study variation between cases.
- Independently validate the SUV calculation and investigate the date discrepancy.
- Review PET/CT alignment and CT coverage more fully.
- Confirm spatial units before calculating region volumes or testing
  boundary changes defined in millimetres.
- Compare additional resampling and intensity-discretization settings.
- Extract spatial texture features with clearly recorded settings.
- Simplify the scripts so the same workflow can be applied to multiple studies.

The planned experiments for this single-patient exploratory version
are complete. These extensions would support a broader assessment
of measurement sensitivity.
