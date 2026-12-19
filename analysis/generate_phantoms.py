"""Generate deterministic 3-D soil pore-network benchmark phantoms.

These arrays are synthetic teaching/benchmark data calibrated to qualitative
patterns reported by Yu et al. (2018): exclusive NPK produces more isolated
pores and a less complex network, whereas organic amendment improves connected
porosity and network branching.  They are not measured CT images.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from scipy import ndimage as ndi


SHAPE = (96, 96, 96)
SPACING_UM = 6.0


def _sphere_coords(shape: tuple[int, int, int], center: tuple[float, float, float], radius: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    rz = int(np.ceil(radius))
    ranges = []
    for axis, c in enumerate(center):
        lo = max(0, int(np.floor(c - rz)))
        hi = min(shape[axis] - 1, int(np.ceil(c + rz)))
        ranges.append(np.arange(lo, hi + 1))
    zz, yy, xx = np.meshgrid(*ranges, indexing="ij")
    return zz, yy, xx


def add_sphere(volume: np.ndarray, center: tuple[float, float, float], radius: float) -> None:
    zz, yy, xx = _sphere_coords(volume.shape, center, radius)
    mask = (zz - center[0]) ** 2 + (yy - center[1]) ** 2 + (xx - center[2]) ** 2 <= radius**2
    volume[zz[mask], yy[mask], xx[mask]] = True


def add_capsule(
    volume: np.ndarray,
    start: tuple[float, float, float],
    end: tuple[float, float, float],
    radius: float,
    *,
    samples: int | None = None,
) -> None:
    start_arr = np.asarray(start, dtype=float)
    end_arr = np.asarray(end, dtype=float)
    length = float(np.linalg.norm(end_arr - start_arr))
    n = max(4, int(np.ceil(length / max(radius * 0.35, 1.0))) if samples is None else samples)
    for t in np.linspace(0.0, 1.0, n):
        center = tuple(start_arr * (1.0 - t) + end_arr * t)
        add_sphere(volume, center, radius)


def add_path(volume: np.ndarray, nodes: list[tuple[float, float, float]], radius: float) -> None:
    for a, b in zip(nodes[:-1], nodes[1:]):
        add_capsule(volume, a, b, radius)


def _add_isolated_pores(
    volume: np.ndarray,
    count: int,
    radius_range: tuple[float, float],
    seed: int,
    *,
    margin: int = 10,
    clearance: float = 5.0,
) -> None:
    rng = np.random.default_rng(seed)
    distance = ndi.distance_transform_edt(~volume)
    added = 0
    attempts = 0
    while added < count and attempts < count * 80:
        attempts += 1
        radius = float(rng.uniform(*radius_range))
        center = tuple(float(v) for v in rng.integers(margin, volume.shape[0] - margin, size=3))
        if float(distance[tuple(int(v) for v in center)]) < radius + clearance:
            continue
        candidate = np.zeros_like(volume)
        add_sphere(candidate, center, radius)
        if np.any(candidate & volume):
            continue
        if np.any(candidate & ndi.binary_dilation(volume, iterations=2)):
            continue
        volume |= candidate
        distance = ndi.distance_transform_edt(~volume)
        added += 1


def make_control() -> np.ndarray:
    """Moderate connected tree plus a modest pool of isolated pores."""

    volume = np.zeros(SHAPE, dtype=bool)
    # Two distinct surface-connected backbone clusters.
    add_path(volume, [(2, 28, 28), (24, 31, 33), (46, 39, 36), (68, 47, 44), (90, 58, 48)], 4.8)
    add_path(volume, [(46, 39, 36), (55, 25, 56), (75, 18, 66)], 4.0)
    add_path(volume, [(45, 2, 64), (48, 23, 62), (57, 46, 60), (67, 72, 68), (75, 92, 72)], 4.5)
    _add_isolated_pores(volume, 18, (3.8, 5.8), seed=1101, clearance=4.0)
    return volume


def make_npk() -> np.ndarray:
    """Fewer connected branches and many isolated pores (lower C/I)."""

    volume = np.zeros(SHAPE, dtype=bool)
    add_path(volume, [(2, 54, 42), (21, 49, 45), (38, 42, 49)], 3.8)
    add_path(volume, [(52, 86, 57), (56, 68, 60), (59, 50, 62)], 3.8)
    # Two disconnected internal clusters add pore volume without surface connection.
    add_path(volume, [(38, 26, 72), (47, 35, 73)], 4.8)
    add_path(volume, [(66, 30, 25), (73, 38, 30)], 4.5)
    _add_isolated_pores(volume, 34, (4.4, 7.2), seed=2202, clearance=3.0)
    return volume


def make_npkm() -> np.ndarray:
    """Larger connected network with loops, branching, and fewer isolated pores."""

    volume = np.zeros(SHAPE, dtype=bool)
    trunk = [(2, 30, 34), (23, 35, 39), (45, 43, 44), (68, 52, 51), (92, 61, 58)]
    add_path(volume, trunk, 4.8)
    add_path(volume, [(23, 35, 39), (35, 15, 52), (57, 5, 63), (76, 22, 68), (68, 52, 51)], 4.1)
    add_path(volume, [(45, 43, 44), (40, 72, 57), (58, 91, 67), (76, 74, 70), (68, 52, 51)], 4.2)
    add_path(volume, [(35, 15, 52), (18, 55, 70), (40, 72, 57)], 3.8)
    add_path(volume, [(40, 72, 57), (24, 84, 36), (44, 65, 28), (45, 43, 44)], 3.8)
    add_path(volume, [(58, 91, 67), (82, 82, 78), (76, 74, 70)], 3.7)
    _add_isolated_pores(volume, 14, (3.6, 5.4), seed=3303, clearance=4.5)
    return volume


def generate_all() -> dict[str, np.ndarray]:
    return {"CK": make_control(), "NPK": make_npk(), "NPKM": make_npkm()}


def save_demo_data(root: Path) -> Path:
    """Write the three deterministic volumes as a compressed archive."""

    data_dir = root / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    volumes = generate_all()
    out = data_dir / "pn_benchmark_phantoms.npz"
    np.savez_compressed(out, spacing_um=np.array(SPACING_UM, dtype=float), **volumes)
    return out


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parents[1]
    path = save_demo_data(project_root)
    print(f"Wrote {path}")
