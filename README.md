# PET/CT Radiomics

I am learning to analyse PET/CT images and study how quantitative measurements change when preprocessing or segmentation settings are changed.

I started with one study from the FDG-PET-CT-Lesions dataset. So far, I have calculated basic PET and CT intensity statistics and tested changes to the segmentation boundary. Texture features and comparisons between patients are still to be done.

## Aim

I want to investigate how image preprocessing and segmentation choices affect radiomic features. The current work compares basic PET and CT intensity measurements after changes to the mask boundary in one scan.

## Data used in the current analysis

- Dataset: FDG-PET-CT-Lesions
- Patient ID: `PETCT_0011f3deaf`
- Study UID: `1.3.6.1.4.1.14519.5.2.1.4219.6651.389860614478618826979455610445`
- Source: the defaced DICOM version available through the Imaging Data Commons (IDC)
- Downloaded: 12 December 2026
- Downloaded files: 391 CT images, 326 PET images, and one DICOM segmentation object containing 326 frames

Dataset links:

- [TCIA collection and access information](https://www.cancerimagingarchive.net/collection/fdg-pet-ct-lesions/)
- [Dataset DOI](https://doi.org/10.7937/gkr0-xv29)
- [Data paper](https://doi.org/10.1038/s41597-022-01718-3)
- [IDC collection](https://portal.imaging.datacommons.cancer.gov/collections/fdg_pet_ct_lesions/)

The defaced DICOM release is listed under CC BY 4.0. Please follow the dataset's citation and use requirements. The figures were generated from the dataset, with segmentation outlines added. Scan files are kept locally and are not included in this repository.

I previously worked with the prepared NIfTI release. After losing my local copy, I downloaded the defaced DICOM version of the same study and converted it locally. The current analysis uses this version. Earlier results from the prepared NIfTI files are a separate analysis and should not be mixed with the current results.

## Tools

- Python 3.12.3 in Ubuntu through WSL
- NumPy for arrays and statistics
- pydicom for reading DICOM headers and segmentation data
- dicom2nifti for CT and PET conversion
- NiBabel for NIfTI images
- Nilearn for resampling CT to the PET grid
- SciPy for connected regions, erosion and dilation
- Matplotlib for figures
- VS Code for editing and running the scripts

`requirements-wsl.txt` records the WSL environment. It includes the conversion packages installed during this update. `requirements.txt` records the earlier Windows environment.

The conversion script was adapted from the dataset authors' [TCIA_processing code](https://github.com/lab-midas/TCIA_processing). Their code is provided under the MIT licence. Attribution and the upstream licence should be retained when redistributing adapted code.

## Work completed

- Checked that the CT, PET and segmentation belong to the same patient and study.
- Arranged copies of the flat DICOM download into patient, study and series folders.
- Converted CT, PET and segmentation to NIfTI.
- Resampled CT to the PET grid.
- Inspected the PET units and timing information used for SUV conversion.
- Checked image shapes, spatial transforms, mask labels, and connected-region sizes.
- Compared regional PET measurements with the earlier results.
- Made PET and CT overview figures and closer views of the regions.
- Excluded regions affected by defacing from the current statistics.
- Repeated the mask-boundary experiment for the retained regions.
- Compared mean, median, maximum, and standard deviation of SUV after mask changes.
- Checked expanded PET masks for zero values, non-finite values, and overlap with other regions.
- Compared continuous and linear CT resampling and excluded CT Region 5 after inspecting the cut through its mask.
- Calculated CT mask-change measurements for Regions 1 and 3 using linear interpolation.
- Saved new results separately in `results_defaced`.

## Conversion and SUV calculation

The downloaded PET images have units of BQML. I calculated body-weight SUV using patient weight, injected activity, radionuclide half-life, and elapsed time after injection.

The PET images report `DecayCorrection = START`. Their acquisition times vary across slices. The first conversion used the acquisition time of a file selected by filename, which made the SUV factor depend on the selected file. I kept that conversion separate and generated `SUV_series_start.nii.gz` for the current analysis.

For this study, `SeriesTime` is 13:10:23 and matches the earliest acquisition time. The injection time is 12:10:00, giving 3,623 seconds between injection and the selected reference time. The recorded patient weight is 68 kg, injected activity is 327 MBq, and half-life is 6,586.2 seconds. The resulting SUV factor is approximately 0.000304477.

This records the reference-time choice used in the current calculation. I have not independently validated the SUV conversion against a reference implementation or recovered the original prepared SUV volume. The absolute SUV values differ from the earlier NIfTI results.

The conversion script generates `CT.nii.gz`, `PET.nii.gz`, `SEG.nii.gz`, `CTres.nii.gz` and an initial `SUV.nii.gz`. The current analysis instead reads `SUV_series_start.nii.gz` for PET and `CTres_linear.nii.gz` for CT. These are generated by `recalculate_suv.py` and `resample_ct_linear.py`.

## Image and mask checks

The resampled CT, PET and segmentation have dimensions of 400 × 400 × 326, matching spatial transforms and voxel spacing values of approximately 2.03642 × 2.03642 × 3.0.

The source DICOM headers provide pixel spacing and slice thickness. The new SUV and segmentation NIfTI headers report unknown spatial units, while the resampled CT header reports mm. I have not yet made the unit metadata consistent across the converted files. Physical-volume and distance-based experiments are not included here.

The supplied mask contains 1,299 voxels labelled 1 across 23 slices. Using 26-connectivity, which includes face-, edge- and corner-sharing neighbours, gives five connected regions.

| Original region ID | Voxels | PET analysis | CT comparison |
|---|---:|---|---|
| 1 | 103 | Included | Included provisionally |
| 2 | 59 | Excluded | Excluded |
| 3 | 280 | Included | Included provisionally |
| 4 | 41 | Excluded | Excluded |
| 5 | 816 | Included | Excluded because a cut in CT content crosses the mask |

Region IDs are assigned by the connected-component algorithm. They are not a ranking by size and do not automatically identify separate clinical lesions.

Region 2 has 48 zero-valued PET voxels within its mask. All 41 PET voxels in Region 4 are zero. The overview figure also shows removed image content in these regions. I excluded the complete regions rather than removing individual zero-valued voxels from their statistics.

The retained original masks contain 1,199 voxels in total. Regions 1, 3 and 5 have no zero-valued PET voxels within their original masks. I also checked the expanded PET masks. Their added voxels contained no zero PET values or overlap with another labelled region, and all expanded-mask PET values were finite. This screening does not prove that the images are unaffected by every processing step.

Matching shapes and transforms do not prove anatomical alignment. The plots provide visual checks on selected slices.

![PET and CT region views](results_defaced/pet_ct_regions.png)

This diagnostic figure retains all five regions for context. Exclusions are marked separately for each modality: PET excludes Regions 2 and 4, while CT excludes Regions 2, 4 and 5. The CT panels use linear-resampled CT. PET is shown on the left and CT on the right. Each region is shown on the slice containing its most mask voxels. Crops cover different areas, so they are not all at the same scale.

## PET statistics for the retained regions together

These measurements combine the original masks of Regions 1, 3 and 5. They do not describe the complete supplied mask.

| Measurement | Value |
|---|---:|
| Voxels | 1,199 |
| Mean SUV | 6.407161 |
| Median SUV | 5.097994 |
| Maximum SUV | 19.113062 |
| Standard deviation | 3.815290 |

All selected PET values were finite. Standard deviation uses NumPy's default population calculation.

![PET histogram for retained regions](results_defaced/pet_suv_histogram.png)

Regional measurements are saved in `results_defaced/pet_region_statistics.csv`.

## Testing changes to the mask boundary

I used one erosion step to shrink each retained region and one dilation step to expand it. Both operations used face-sharing neighbours in 3D. Each region was changed independently.

For Region 5:

| Mask | Voxels | Mean SUV | Change from original |
|---|---:|---:|---:|
| Smaller | 432 | 9.964 | +40.28% |
| Original | 816 | 7.103 | 0% |
| Larger | 1,305 | 5.016 | −29.38% |

![Mask changes for Region 5](results_defaced/region5_mask_changes.png)

Blue shows the smaller mask, red the original and green the larger mask. The figure shows slice 298. Measurements use the full 3D masks, with unclipped PET values. The PET display range is 0–10 SUV.

Results for all three retained regions:

| Region | Mean SUV change after shrinking | Mean SUV change after expanding |
|---|---:|---:|
| 1 | +108.22% | −44.97% |
| 3 | +57.54% | −33.95% |
| 5 | +40.28% | −29.38% |

Mean SUV increased after shrinking and decreased after expanding in these regions. Shrinking left only 19 voxels in Region 1, 85 in Region 3 and 432 in Region 5. The change in included tissue must therefore be considered alongside the percentage changes.

These percentage changes match the earlier analysis to rounding for the retained regions, although the absolute SUVs differ. A common multiplicative SUV factor cancels in a percentage change. This agreement does not independently validate the SUV calibration.

The operations follow the voxel grid. They do not move the boundary by a uniform distance in millimetres. The expanded PET masks passed the zero-value, finite-value and neighbouring-region screening described above. CT content must be assessed separately.

## Comparing PET measurements after mask changes

I repeated the mask experiment using the mean, median, maximum, and
standard deviation of SUV for Regions 1, 3, and 5.

![PET feature sensitivity](results_defaced/pet_feature_sensitivity.png)

The median changed more than the mean in all three regions, for both
shrinking and expanding. Maximum SUV stayed unchanged because a
highest-value voxel remained inside each smaller mask and no higher
value was added by expansion. This does not show that maximum SUV
is generally robust to segmentation changes.

Standard deviation changed in different directions across the regions.
The smaller masks also contained fewer voxels, especially Region 1,
which was reduced from 103 to 19 voxels.

These results describe three regions from one scan. The full values
and percentage changes are saved in
`results_defaced/pet_feature_sensitivity.csv`.

I used `compare_pet_features.py` to calculate the measurements and
`plot_feature_sensitivity.py` to make the figure.
## Testing PET intensity bin widths

I calculated histogram entropy using SUV bin widths of 0.25, 0.5
and 1.0 for Regions 1, 3, and 5. I kept the original masks unchanged
and used bins with a common origin of zero.

![PET histogram entropy](results_defaced/pet_discretization.png)

Entropy decreased as the bins became wider in all three regions.
Wider bins group more intensity values together, so the result
depends on how the histogram is defined.

This is histogram entropy, which describes the intensity distribution.
It does not measure the spatial arrangement of voxels or establish
differences in tumour biology.

The results are saved in `results_defaced/pet_discretization.csv`.


## CT measurements and mask changes

I repeated the mask experiment using CT intensity. For this comparison, I used Regions 1 and 3. Region 5 remains in the PET experiment but is excluded from the CT comparison.

### Why I excluded Region 5 from CT

The locally converted CT gave a much lower mean for Region 5 than the earlier prepared NIfTI file. I checked the image rather than treating this as a change in tissue intensity.

With the first, continuous interpolation setting, the source CT range of −1,024 to 3,023 became approximately −1,378 to 3,185 after resampling. This showed that resampling had introduced values outside the source range.

I then resampled the same CT to the same PET grid using linear interpolation. The resulting range was −1,024 to approximately 2,913, without the overshoot below the source minimum. However, the Region 5 mean remained low, changing from 10.56 with continuous interpolation to 11.73 with linear interpolation. The earlier prepared NIfTI result was 70.33. Interpolation alone therefore did not explain the difference.

In the linear-resampled CT, 37 voxels inside Region 5 were near −1,024. A view of slice 301 showed these voxels along a sharp cut through the anatomy inside the mask. This suggests removed image content, although I have not established the exact origin of the cut. I excluded the whole region from CT analysis rather than removing selected low-valued voxels.

Regions 1 and 3 are retained provisionally. Their inclusion does not mean that alignment or image integrity has been fully validated.

### Current CT comparison

`compare_ct_features.py` reads `CTres_linear.nii.gz` and calculates mean, median, minimum, maximum and population standard deviation for the smaller, original and larger masks of Regions 1 and 3.

I report signed differences in CT intensity units. Percentage changes would be difficult to interpret when the original value is negative or close to zero. Display limits are not applied to these calculations.

For Region 3:

| Mask | Voxels | Mean CT intensity | Difference from original |
|---|---:|---:|---:|
| Smaller | 85 | 16.70 | +24.51 |
| Original | 280 | −7.81 | 0.00 |
| Larger | 558 | −53.20 | −45.39 |

These measurements describe different sets of voxels from the same region. They do not establish clinical significance or robustness across patients.

The current CT comparison is saved in `results_defaced/ct_feature_sensitivity_linear.csv`. The older `ct_region_statistics.csv` and `ct_feature_sensitivity.csv`, if present, use the earlier CT processing and include Region 5. They are diagnostic or superseded outputs and should not be used as the current CT findings.

The main script now reads `CTres_linear.nii.gz` and saves CT statistics
for Regions 1 and 3 in `ct_region_statistics_linear.csv`.
The separate `compare_ct_features.py` script calculates the CT
measurements after shrinking and expanding the masks.

![CT measurements after mask changes](results_defaced/ct_feature_sensitivity_linear.png)

Mean and median CT intensity increased after shrinking and decreased
after expanding in both regions. Expanding Region 3 also lowered its
minimum intensity and increased its standard deviation.

These are signed differences in CT intensity units, not percentages.
The panels use different vertical scales. The results describe two
regions from one scan.

## Running the workflow

The scripts currently expect this specific study. The input data folders are beside the scripts in the main project folder.

The flat IDC download is stored in `fdg_pet_ct_lesions`. `prepare_dicoms.py` copies these files into `dicom_sorted`, arranged by patient ID, study UID and series UID. The original download is retained.

From the project folder in Ubuntu, create an environment if needed:

```bash
python3 -m venv ~/pet-ct-radiomics-venv
~/pet-ct-radiomics-venv/bin/python -m pip install numpy scipy nibabel matplotlib pydicom dicom2nifti tqdm nilearn
```

Run the preparation and conversion steps in order:

```bash
~/pet-ct-radiomics-venv/bin/python prepare_dicoms.py
~/pet-ct-radiomics-venv/bin/python tcia_dicom_to_nifti.py ./dicom_sorted ./nifti_defaced
~/pet-ct-radiomics-venv/bin/python recalculate_suv.py
~/pet-ct-radiomics-venv/bin/python resample_ct_linear.py
~/pet-ct-radiomics-venv/bin/python inspect_images.py
~/pet-ct-radiomics-venv/bin/python compare_pet_features.py
~/pet-ct-radiomics-venv/bin/python plot_feature_sensitivity.py
~/pet-ct-radiomics-venv/bin/python compare_ct_features.py
~/pet-ct-radiomics-venv/bin/python plot_ct_sensitivity.py
```

On my laptop, the analysis can also be run from PowerShell:

```powershell
wsl /home/footuser/pet-ct-radiomics-venv/bin/python ./inspect_images.py
```

Other users need to replace the environment path with their own. Figures are saved as PNG files without opening plot windows.

`check_dicoms.py` and `check_nifti.py` were used during recovery and conversion checks. The current main analysis is `inspect_images.py`. `analyse_defaced.py`, if present, is a duplicate from the update and is not required by the workflow.

## Current output files

All files below are inside `results_defaced`.

| File | Contents |
|---|---|
| `analysis_notes.txt` | Input files, PET and CT region selections, and processing notes |
| `pet_mask_statistics.csv` | Pooled PET statistics for Regions 1, 3 and 5 |
| `pet_region_statistics.csv` | PET statistics for Regions 1, 3 and 5 |
| `ct_feature_sensitivity_linear.csv` | Current linear CT mask comparison for Regions 1 and 3 |
| `pet_feature_sensitivity.csv` | Four PET measurements and percentage changes for Regions 1, 3 and 5 |
| `pet_feature_sensitivity.png` | PET measurement comparison chart |
| `ct_region_statistics_linear.csv` | Current linear CT statistics for Regions 1 and 3 |
| `ct_feature_sensitivity_linear.png` | CT measurement comparison chart |
| `region5_mask_sensitivity.csv` | Region 5 erosion and dilation experiment |
| `selected_regions_mask_sensitivity.csv` | Experiments for Regions 1, 3 and 5 |
| `mask_voxels_per_slice.csv` | Voxel counts for the complete supplied mask |
| `region_locations.csv` | Slice locations for all five supplied regions |
| `ct_mask_slice296.png` | CT slice with the supplied mask outline |
| `ct_mask_all_slices.png` | CT overview retaining all supplied regions |
| `pet_mask_all_slices.png` | PET overview retaining all supplied regions |
| `pet_ct_regions.png` | Diagnostic views of all five regions, with exclusions marked |
| `pet_suv_histogram.png` | Uptake distribution for Regions 1, 3 and 5 |
| `region5_mask_changes.png` | Region 5 mask outlines on slice 298 |

Earlier files at the repository root belong to the previously prepared NIfTI analysis. They are not outputs of the current workflow. Figures in this README link to `results_defaced`.

## Limitations

- One scan from one patient is included. Regions from the same scan are not independent patient samples.
- PET excludes Regions 2 and 4. CT also excludes Region 5 because a sharp cut crosses its mask. The remaining CT regions are retained provisionally.
- The local SUV conversion has not been independently validated, and absolute values differ from the earlier release.
- Mask conversion follows the dataset authors' orientation procedure. A full check of DICOM segmentation frame geometry is still needed before extending the converter to other studies.
- Expanded PET masks passed a basic zero-value and overlap screening. This is not a full assessment of defacing or CT coverage.
- The NIfTI spatial-unit metadata needs to be made consistent with the source geometry before physical measurements are reported.
- Current measurements are basic intensity statistics. Texture features and broader robustness tests are still needed. The CT interpolation comparison is a small initial preprocessing experiment.
- No clinical prediction model has been built.

## Next steps

- Validate the SUV reference-time calculation and segmentation geometry.
- Complete the CT image-content and coverage review for the retained masks.
- Make spatial-unit metadata consistent and document the source of the units.
- Simplify the remaining scripts and archive superseded outputs. The main script now uses the current CT exclusions and linear interpolation.
- Extract additional radiomic features using recorded settings.
- Extend the analysis to more patients and compare preprocessing choices.
