import csv
from pathlib import Path
import tempfile
import unittest

import numpy as np

from SegmentHistogramsLib.core import compute, synthetic_case


class HistogramsTest(unittest.TestCase):
    def setUp(self):
        self.volume, self.masks = synthetic_case()

    def test_compare_and_exclude_unmasked_voxels(self):
        result = compute(self.volume, self.masks, bins=2)
        np.testing.assert_array_equal(result.edges, [100, 150, 200])
        np.testing.assert_array_equal(result.counts["A"], [4, 4])
        np.testing.assert_array_equal(result.counts["B"], [1, 3])
        np.testing.assert_allclose(result.percentages("A"), [50, 50])
        np.testing.assert_allclose(result.percentages("B"), [25, 75])

    def test_single_and_constant_segment(self):
        result = compute(np.full((2, 2, 2), 100), {"only": np.ones((2, 2, 2), bool)})
        self.assertEqual(result.counts["only"].sum(), 8)
        self.assertAlmostEqual(result.percentages("only").sum(), 100)

    def test_invalid_segments(self):
        with self.assertRaisesRegex(ValueError, "empty segment"):
            compute(self.volume, {"empty": np.zeros_like(self.volume, dtype=bool)})
        with self.assertRaisesRegex(ValueError, "different shapes"):
            compute(self.volume, {"wrong_grid": np.ones((2, 2, 2), bool)})

    def test_csv_export(self):
        result = compute(self.volume, self.masks, bins=2)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "demo.csv"
            result.write_csv(path)
            with path.open(encoding="utf-8", newline="") as stream:
                rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 4)
        self.assertEqual(rows[3], {"segment": "B", "bin_lower": "150.0", "bin_upper": "200.0",
                                  "count": "3", "percent": "75.0"})


if __name__ == "__main__":
    unittest.main()
