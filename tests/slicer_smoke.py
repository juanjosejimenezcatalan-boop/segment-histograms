"""Run in the Slicer application with --additional-module-paths and --python-script."""
import csv
import os
from pathlib import Path
import tempfile
import traceback

import numpy as np
import qt
import slicer


def run():
    module = slicer.modules.segmenthistograms
    assert module is not None, "Slicer did not discover SegmentHistograms.py."
    representation = module.widgetRepresentation()
    w = representation.self()
    # Use the same buttons and controls as the interactive demo.
    w.demoButton.click()
    slicer.app.processEvents()
    assert w.result is not None, w.statusLabel.text
    np.testing.assert_array_equal(w.result.edges, [100, 150, 200])
    np.testing.assert_array_equal(w.result.counts["A"], [4, 4])
    np.testing.assert_array_equal(w.result.counts["B"], [1, 3])
    np.testing.assert_array_equal(w.result.percentages("A"), [50, 50])
    np.testing.assert_array_equal(w.result.percentages("B"), [25, 75])
    assert list(w.chart.traces) == ["A", "B"]
    assert w.chart.percent
    np.testing.assert_array_equal(w.chart.traces["B"], [25, 75])
    assert w.exportButton.enabled
    preview = os.environ.get("SLICER_HISTOGRAM_SCREENSHOT")
    if preview:
        representation.resize(870, 690)
        representation.show()
        slicer.app.processEvents()
        assert w.chart.widget.pixmap.save(preview), "Could not capture preview."
    w.mode.setCurrentIndex(0)
    assert not w.chart.percent
    np.testing.assert_array_equal(w.chart.traces["B"], [1, 3])
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "demo.csv"
        w.export_to(path)
        with path.open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        assert len(rows) == 4 and rows[-1]["percent"] == "75.0"

    w.segments.item(1).setCheckState(qt.Qt.Unchecked)
    assert not w.exportButton.enabled
    w.computeButton.click()
    assert list(w.result.counts) == ["A"]
    assert list(w.chart.traces) == ["A"]

    volume = w.volumeSelector.currentNode()
    # Edits to the selected volume or mask invalidate both plot and CSV.
    updated = slicer.util.arrayFromVolume(volume)
    updated[0, 0, 0] = 87
    slicer.util.arrayFromVolumeModified(volume)
    assert w.result is None and not w.exportButton.enabled and not w.chart.traces
    assert "Inputs changed" in w.statusLabel.text
    w.computeButton.click()
    assert w.result is not None, w.statusLabel.text
    np.testing.assert_array_equal(w.result.edges[[0, -1]], [87, 200])
    assert "A: 8 voxels" in w.chart.widget.accessibleDescription
    seg = w.segmentationSelector.currentNode()
    aid = seg.GetSegmentation().GetSegmentIdBySegmentName("A")
    mask = slicer.util.arrayFromSegmentBinaryLabelmap(seg, aid, volume)
    mask[0, 0, 0] = 0
    slicer.util.updateSegmentBinaryLabelmapFromArray(mask, seg, aid, volume)
    assert w.result is None and not w.exportButton.enabled and not w.chart.traces
    assert "Inputs changed" in w.statusLabel.text
    w.computeButton.click()
    assert w.result.counts["A"].sum() == 7
    transform = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLLinearTransformNode")
    volume.SetAndObserveTransformNodeID(transform.GetID())
    assert w.result is None and not w.exportButton.enabled
    w.computeButton.click()
    assert w.result is None and "parent transforms" in w.statusLabel.text
    volume.SetAndObserveTransformNodeID(None)
    slicer.mrmlScene.RemoveNode(transform)

    seg = w.segmentationSelector.currentNode()
    empty_id = seg.GetSegmentation().AddEmptySegment("", "Empty")
    assert w.segments.count == 3
    try:
        w.logic.calculate(volume, seg, [empty_id], 2)
    except ValueError as err:
        assert "empty segment" in str(err), str(err)
    else:
        raise AssertionError("An empty segment was accepted.")

    seg.GetSegmentation().RemoveSegment(empty_id)
    assert w.segments.count == 2

    # Identical shapes do not imply alignment: the mask uses a grid shifted
    # one voxel along I. The selected volume value must be 22, not 11.
    data = np.tile(np.array([11, 22, 33, 44], dtype=np.int16), (2, 2, 1))
    target = slicer.util.addVolumeFromArray(data, name="Alignment test target")
    ref = slicer.util.addVolumeFromArray(data, name="Shifted geometry reference")
    ref.SetOrigin(1, 0, 0)
    shifted = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLSegmentationNode")
    shifted.SetReferenceImageGeometryParameterFromVolumeNode(ref)
    sid = shifted.GetSegmentation().AddEmptySegment("", "Shifted")
    mask = np.zeros_like(data, dtype=np.uint8)
    mask[0, 0, 0] = 1
    slicer.util.updateSegmentBinaryLabelmapFromArray(mask, shifted, sid, ref)
    result = w.logic.calculate(target, shifted, [sid], 2)
    assert result.counts["Shifted"].sum() == 1
    assert np.mean(result.edges) == 22, result.edges

    slicer.mrmlScene.Clear(0)
    w.demoButton.click()
    assert w.result is not None, w.statusLabel.text
    assert list(w.chart.traces) == ["A", "B"]
    print("SLICER SMOKE PASS: discovery, Qt controls, MRML edit invalidation and geometry, chart modes, CSV, empty / transform validation, scene reset", flush=True)


try:
    run()
except Exception:
    traceback.print_exc()
    slicer.util.exit(1)
else:
    slicer.util.exit(0)
