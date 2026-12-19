"""Quantitative soil pore-network metrics for binary 3-D CT volumes.

The functions in this module deliberately separate voxel measurements from
graph measurements.  Connected/isolated porosity follows the surface-contact
definition used in Ding et al. (2025); the graph complexity extends the
pore-network analysis of Yu et al. (2018).
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Any

import networkx as nx
import numpy as np
from scipy import ndimage as ndi
from skimage.morphology import skeletonize


@dataclass(frozen=True)
class PoreMetrics:
    """Container for one volume's quantitative pore metrics."""

    porosity: float
    surface_connected_porosity: float
    isolated_porosity: float
    connected_to_isolated_ratio: float
    connection_probability: float
    pore_components: int
    surface_connected_components: int
    isolated_components: int
    mean_pore_diameter_um: float
    surface_area_density_per_mm: float
    skeleton_voxels: int
    pore_nodes: int
    throats: int
    junction_nodes: int
    endpoint_nodes: int
    mean_node_degree: float
    cycle_rank: int
    network_spatial_extent_um: float

    def as_dict(self) -> dict[str, float | int]:
        return self.__dict__.copy()


def _surface_labels(labels: np.ndarray) -> set[int]:
    """Find component labels that touch any face of the volume."""

    shape = labels.shape
    ids: set[int] = set()
    for axis in range(3):
        for slice_index in (0, shape[axis] - 1):
            slc = [slice(None)] * 3
            slc[axis] = slice_index
            ids.update(int(v) for v in np.unique(labels[tuple(slc)]) if v)
    return ids


def _graph_from_skeleton(skeleton: np.ndarray, spacing_um: float) -> tuple[nx.Graph, np.ndarray]:
    """Collapse a 26-neighbour skeleton into a pore-throat graph.

    Voxels with degree != 2 become graph nodes.  Degree-2 chains are throats.
    This is a deterministic, lightweight pore-network representation suitable
    for reproducible teaching data; production PNM software should be used for
    max-ball extraction when calibrated radius distributions are required.
    """

    coords = np.argwhere(skeleton)
    if len(coords) == 0:
        return nx.Graph(), coords

    lookup = {tuple(c): i for i, c in enumerate(coords)}
    neighbours: list[list[int]] = [[] for _ in range(len(coords))]
    offsets = [
        (dx, dy, dz)
        for dx in (-1, 0, 1)
        for dy in (-1, 0, 1)
        for dz in (-1, 0, 1)
        if (dx, dy, dz) != (0, 0, 0)
    ]
    for i, (x, y, z) in enumerate(coords):
        for dx, dy, dz in offsets:
            j = lookup.get((x + dx, y + dy, z + dz))
            if j is not None:
                neighbours[i].append(j)

    degree = np.array([len(n) for n in neighbours])
    special = set(np.flatnonzero(degree != 2).tolist())
    if not special:  # A closed ring: choose one deterministic anchor.
        special.add(0)

    graph = nx.Graph()
    for i in sorted(special):
        x, y, z = coords[i] * spacing_um
        graph.add_node(
            i,
            pos=[float(x), float(y), float(z)],
            degree=int(degree[i]),
            kind="junction" if degree[i] >= 3 else ("endpoint" if degree[i] == 1 else "anchor"),
        )

    visited_segments: set[tuple[int, int]] = set()

    def segment_key(a: int, b: int) -> tuple[int, int]:
        return (a, b) if a < b else (b, a)

    for start in sorted(special):
        for first in neighbours[start]:
            key = segment_key(start, first)
            if key in visited_segments:
                continue
            path = [start, first]
            prev, cur = start, first
            visited_segments.add(key)
            while cur not in special:
                next_candidates = [n for n in neighbours[cur] if n != prev]
                if not next_candidates:
                    break
                nxt = next_candidates[0]
                visited_segments.add(segment_key(cur, nxt))
                path.append(nxt)
                prev, cur = cur, nxt
            end = path[-1]
            if end not in graph:
                x, y, z = coords[end] * spacing_um
                graph.add_node(
                    end,
                    pos=[float(x), float(y), float(z)],
                    degree=int(degree[end]),
                    kind="junction" if degree[end] >= 3 else ("endpoint" if degree[end] == 1 else "anchor"),
                )
            points = coords[path].astype(float) * spacing_um
            length = float(np.linalg.norm(np.diff(points, axis=0), axis=1).sum())
            if graph.has_edge(start, end):
                graph[start][end]["length_um"] = min(graph[start][end]["length_um"], length)
            else:
                graph.add_edge(start, end, length_um=length)
    return graph, coords


def _compress_network(graph: nx.Graph) -> nx.Graph:
    """Return a simple undirected graph with stable string-free node ids."""

    simple = nx.Graph()
    for node, attrs in graph.nodes(data=True):
        simple.add_node(node, **attrs)
    for u, v, attrs in graph.edges(data=True):
        if u != v:
            simple.add_edge(u, v, **attrs)
    return simple


def compute_pore_metrics(
    pore_mask: np.ndarray,
    spacing_um: float,
    *,
    connectivity: int = 1,
) -> tuple[PoreMetrics, nx.Graph, np.ndarray]:
    """Compute voxel and pore-network metrics for a binary pore mask.

    Parameters
    ----------
    pore_mask:
        3-D boolean or 0/1 array where non-zero (or True) denotes pore space.
    spacing_um:
        Isotropic voxel spacing in micrometres.
    connectivity:
        ``scipy.ndimage.label`` connectivity.  The default, 1, uses conservative
        6-connectivity; pass 3 for 26-connectivity.
    """

    volume = np.asarray(pore_mask).astype(bool, copy=False)
    if volume.ndim != 3:
        raise ValueError("pore_mask must be a 3-D array")
    if spacing_um <= 0:
        raise ValueError("spacing_um must be positive")

    labels, component_count = ndi.label(volume, structure=ndi.generate_binary_structure(3, connectivity))
    component_sizes = np.bincount(labels.ravel())[1:]
    component_sizes = component_sizes[component_sizes > 0]
    surface_ids = _surface_labels(labels)
    total_voxels = int(volume.size)
    pore_voxels = int(component_sizes.sum())
    surface_voxels = int(sum(component_sizes[i - 1] for i in surface_ids if 0 < i <= len(component_sizes)))
    isolated_voxels = pore_voxels - surface_voxels

    porosity = pore_voxels / total_voxels
    surface_porosity = surface_voxels / total_voxels
    isolated_porosity = isolated_voxels / total_voxels
    ci_ratio = surface_voxels / isolated_voxels if isolated_voxels else float("nan")
    connection_probability = float(np.sum(component_sizes.astype(float) ** 2) / pore_voxels**2) if pore_voxels else 0.0

    edt = ndi.distance_transform_edt(volume, sampling=(spacing_um,) * 3)
    mean_pore_diameter = float(2.0 * edt[volume].mean()) if pore_voxels else 0.0

    face_transitions = 0
    for axis in range(3):
        sl_a = [slice(None)] * 3
        sl_b = [slice(None)] * 3
        sl_a[axis] = slice(0, -1)
        sl_b[axis] = slice(1, None)
        face_transitions += int(np.count_nonzero(volume[tuple(sl_a)] != volume[tuple(sl_b)]))
    volume_mm3 = total_voxels * (spacing_um / 1000.0) ** 3
    area_mm2 = face_transitions * (spacing_um / 1000.0) ** 2
    surface_area_density = area_mm2 / volume_mm3 if volume_mm3 else 0.0

    # The pore-throat graph describes the surface-connected network; isolated
    # pores remain in the component/volume statistics above but are not allowed
    # to inflate skeleton branch counts.
    surface_mask = np.isin(labels, list(surface_ids))
    skeleton = skeletonize(surface_mask)
    raw_graph, coords = _graph_from_skeleton(skeleton, spacing_um)
    graph = _compress_network(raw_graph)
    degree_values = [d for _, d in graph.degree()]
    mean_degree = float(np.mean(degree_values)) if degree_values else 0.0
    graph_components = nx.number_connected_components(graph) if graph.number_of_nodes() else 0
    cycle_rank = max(0, graph.number_of_edges() - graph.number_of_nodes() + graph_components)
    if graph.number_of_nodes():
        positions = np.asarray([attrs["pos"] for _, attrs in graph.nodes(data=True)])
        extent = float(np.linalg.norm(positions.max(axis=0) - positions.min(axis=0)))
    else:
        extent = 0.0

    metrics = PoreMetrics(
        porosity=float(porosity),
        surface_connected_porosity=float(surface_porosity),
        isolated_porosity=float(isolated_porosity),
        connected_to_isolated_ratio=float(ci_ratio),
        connection_probability=float(connection_probability),
        pore_components=int(component_count),
        surface_connected_components=int(len(surface_ids)),
        isolated_components=int(component_count - len(surface_ids)),
        mean_pore_diameter_um=mean_pore_diameter,
        surface_area_density_per_mm=float(surface_area_density),
        skeleton_voxels=int(skeleton.sum()),
        pore_nodes=int(graph.number_of_nodes()),
        throats=int(graph.number_of_edges()),
        junction_nodes=int(sum(d >= 3 for d in degree_values)),
        endpoint_nodes=int(sum(d == 1 for d in degree_values)),
        mean_node_degree=mean_degree,
        cycle_rank=int(cycle_rank),
        network_spatial_extent_um=extent,
    )
    return metrics, graph, labels


def classify_volume(pore_mask: np.ndarray, labels: np.ndarray) -> np.ndarray:
    """Return class volume: 0 matrix, 1 surface-connected pore, 2 isolated pore."""

    classes = np.zeros(pore_mask.shape, dtype=np.uint8)
    surface_ids = _surface_labels(labels)
    surface_mask = np.isin(labels, list(surface_ids))
    classes[np.asarray(pore_mask, dtype=bool)] = 2
    classes[surface_mask] = 1
    return classes


def graph_to_serialisable(graph: nx.Graph) -> dict[str, Any]:
    """Convert a pore graph to a compact JSON-friendly structure."""

    nodes = []
    for i, (node, attrs) in enumerate(graph.nodes(data=True)):
        nodes.append({"id": i, "source_id": int(node), "pos": attrs["pos"], "degree": attrs["degree"], "kind": attrs["kind"]})
    remap = {n["source_id"]: n["id"] for n in nodes}
    edges = []
    for u, v, attrs in graph.edges(data=True):
        edges.append({"source": remap[u], "target": remap[v], "length_um": round(float(attrs["length_um"]), 3)})
    return {"nodes": nodes, "edges": edges}
