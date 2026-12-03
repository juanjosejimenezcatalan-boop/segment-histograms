"""Comparable intensity histograms for aligned 3-D masks."""
import csv
from dataclasses import dataclass

import numpy as np


@dataclass
class Histograms:
    edges: np.ndarray
    counts: dict[str, np.ndarray]

    def percentages(self, segment):
        counts = self.counts[segment]
        return 100 * counts / counts.sum()

    def write_csv(self, path):
        with open(path, "w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["segment", "bin_lower", "bin_upper", "count", "percent"])
            for name, counts in self.counts.items():
                # Treat labels as text in spreadsheet software.
                label = "'" + name if name.lstrip().startswith(("=", "+", "-", "@")) else name
                for lo, hi, count, percent in zip(
                    self.edges[:-1], self.edges[1:], counts, self.percentages(name)
                ):
                    writer.writerow([label, lo, hi, int(count), percent])


def compute(volume, masks, bins=32):
    """Use a shared bin grid. A mask must already be in the volume's voxel grid."""
    volume = np.asarray(volume)
    if volume.ndim != 3 or volume.dtype.kind not in "iuf":
        raise ValueError("Expected a numeric 3-D volume.")
    if isinstance(bins, bool) or not isinstance(bins, (int, np.integer)) or not 1 <= bins <= 1024:
        raise ValueError("Choose between 1 and 1024 bins.")
    if not masks:
        raise ValueError("Select at least one segment.")
    samples = {}
    for name, mask in masks.items():
        mask = np.asarray(mask)
        if mask.shape != volume.shape:
            raise ValueError(f"{name}: mask and volume grids have different shapes.")
        if mask.dtype.kind not in "bui" or np.any((mask != 0) & (mask != 1)):
            raise ValueError(f"{name}: expected a binary mask.")
        values = volume[mask != 0]
        if values.size == 0:
            raise ValueError(f"{name}: empty segment.")
        if not np.isfinite(values).all():
            raise ValueError(f"{name}: segment contains nonfinite intensities.")
        samples[name] = values
    low = float(min(values.min() for values in samples.values()))
    high = float(max(values.max() for values in samples.values()))
    edges = np.histogram_bin_edges([low, high], bins=bins)
    if not np.all(np.diff(edges) > 0):
        raise ValueError("Intensity range cannot be represented with these bins.")
    return Histograms(edges, {name: np.histogram(values, bins=edges)[0]
                              for name, values in samples.items()})


def synthetic_case():
    values = np.array([100]*4 + [200]*4 + [100] + [200]*3 + [999]*4).reshape(2, 2, 4)
    indices = np.arange(values.size).reshape(values.shape)
    return values, {"A": indices < 8, "B": (indices >= 8) & (indices < 12)}


if __name__ == "__main__":
    result = compute(*synthetic_case(), bins=2)
    result.write_csv("demo.csv")
    for label, counts in result.counts.items():
        print(f"{label}: counts={counts.tolist()}, percent={result.percentages(label).tolist()}")
