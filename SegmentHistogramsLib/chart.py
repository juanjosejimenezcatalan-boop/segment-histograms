"""Small Qt chart for step histograms, without a GPU dependency."""
import math

import numpy as np
import qt


class HistogramChart:
    # Contrast-tested dark strokes on a white chart. Line styles also distinguish traces.
    PALETTE = ("#1c63b5", "#b4412d", "#18724f", "#7942a4",
               "#9a5707", "#256f7c", "#91466d", "#485266")

    def __init__(self):
        # PythonQt wraps QWidget rather than supporting virtual overrides in
        # Python subclasses. A QLabel displaying a painted pixmap works on all
        # Slicer platforms without a custom event handler or OpenGL.
        self.widget = qt.QLabel()
        self.widget.setMinimumHeight(285)
        self.widget.setMinimumWidth(305)
        self.widget.setAlignment(qt.Qt.AlignCenter)
        self.widget.setScaledContents(False)
        self.widget.setSizePolicy(qt.QSizePolicy.Expanding, qt.QSizePolicy.Expanding)
        self.widget.setAccessibleName("Segment intensity distributions")
        self.result = None
        self.percent = False
        self.unit = None
        self.traces = {}
        self.update()

    @staticmethod
    def number(x):
        return f"{x:.4g}" if x else "0"

    def update(self, result=None, percent=False, unit=None):
        self.result = result
        self.percent = percent
        self.unit = unit
        self.traces = {} if result is None else {
            name: result.percentages(name) if percent else counts
            for name, counts in result.counts.items()
        }
        if result is None:
            description = "No histogram. Choose inputs and generate histograms."
        else:
            mode = "Percent of segment" if percent else "Voxel count"
            x_label = "Hounsfield units" if unit == "HU" else "voxel intensity"
            labels = "; ".join(
                f"{name}: {counts.sum():,} voxels" for name, counts in result.counts.items()
            )
            description = (
                f"{mode} by {x_label}; {len(result.edges)-1} shared bins "
                f"from {self.number(result.edges[0])} to {self.number(result.edges[-1])}. {labels}."
            )
        self.widget.setAccessibleDescription(description)
        self.widget.setToolTip(description)
        self.draw()

    def draw(self):
        # Bound width to the content area; graphics stay legible in a narrow module panel.
        width, height = 315, 282
        pix = qt.QPixmap(width, height)
        pix.fill(qt.QColor("#ffffff"))
        painter = qt.QPainter(pix)
        try:
            self.paint(painter, width, height)
        finally:
            painter.end()
        self.widget.setPixmap(pix)

    def paint(self, painter, w, h):
        painter.setRenderHint(qt.QPainter.Antialiasing, True)
        color = qt.QColor
        painter.setPen(color("#202c3b"))
        font = painter.font()
        font.setPixelSize(12)
        painter.setFont(font)
        painter.drawText(qt.QRectF(10, 4, w-20, 23), qt.Qt.AlignCenter,
                         "Segment intensity distributions")
        if not self.traces:
            painter.setPen(color("#626d7a"))
            painter.drawText(qt.QRectF(10, 32, w-20, h-64), qt.Qt.AlignCenter,
                             "Generate histograms to see the plot")
            return

        left, right, top, bottom = 46, w-16, 45, h-83
        edges = self.result.edges
        vmin, vmax = float(edges[0]), float(edges[-1])
        peak = max(float(y.max()) for y in self.traces.values())
        ymax = (min(100, max(4, math.ceil(peak / 4) * 4)) if self.percent
                else max(4, math.ceil(peak / 4) * 4))
        xpix = lambda x: left + (float(x)-vmin)/(vmax-vmin)*(right-left)
        ypix = lambda y: bottom - float(y)/ymax*(bottom-top)
        for value in np.linspace(0, ymax, 5):
            y = ypix(value)
            painter.setPen(color("#e4e9f1"))
            painter.drawLine(qt.QLineF(left, y, right, y))
            painter.setPen(color("#202c3b"))
            painter.drawText(qt.QRectF(2, y-8, left-7, 16),
                             qt.Qt.AlignRight | qt.Qt.AlignVCenter, self.number(value))
        painter.setPen(color("#5e6977"))
        painter.drawLine(qt.QLineF(left, top, left, bottom))
        painter.drawLine(qt.QLineF(left, bottom, right, bottom))
        for value in np.linspace(vmin, vmax, 5):
            x = xpix(value)
            painter.drawLine(qt.QLineF(x, bottom, x, bottom+4))
            painter.drawText(qt.QRectF(x-24, bottom+5, 48, 16),
                             qt.Qt.AlignCenter, self.number(value))
        painter.drawText(qt.QRectF(left, bottom+23, right-left, 15),
                         qt.Qt.AlignCenter, "Voxel intensity (HU)" if self.unit == "HU" else "Voxel intensity")
        painter.drawText(qt.QRectF(left+4, top-17, right-left, 15),
                         qt.Qt.AlignLeft, "Percent of segment" if self.percent else "Voxel count")
        styles = (qt.Qt.SolidLine, qt.Qt.DashLine, qt.Qt.DotLine, qt.Qt.DashDotLine)
        step_x = np.repeat(edges, 2)[1:-1]
        for i, (name, values) in enumerate(self.traces.items()):
            pen = qt.QPen(color(self.PALETTE[i % len(self.PALETTE)]))
            pen.setWidthF(2)
            pen.setStyle(styles[i % len(styles)])
            painter.setPen(pen)
            step_y = np.repeat(values, 2)
            path = qt.QPainterPath()
            path.moveTo(xpix(step_x[0]), ypix(step_y[0]))
            for x, y in zip(step_x[1:], step_y[1:]):
                path.lineTo(xpix(x), ypix(y))
            painter.drawPath(path)
            if i < 6:
                lx, ly = 23 + (i % 3) * 94, bottom + 46 + (i // 3) * 15
                painter.drawLine(qt.QLineF(lx, ly, lx + 16, ly))
                painter.setPen(color("#202c3b"))
                label = painter.fontMetrics().elidedText(name, qt.Qt.ElideRight, 68)
                painter.drawText(qt.QRectF(lx+20, ly-7, 69, 14), qt.Qt.AlignLeft, label)
        if len(self.traces) > 6:
            painter.setPen(color("#626d7a"))
            painter.drawText(qt.QRectF(10, h-14, w-20, 14), qt.Qt.AlignCenter,
                             f"+{len(self.traces)-6} segments listed above and in the CSV")
