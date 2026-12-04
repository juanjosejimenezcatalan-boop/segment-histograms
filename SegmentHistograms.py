"""Show comparable intensity histograms for segments in 3D Slicer."""
import logging
from pathlib import Path

import numpy as np
import vtk
import qt
import slicer
from slicer.ScriptedLoadableModule import (
    ScriptedLoadableModule, ScriptedLoadableModuleLogic, ScriptedLoadableModuleWidget,
)

from SegmentHistogramsLib.chart import HistogramChart
from SegmentHistogramsLib.chest_demo import LUNG_NAMES, load_chest_demo
from SegmentHistogramsLib.core import compute, synthetic_case


class SegmentHistograms(ScriptedLoadableModule):
    def __init__(self, parent):
        super().__init__(parent)
        parent.title = "Segment Histograms"
        parent.categories = ["Quantification"]
        parent.contributors = ["Juan José Jiménez Catalán"]
        parent.helpText = (
            "Compare intensity distributions over one or more segments in a scalar volume. "
            "For research and portfolio demonstrations, not clinical use."
        )


class SegmentHistogramsLogic(ScriptedLoadableModuleLogic):
    def calculate(self, volume, segmentation, segment_ids, bins=32):
        if not volume or not segmentation or not segment_ids:
            raise ValueError("Select an intensity volume, a segmentation and at least one segment.")
        if volume.IsA("vtkMRMLLabelMapVolumeNode") or not volume.GetImageData():
            raise ValueError("Select a scalar intensity volume, not a label map or empty volume.")
        if volume.GetParentTransformNode() or segmentation.GetParentTransformNode():
            raise ValueError(
                "Volumes and segmentations with parent transforms are not supported. "
                "Harden the transforms on copies before comparing."
            )
        data = slicer.util.arrayFromVolume(volume)
        masks = {}
        segment_set = segmentation.GetSegmentation()
        for segment_id in segment_ids:
            segment = segment_set.GetSegment(segment_id)
            if not segment:
                raise ValueError("A selected segment no longer exists.")
            name = segment.GetName() or segment_id
            base = name
            n = 2
            while name in masks:
                name = f"{base} ({n})"
                n += 1
            try:
                masks[name] = slicer.util.arrayFromSegmentBinaryLabelmap(
                    segmentation, segment_id, volume
                )
            except RuntimeError as err:
                raise ValueError(f"{name}: could not convert the mask to the volume grid.") from err
        return compute(data, masks, bins=bins)

    @staticmethod
    def add_demo():
        data, masks = synthetic_case()
        volume = slicer.util.addVolumeFromArray(data.astype(np.int16), name="Synthetic intensities")
        segmentation = slicer.mrmlScene.AddNewNodeByClass(
            "vtkMRMLSegmentationNode", "Synthetic regions"
        )
        segmentation.SetReferenceImageGeometryParameterFromVolumeNode(volume)
        for (name, mask), color in zip(masks.items(), [(0.15, 0.42, 0.80), (0.85, 0.28, 0.17)]):
            segment_id = segmentation.GetSegmentation().AddEmptySegment("", name, color)
            slicer.util.updateSegmentBinaryLabelmapFromArray(
                mask.astype(np.uint8), segmentation, segment_id, volume
            )
        segmentation.CreateDefaultDisplayNodes()
        return volume, segmentation


class SegmentHistogramsWidget(ScriptedLoadableModuleWidget):
    def setup(self):
        super().setup()
        self.logic = SegmentHistogramsLogic()
        self.result = None
        self.input_stale = False
        self.input_observers = {}
        self.observed_segmentation = None
        self.segment_observers = []

        self.volumeSelector = self.selector("vtkMRMLScalarVolumeNode")
        self.segmentationSelector = self.selector("vtkMRMLSegmentationNode")
        self.segments = qt.QListWidget()
        self.segments.setMaximumHeight(165)
        self.bins = qt.QSpinBox()
        self.bins.setRange(1, 1024)
        self.bins.setValue(32)
        self.mode = qt.QComboBox()
        self.mode.addItems(["Voxel count", "Percent of segment"])
        options = qt.QFormLayout()
        options.addRow("Intensity volume", self.volumeSelector)
        options.addRow("Segmentation", self.segmentationSelector)
        options.addRow("Segments to compare", self.segments)
        options.addRow("Shared bins", self.bins)
        options.addRow("Vertical axis", self.mode)
        self.layout.addLayout(options)

        buttons = qt.QHBoxLayout()
        self.computeButton = qt.QPushButton("Generate histograms")
        self.exportButton = qt.QPushButton("Export CSV")
        self.demoButton = qt.QPushButton("Load synthetic demo")
        self.chestButton = qt.QPushButton("Load public chest CT")
        self.chestButton.setToolTip("Download about 106 MiB of public CT data and lung masks from GitHub.")
        for button in (self.computeButton, self.exportButton):
            buttons.addWidget(button)
        self.layout.addLayout(buttons)
        demos = qt.QHBoxLayout()
        demos.addWidget(self.demoButton)
        demos.addWidget(self.chestButton)
        self.layout.addLayout(demos)
        self.loading_chest = False
        self.chest_volume = None
        self.chest_segmentation = None
        self.statusLabel = qt.QLabel("Choose a volume and one or more segments.")
        self.statusLabel.setWordWrap(True)
        self.layout.addWidget(self.statusLabel)

        self.chart = HistogramChart()
        self.layout.addWidget(self.chart.widget, 1)

        self.volumeSelector.connect("currentNodeChanged(vtkMRMLNode*)", self.observe_volume)
        self.segmentationSelector.connect("currentNodeChanged(vtkMRMLNode*)", self.observe_segments)
        self.segments.connect("itemChanged(QListWidgetItem*)", self.invalidate)
        self.bins.connect("valueChanged(int)", self.invalidate)
        self.mode.connect("currentIndexChanged(int)", self.redraw)
        self.computeButton.connect("clicked()", self.generate)
        self.exportButton.connect("clicked()", self.choose_export)
        self.demoButton.connect("clicked()", self.load_demo)
        self.chestButton.connect("clicked()", self.load_chest)
        self.observe_volume(self.volumeSelector.currentNode())
        self.observe_segments(self.segmentationSelector.currentNode())

    @staticmethod
    def selector(node_type):
        widget = slicer.qMRMLNodeComboBox()
        widget.nodeTypes = [node_type]
        widget.addEnabled = False
        widget.removeEnabled = False
        widget.noneEnabled = True
        widget.selectNodeUponCreation = False
        widget.setMRMLScene(slicer.mrmlScene)
        return widget

    def observe_input(self, key, node, events):
        current = self.input_observers.pop(key, None)
        if current:
            old_node, tags = current
            for tag in tags:
                old_node.RemoveObserver(tag)
        if node is not None:
            self.input_observers[key] = (
                node, [node.AddObserver(event, self.input_changed) for event in events]
            )

    def observe_volume(self, node):
        self.observe_input("volume", node, (
            vtk.vtkCommand.ModifiedEvent,
            slicer.vtkMRMLVolumeNode.ImageDataModifiedEvent,
            slicer.vtkMRMLTransformableNode.TransformModifiedEvent,
        ))
        self.invalidate()

    def input_changed(self, *_):
        self.invalidate()

    def observe_segments(self, node):
        self.observe_input("segmentation", node, (
            vtk.vtkCommand.ModifiedEvent,
            slicer.vtkMRMLTransformableNode.TransformModifiedEvent,
        ))
        if self.observed_segmentation is not None:
            for tag in self.segment_observers:
                self.observed_segmentation.RemoveObserver(tag)
        self.observed_segmentation = node.GetSegmentation() if node else None
        self.segment_observers = []
        if self.observed_segmentation is not None:
            self.segment_observers = [
                self.observed_segmentation.AddObserver(event, self.refresh_segments)
                for event in (slicer.vtkSegmentation.SegmentAdded,
                              slicer.vtkSegmentation.SegmentRemoved,
                              slicer.vtkSegmentation.SegmentModified,
                              slicer.vtkSegmentation.SourceRepresentationModified)
            ]
        self.refresh_segments()

    def refresh_segments(self, *_):
        node = self.segmentationSelector.currentNode()
        old = set(self.checked_ids())
        was_empty = self.segments.count == 0
        self.segments.blockSignals(True)
        self.segments.clear()
        if node:
            segmentation = node.GetSegmentation()
            for index in range(segmentation.GetNumberOfSegments()):
                sid = segmentation.GetNthSegmentID(index)
                item = qt.QListWidgetItem(segmentation.GetSegment(sid).GetName())
                item.setData(qt.Qt.UserRole, sid)
                item.setToolTip(item.text())
                item.setFlags(item.flags() | qt.Qt.ItemIsUserCheckable)
                item.setCheckState(qt.Qt.Checked if sid in old or (was_empty and index == 0)
                                   else qt.Qt.Unchecked)
                self.segments.addItem(item)
        self.segments.blockSignals(False)
        self.invalidate()

    def checked_ids(self):
        return [
            self.segments.item(i).data(qt.Qt.UserRole) for i in range(self.segments.count)
            if self.segments.item(i).checkState() == qt.Qt.Checked
        ]

    def invalidate(self, *_):
        self.input_stale = self.input_stale or self.result is not None
        self.result = None
        self.chart.update()
        self.exportButton.enabled = False
        self.computeButton.enabled = bool(
            self.volumeSelector.currentNode() and self.segmentationSelector.currentNode()
            and self.checked_ids()
        )
        self.statusLabel.text = (
            ("Inputs changed. Generate histograms again." if self.input_stale else "Ready to generate.")
            if self.computeButton.enabled
            else "Choose a volume, a segmentation and one or more segments."
        )

    def generate(self):
        self.invalidate()
        self.input_stale = False
        try:
            self.result = self.logic.calculate(
                self.volumeSelector.currentNode(), self.segmentationSelector.currentNode(),
                self.checked_ids(), self.bins.value,
            )
            self.redraw()
            self.exportButton.enabled = True
            self.statusLabel.text = " · ".join(
                f"{label}: {counts.sum():,} voxels" for label, counts in self.result.counts.items()
            )
        except (ValueError, RuntimeError) as err:
            self.result = None
            self.chart.update()
            self.statusLabel.text = str(err)
        except Exception:
            self.result = None
            self.chart.update()
            self.statusLabel.text = "Histogram generation failed. See the Slicer Error Log."
            logging.exception("Could not generate segment histograms")

    def redraw(self, *_):
        volume = self.volumeSelector.currentNode()
        unit = "HU" if self.chest_volume and volume == self.chest_volume else None
        self.chart.update(self.result, self.mode.currentIndex == 1, unit)

    def choose_export(self):
        if self.result is None:
            return
        path = qt.QFileDialog.getSaveFileName(
            slicer.util.mainWindow(), "Export segment histograms",
            "segment-histograms.csv", "CSV files (*.csv)",
        )
        if path:
            try:
                self.export_to(path)
                self.statusLabel.text = "Saved " + Path(path).name
            except (OSError, ValueError) as err:
                self.statusLabel.text = "Could not save CSV: " + str(err)

    def export_to(self, path):
        if self.result is None:
            raise ValueError("Generate histograms first.")
        self.result.write_csv(path)

    def select_demo(self, volume, segmentation, bins, allowed_names=None):
        self.volumeSelector.setCurrentNode(volume)
        self.segmentationSelector.setCurrentNode(segmentation)
        for i in range(self.segments.count):
            item = self.segments.item(i)
            selected = allowed_names is None or item.text() in allowed_names
            item.setCheckState(qt.Qt.Checked if selected else qt.Qt.Unchecked)
        self.bins.setValue(bins)
        self.mode.setCurrentIndex(1)
        self.generate()

    def load_demo(self):
        volume, segmentation = self.logic.add_demo()
        self.select_demo(volume, segmentation, 2)

    def update_download_status(self, message, *_):
        # The sample-data helper may emit simple HTML; keep GUI text plain.
        doc = qt.QTextDocument()
        doc.setHtml(str(message))
        self.statusLabel.text = doc.toPlainText().strip()
        slicer.app.processEvents(qt.QEventLoop.ExcludeUserInputEvents)

    def load_chest(self):
        if self.loading_chest:
            return
        self.loading_chest = True
        self.chestButton.enabled = False
        self.demoButton.enabled = False
        self.statusLabel.text = "Loading public chest CT and masks (about 106 MiB on first use)…"
        slicer.app.processEvents(qt.QEventLoop.ExcludeUserInputEvents)
        try:
            if (not self.chest_volume or self.chest_volume.GetScene() != slicer.mrmlScene
                    or not self.chest_segmentation
                    or self.chest_segmentation.GetScene() != slicer.mrmlScene):
                self.chest_volume, self.chest_segmentation = load_chest_demo(
                    self.update_download_status
                )
            allowed = set(LUNG_NAMES)
            segmentation = self.chest_segmentation
            display = segmentation.GetDisplayNode()
            for index in range(segmentation.GetSegmentation().GetNumberOfSegments()):
                sid = segmentation.GetSegmentation().GetNthSegmentID(index)
                segment = segmentation.GetSegmentation().GetSegment(sid)
                if display:
                    display.SetSegmentVisibility(sid, segment.GetName() in allowed)
            if slicer.app.layoutManager():
                slicer.util.setSliceViewerLayers(background=self.chest_volume)
                slicer.util.resetSliceViews()
            self.select_demo(self.chest_volume, segmentation, 48, allowed)
        except Exception as err:
            logging.exception("Could not load the public chest CT demo")
            self.statusLabel.text = (
                f"Could not load public chest CT: {err} "
                "Check your connection or use Add Data to open the two sample files."
            )
        finally:
            self.loading_chest = False
            self.chestButton.enabled = True
            self.demoButton.enabled = True

    def cleanup(self):
        for key in list(getattr(self, "input_observers", {})):
            self.observe_input(key, None, ())
        if getattr(self, "observed_segmentation", None) is not None:
            for tag in self.segment_observers:
                self.observed_segmentation.RemoveObserver(tag)
