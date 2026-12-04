# Segment Histograms for 3D Slicer

Project author: **Juan José Jiménez Catalán**.

Compare voxel-intensity distributions inside one or more segmentation masks without leaving 3D Slicer. The module plots all selected regions using the same intensity bins. You can compare voxel counts or percentages and export both to CSV.

[Watch the 68-second demo](docs/Segment-Histograms-demo-EN.mp4) · [Installation and method guide (PDF)](docs/Segment-Histograms-Documentation-EN.pdf)

![Overlaid intensity histograms for two lung masks on public chest CT](docs/images/public-chest-histograms.png)

## Why it exists

Getting a histogram from a segmented region is straightforward in Python; repeating it across several regions, keeping the bins consistent, and exporting numbers for inspection is harder to do by hand. This portfolio project puts that workflow behind a single panel. It is an exploratory tool, **not validated for clinical use**.

## Start here

1. Download or clone the full source folder. Keep `SegmentHistograms.py` next to `SegmentHistogramsLib/`.
2. Open 3D Slicer. Drag `SegmentHistograms.py` into the application and choose **Add Python scripted modules to the application**. Alternatively, add the source folder under **Application Settings → Modules → Additional module paths** and restart; on macOS, look under the application or Edit menu, depending on the Slicer build.
3. Open **Quantification → Segment Histograms**. No additional Python packages are needed inside Slicer. To update a previous local version, quit Slicer and replace that source folder, or remove its old module path before adding the new one.

This is a local scripted module, not an Extensions Manager package. See [the Slicer guide to loading scripted modules](https://slicer.readthedocs.io/en/latest/developer_guide/extensions.html).

## Reproduce the demos

| Case | What it demonstrates | How to start |
| --- | --- | --- |
| Synthetic volumes | Exact checks: A gives 4+4 voxels (50% / 50%); B gives 1+3 (25% / 75%). | Click **Load synthetic demo**. |
| Public chest CT | Real, continuous intensity distributions for the published right- and left-lung masks. | Click **Load public chest CT**. First download: about 106 MiB. |

The CT and its masks come from the [SlicerLungCTAnalyzer sample-data release](https://github.com/Slicer/SlicerLungCTAnalyzer/releases/tag/SampleData). They are fetched directly from that project and checked against pinned SHA-256 values. No source scans, masks, patient records or employer files are bundled. If auto-download is unavailable, download `LungCTAnalyzerChestCT.nrrd` and `LungCTAnalyzerMaskSegmentation.seg.nrrd` from the linked release and open both via **Add Data** in Slicer.

To run your own comparison, select a scalar intensity volume, a segmentation and the regions to compare. Set the number of bins, click **Generate histograms**, switch the vertical axis as needed, and click **Export CSV**. Editing the input volume or segmentation clears that result and disables export until you regenerate it. Limits and CSV semantics are in [Usage and verification](docs/usage-and-verification.md).

## Validation

- **Linux:** checked using the 3D Slicer 5.12.4 application, including module loading, synthetic data, public CT, mask alignment and CSV export.
- **macOS:** the public chest CT demo for v0.3.0 was confirmed by a hands-on test on the author’s Mac. Windows has not been tested.
- Standalone Python tests use NumPy (install with `python -m pip install -r requirements-dev.txt`): `python -m unittest discover -s tests -p 'test_*.py' -v`. The app-level test commands and expected results are in [Usage and verification](docs/usage-and-verification.md).

Built on 3D Slicer's [public histogram recipe](https://github.com/Slicer/Slicer/blob/main/Docs/developer_guide/script_repository/segmentations.md#get-histogram-of-a-segmented-region) and public APIs. The application-specific UI and testing in this repository implement the project workflow; the sample-data providers retain their own attribution and terms.

## License

Original source code: [MIT](LICENSE). See [third-party notices](NOTICE.md) for Slicer and the sample data.
