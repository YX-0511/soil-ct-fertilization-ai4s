# Input schema for measured CT data

## Manifest

Use UTF-8 CSV with one row per physical scan or segmented aggregate:

| column | required | rule |
|---|---|---|
| `sample_id` | yes | unique identifier |
| `site` | yes | field experiment/site code |
| `treatment` | yes | fertilization code, e.g. CK/NPK/NPKM |
| `replicate` | yes | plot/aggregate replicate identifier, not voxel index |
| `file_path` | yes | path relative to the manifest or absolute `.npy`/`.npz` file |
| `spacing_um` | yes | positive isotropic voxel spacing in micrometres |
| `segmentation_method` | recommended | Otsu, watershed, manual, ML model, etc. |
| `threshold` | recommended | numeric threshold or model version |
| `roi_note` | recommended | crop box or rule used before metric extraction |
| `provenance` | yes | `measured`, `published`, `digitised`, or `synthetic` |

`.npy` must be a 3-D boolean or 0/1 array. `.npz` must contain a key named `pore`; `spacing_um` may be scalar inside the archive but the manifest value takes precedence. Non-binary arrays are rejected so that threshold drift is explicit.

## Preprocessing record

Keep raw grayscale reconstruction, binary mask, and preprocessing record together. For Otsu or another automatic threshold, record the method, software/version, ROI coordinates, denoising filter, and boundary policy. Do not crop tighter after seeing the treatment result. The cube/cylinder boundary defines “surface-connected”; changing boundary policy changes the metric and must be treated as a sensitivity analysis.

## Experimental unit

Metrics are computed per 3-D sample. Average technical replicates within the physical plot/aggregate before inferential statistics. Voxels and individual pores are not independent experimental replicates.
