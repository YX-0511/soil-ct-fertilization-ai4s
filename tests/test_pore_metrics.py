from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))

from pore_metrics import compute_pore_metrics  # noqa: E402


class PoreMetricTests(unittest.TestCase):
    def test_equal_connected_and_isolated_components(self) -> None:
        connected_only = np.zeros((24, 24, 24), dtype=bool)
        connected_only[0:3, 2:5, 2:5] = True
        volume = connected_only.copy()
        # 3x3x3 cube touching a face -> surface connected
        volume[0:3, 2:5, 2:5] = True
        # Same volume entirely inside -> isolated
        volume[12:15, 12:15, 12:15] = True
        metrics, graph, labels = compute_pore_metrics(volume, spacing_um=2.0, connectivity=1)
        self.assertAlmostEqual(metrics.porosity, 54 / 24**3)
        self.assertAlmostEqual(metrics.surface_connected_porosity, 27 / 24**3)
        self.assertAlmostEqual(metrics.isolated_porosity, 27 / 24**3)
        self.assertAlmostEqual(metrics.connected_to_isolated_ratio, 1.0)
        self.assertAlmostEqual(metrics.connection_probability, 0.5)
        self.assertEqual(metrics.pore_components, 2)
        self.assertEqual(metrics.surface_connected_components, 1)
        self.assertEqual(metrics.isolated_components, 1)
        _, connected_graph, _ = compute_pore_metrics(connected_only, spacing_um=2.0, connectivity=1)
        self.assertEqual((graph.number_of_nodes(), graph.number_of_edges()), (connected_graph.number_of_nodes(), connected_graph.number_of_edges()))
        self.assertEqual(labels[13, 13, 13], 2)

    def test_connection_probability_three_unequal_components(self) -> None:
        volume = np.zeros((40, 40, 40), dtype=bool)
        volume[0:2, 0:2, 0:2] = True  # 8 voxels, boundary connected
        volume[15, 15, 15] = True  # 1 voxel, isolated
        volume[25, 25, 25] = True  # 1 voxel, isolated
        metrics, _, _ = compute_pore_metrics(volume, spacing_um=1.0, connectivity=1)
        self.assertAlmostEqual(metrics.connection_probability, (8**2 + 1 + 1) / 10**2)
        self.assertAlmostEqual(metrics.connected_to_isolated_ratio, 4.0)

    def test_deterministic_repeatability(self) -> None:
        archive = np.load(ROOT / "data/pn_benchmark_phantoms.npz")
        mask = archive["NPKM"].astype(bool)
        spacing = float(archive["spacing_um"])
        first, graph1, _ = compute_pore_metrics(mask, spacing)
        second, graph2, _ = compute_pore_metrics(mask, spacing)
        self.assertEqual(first, second)
        self.assertEqual((graph1.number_of_nodes(), graph1.number_of_edges()), (graph2.number_of_nodes(), graph2.number_of_edges()))
        self.assertGreater(first.cycle_rank, 0)


if __name__ == "__main__":
    unittest.main()
