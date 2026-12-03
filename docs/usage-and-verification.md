# Usage and verification

## Inputs and comparison

- Choose a scalar intensity volume (not a label map) and an existing segmentation from the same scene.
- Tick at least one segment. Choose shared bins and click **Generate histograms**. The module asks Slicer to convert every selected segment to the volume's physical voxel grid, not just match the array shape.
- Switch between **Voxel count** and **Percent of segment**. The latter divides each bin by that segment's voxel count, so differently sized regions can be compared on the same axis. Segments with partial overlap are measured only inside the reference volume.
- Editing the volume, masks or transforms invalidates the displayed result and disables export until you generate again. For unsupported geometry, empty masks and nonfinite intensities, resolve the warning before interpreting a chart. The module rejects parent transforms. Work on copies if you need to harden those transforms in Slicer.

## CSV

| Column | Meaning |
| --- | --- |
| `segment` | Segment label; duplicates are disambiguated. |
| `bin_lower`, `bin_upper` | Identical bin boundaries for every selected segment. |
| `count` | Number of masked voxels in the interval. |
| `percent` | Percentage of that segment's voxels in that interval. |

Intervals include the lower edge but exclude the upper edge, except for the final interval, which includes it. Bins span the combined intensity range of the selected masks. CSV exports both measures, regardless of the scale currently displayed.

## Verification

Run the following from the repository root. Replace `Slicer` with your local launcher path.

```sh
python -m unittest discover -s tests -p 'test_*.py' -v
Slicer --no-splash --additional-module-paths "$PWD" --python-script "$PWD/tests/slicer_smoke.py"
Slicer --no-splash --additional-module-paths "$PWD" --python-script "$PWD/tests/slicer_public_ct.py"
```

The smoke test checks the synthetic case, both axes, CSV output, transform warnings, invalidation after volume and mask edits, scene reset and a mask shifted one physical voxel relative to the reference volume. Equal shape is not proof of alignment. The CT integration test verifies checksum-backed sample loading, matches the calculated bins against masked voxel intensities, checks percentages add to 100 and expects 96 data rows (two segments × 48 bins). Expected dataset counts: **8,069,928** right lung and **7,544,326** left lung.

For an offline integration run, set `SLICER_PUBLIC_CT_CACHE` to a directory with the two original NRRD assets. The module verifies them before use. To reduce reliance on GitHub in a live demo, open the public CT case once ahead of time. The synthetic demo works without downloading any data.

## Boundaries

Intensity depends on image type, calibration and acquisition. HU labels are used for the known chest CT demo; the generic module does not claim that arbitrary inputs use HU. This project does not compare different studies, classify tissue or provide diagnostic interpretation.
