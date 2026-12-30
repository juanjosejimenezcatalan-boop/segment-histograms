# Comparing segmented regions in 3D Slicer

[Back to the module](../README.md) · [Watch the demo](Segment-Histograms-demo-EN.mp4)

## The user decision

An imaging researcher has two lung masks on one CT scan. A taller peak could mean that one lung contains more voxels overall, or that a larger fraction of its voxels falls in that intensity range. How can the researcher tell which explanation fits and inspect the underlying numbers?

A script can answer both questions. Repeating the analysis across masks requires keeping the intensity intervals consistent, checking spatial alignment and tracking which mask version produced each result. The product hypothesis is that bringing these checks into Slicer makes the comparison easier to interpret. Usability remains unmeasured.

## Scope and workflow

Start with one scalar volume and existing segments. Select the regions, choose the number of bins and click **Generate histograms**. Use **Voxel count** to compare absolute numbers and **Percent of segment** to compare proportions. **Export CSV** saves both measures with the interval boundaries for each segment.

The first priority is a comparison that can be checked within one scan. Comparing studies would also require addressing acquisition and calibration differences. The module does not classify tissue or support diagnostic decisions.

## Design decisions and trade-offs

| Alternative | Selected approach | Trade-off |
| --- | --- | --- |
| Fit bins separately to each region | Use one range across all selected masks so each interval means the same thing on every curve. | An extreme value can compress detail. Adding a region can change the boundaries. |
| Show percentages alone | Keep counts available and export both measures together. | Users still need to understand which denominator answers their question. |
| Accept masks with matching array dimensions | Map masks to the volume’s physical grid and reject parent transforms. | Some inputs need preparation. Only the overlapping portion contributes to the result. |
| Keep the previous chart after edits | Clear the result and disable export until regeneration. | One extra step prevents exporting a comparison from outdated masks. |

## Acceptance criteria and evidence

The [synthetic demo](../tests/slicer_smoke.py) makes the comparison small enough to check by hand. Both regions use the same edges of 100, 150 and 200.

| Region | Lower bin | Upper bin | Upper bin as a share of the region |
| --- | ---: | ---: | ---: |
| A | 4 | 4 | 4 / 8 = 50% |
| B | 1 | 3 | 3 / 4 = 75% |

Switching axes must reverse which region leads in the upper bin. Editing the volume or mask must disable export. A mask offset by one voxel must sample intensity 22 in the shifted test fixture.

The [four Python tests](../tests/test_core.py) passed locally. They cover masked counts, constant intensities, invalid inputs and CSV output.

Both integration tests passed in 3D Slicer 5.12.4 on macOS (exit code 0). The synthetic test exercised the module controls and confirmed the expected counts, percentages, edit handling and spatial alignment described above.

The [public CT test](../tests/slicer_public_ct.py) loaded the checksum-verified sample from cache. Both distributions matched NumPy histograms of the masked voxels using the module’s bin edges. A separate check of the exported CSV confirmed 96 data rows, 48 identical intervals per lung spanning −1,024 to 1,507 HU, and percentages totaling 100% per lung within rounding tolerance.

| Public sample mask | Voxels counted in CSV | Median intensity measured from masked voxels |
| --- | ---: | ---: |
| Right lung | 8,069,928 | −824 HU |
| Left lung | 7,544,326 | −905 HU |

These checks verify the calculations for the supplied masks. They cannot establish anatomical accuracy or clinical utility.

To reproduce the run, follow the [verification guide](usage-and-verification.md) and add `--ignore-slicerrc` to each Slicer command. Run the scripts separately. Set `SLICER_PUBLIC_CT_ARTIFACTS` to an existing output directory to retain the CSV and chart. Slicer reported settings write errors at startup and a segmentation hierarchy warning during the synthetic test. Neither prevented the tests from passing. Settings persistence was outside the test scope.

## What to test next

First, ask imaging researchers to answer both upper-bin questions without prompting, then edit a mask and export an updated comparison. Record correct answers, requests for help and whether the exported values match the revised masks. If users confuse the measures, test showing each region’s voxel total beside its label before expanding to more analysis features.
