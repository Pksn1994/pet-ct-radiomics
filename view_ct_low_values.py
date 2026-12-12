from pathlib import Path

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import nibabel as nib
import numpy as np
from scipy import ndimage


project_dir = Path(__file__).parent
files = list(
    (project_dir / "nifti_defaced")
    .rglob("CTres_linear.nii.gz")
)

if len(files) != 1:
    raise ValueError("Expected one linear-resampled CT.")

study_dir = files[0].parent
ct = nib.load(files[0]).get_fdata(dtype=np.float32)
mask = nib.load(study_dir / "SEG.nii.gz").get_fdata() == 1

labels, count = ndimage.label(
    mask,
    structure=ndimage.generate_binary_structure(3, 3),
)

if count != 5:
    raise ValueError("Expected five regions.")

region = labels == 5
low = region & np.isclose(ct, -1024, rtol=0, atol=0.01)

slice_counts = low.sum(axis=(0, 1))

if not low.any():
    raise ValueError("No Region 5 voxels near -1024 were found.")

z = int(np.argmax(slice_counts))
box = ndimage.find_objects(region.astype(np.uint8))[0]

margin = 25
x0 = max(0, box[0].start - margin)
x1 = min(ct.shape[0], box[0].stop + margin)
y0 = max(0, box[1].start - margin)
y1 = min(ct.shape[1], box[1].stop + margin)

crop = ct[x0:x1, y0:y1, z]
outline = region[x0:x1, y0:y1, z]
marked = low[x0:x1, y0:y1, z]

fig, axes = plt.subplots(1, 2, figsize=(11, 5))

for ax, title in zip(
    axes,
    ["CT with Region 5 outline", "Yellow: masked values near -1024"],
):
    ax.imshow(
        crop.T,
        cmap="gray",
        origin="lower",
        vmin=-1000,
        vmax=300,
        interpolation="nearest",
    )
    ax.contour(
        outline.T,
        levels=[0.5],
        colors="red",
        linewidths=1,
    )
    ax.set_title(title)
    ax.axis("off")

x, y = np.where(marked)
axes[1].scatter(x, y, color="yellow", marker="s", s=12)

fig.suptitle(f"Region 5: low CT values | slice {z}")
fig.tight_layout()

output_dir = project_dir / "conversion_checks"
output_dir.mkdir(exist_ok=True)
output = output_dir / "region5_low_ct.png"

fig.savefig(output, dpi=180)
plt.close(fig)

print("Region 5 voxels near -1024:", int(low.sum()))
print("Displayed slice:", z)
print("Marked voxels on this slice:", int(slice_counts[z]))
print("Saved:", output)