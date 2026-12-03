"""Integration test for the public teaching dataset, with optional verified cache."""
import os
from pathlib import Path
import tempfile
import traceback

import numpy as np
import slicer


def run():
    if os.environ.get("SLICER_PUBLIC_CT_CACHE"):
        slicer.mrmlScene.GetCacheManager().SetRemoteCacheDirectory(
            os.environ["SLICER_PUBLIC_CT_CACHE"]
        )
    widget = slicer.modules.segmenthistograms.widgetRepresentation().self()
    widget.chestButton.click()
    assert widget.result is not None, widget.statusLabel.text
    result = widget.result
    assert tuple(result.counts) == ("right lung", "left lung"), tuple(result.counts)
    assert widget.bins.value == 48 and widget.chart.unit == "HU"
    v = slicer.util.arrayFromVolume(widget.chest_volume)
    assert v.shape == (361, 490, 490), v.shape
    print("CT shape:", v.shape, "bin range:", result.edges[[0, -1]].tolist(), flush=True)
    for name in result.counts:
        seg = widget.chest_segmentation
        sid = seg.GetSegmentation().GetSegmentIdBySegmentName(name)
        a = slicer.util.arrayFromSegmentBinaryLabelmap(seg, sid, widget.chest_volume)
        inside = v[a != 0]
        np.testing.assert_array_equal(result.counts[name], np.histogram(inside, result.edges)[0])
        np.testing.assert_allclose(result.percentages(name).sum(), 100.0)
        print(name, "voxels:", inside.size, "median HU:", round(float(np.median(inside)), 1), flush=True)
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "lung_histograms.csv"
        widget.export_to(path)
        assert len(path.read_text().splitlines()) == 97
    output = os.environ.get("SLICER_PUBLIC_CT_ARTIFACTS")
    if output:
        p = Path(output)
        assert widget.chart.widget.pixmap.save(str(p / "Public-chest-CT-histograms.png"))
        widget.export_to(p / "Public-chest-CT-histograms.csv")
    print("PUBLIC CHEST CT PASS: load, matching masks, two nonempty distributions and CSV", flush=True)


try:
    run()
except Exception:
    traceback.print_exc()
    slicer.util.exit(1)
else:
    slicer.util.exit(0)
