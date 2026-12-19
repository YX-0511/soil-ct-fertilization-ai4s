"""Run the pore-network workflow on the deterministic benchmark phantoms.

Outputs quantitative voxel metrics, a compact pore-throat graph for every
treatment, maximum-intensity projections, and publication-style figures used by
the interactive report.  These synthetic volumes demonstrate behaviour; they
must never be presented as measured CT replicates.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image

from pore_metrics import classify_volume, compute_pore_metrics, graph_to_serialisable


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DERIVED = ROOT / "derived"
FIGURES = ROOT / "site" / "assets" / "figures"
PROJECTIONS = FIGURES / "pn_projections"

TREATMENTS = ["CK", "NPK", "NPKM"]
COLORS = {"CK": "#4f8f6a", "NPK": "#d9a441", "NPKM": "#16834a"}
EDGE = "#1f2a24"

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 9,
        "axes.titlesize": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "savefig.facecolor": "white",
    }
)


def _isometric(graph: dict, width: int = 640, height: int = 520) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(width / 100, height / 100))
    nodes = graph["nodes"]
    positions = np.asarray([n["pos"] for n in nodes], dtype=float) if nodes else np.zeros((0, 3))
    if len(positions):
        angles = np.radians([24, -28, 0])
        # Deterministic oblique projection makes all three axes visible.
        x = positions[:, 0] - 0.62 * positions[:, 2]
        y = positions[:, 1] - 0.34 * positions[:, 2]
    else:
        x = y = np.array([])
    for edge in graph["edges"]:
        a, b = edge["source"], edge["target"]
        ax.plot([x[a], x[b]], [y[a], y[b]], color="#66847a", linewidth=max(0.55, min(2.2, 18 / max(edge["length_um"], 18))), alpha=0.58, zorder=1)
    if len(positions):
        degrees = np.asarray([n["degree"] for n in nodes])
        sizes = 14 + 22 * degrees
        kinds = [n["kind"] for n in nodes]
        colors = ["#f2b847" if kind == "junction" else "#16834a" for kind in kinds]
        ax.scatter(x, y, s=sizes, c=colors, edgecolors="#f7f3e3", linewidths=0.45, alpha=0.95, zorder=2)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.margins(0.06)
    return fig


def _mip_colour(classes: np.ndarray, axis: int, spacing_px: int = 4) -> Image.Image:
    """Maximum-intensity colour projection for one camera axis."""

    moved = np.moveaxis(classes, axis, 0)
    # Background soil matrix; connected pores green; isolated pores amber.
    rgb = np.empty((*moved.shape[1:], 3), dtype=np.float32)
    rgb[:] = np.array([22, 35, 31], dtype=np.float32) / 255.0
    connected = (moved == 1).sum(axis=0) / moved.shape[0]
    isolated = (moved == 2).sum(axis=0) / moved.shape[0]
    conn_colour = np.array([42, 204, 137], dtype=np.float32) / 255.0
    iso_colour = np.array([238, 174, 74], dtype=np.float32) / 255.0
    for c in range(3):
        rgb[..., c] = np.maximum(rgb[..., c], conn_colour[c] * np.clip(connected * 4.0, 0, 1))
        rgb[..., c] = np.maximum(rgb[..., c], iso_colour[c] * np.clip(isolated * 4.0, 0, 1))
    # Orient so the displayed x/y axes are conventional.
    img = Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8), mode="RGB")
    img = img.resize((img.width * spacing_px, img.height * spacing_px), Image.Resampling.NEAREST)
    return img


def _plot_projection_grid(images: dict[str, dict[str, Image.Image]]) -> None:
    fig, axes = plt.subplots(3, 3, figsize=(10.2, 10.2), facecolor="#0f1b17")
    views = [("xy", 0), ("xz", 1), ("yz", 2)]
    for row, treatment in enumerate(TREATMENTS):
        for col, (view, _) in enumerate(views):
            ax = axes[row, col]
            ax.imshow(images[treatment][view])
            ax.set_xticks([])
            ax.set_yticks([])
            for spine in ax.spines.values():
                spine.set_visible(False)
            if row == 0:
                ax.set_title(f"{view.upper()} projection", color="#f5f0df", fontsize=11, pad=9)
            if col == 0:
                ax.text(-0.12, 0.5, treatment, transform=ax.transAxes, rotation=90, ha="right", va="center", color="#f5f0df", fontsize=12, fontweight="bold")
    fig.suptitle("Synthetic CT pore-network benchmark | maximum-intensity projections", color="#f5f0df", fontsize=14, fontweight="bold", y=0.985)
    fig.text(0.5, 0.012, "Green: surface-connected pores  •  Amber: isolated pores  •  Dark: soil matrix", color="#b9c9c0", ha="center", fontsize=9)
    fig.tight_layout(rect=(0.03, 0.03, 1, 0.96), w_pad=0.5, h_pad=0.5)
    fig.savefig(FIGURES / "pn_phantom_projections.png", dpi=180, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)


def _plot_pn_metrics(df: pd.DataFrame) -> None:
    # Voxel metrics
    fig, axes = plt.subplots(1, 4, figsize=(13.6, 3.5))
    x = np.arange(3)
    ax = axes[0]
    conn = df.surface_connected_porosity * 100
    iso = df.isolated_porosity * 100
    ax.bar(x, iso, color="#e7b54b", edgecolor=EDGE, width=0.68, hatch="////", label="Isolated")
    ax.bar(x, conn, bottom=iso, color="#16834a", edgecolor=EDGE, width=0.68, label="Surface-connected")
    ax.set_title("Porosity partition")
    ax.set_ylabel("Volume fraction (%)")
    handles, labels = ax.get_legend_handles_labels()
    ax.legend(handles[::-1], labels[::-1], frameon=False, fontsize=7.5, loc="upper left")

    panels = [
        ("connected_to_isolated_ratio", "Connected / isolated ratio", "C/I ratio"),
        ("connection_probability", "Connection probability", "CP"),
        ("surface_area_density_per_mm", "Surface area density", "mm⁻¹"),
    ]
    for ax, (col, title, ylabel) in zip(axes[1:], panels):
        vals = df[col].to_numpy(float)
        ax.bar(x, vals, color=[COLORS[t] for t in TREATMENTS], edgecolor=EDGE, width=0.68)
        ax.set_title(title)
        ax.set_ylabel(ylabel)
        for xi, value in zip(x, vals):
            ax.text(xi, value, f"{value:.2f}" if value < 15 else f"{value:.1f}", ha="center", va="bottom", fontsize=8, fontweight="bold")
        ax.margins(y=0.16)
        ax.grid(axis="y", color="#d9ded8", linewidth=0.45, alpha=0.6)
        ax.set_axisbelow(True)
    for ax in axes:
        ax.set_xticks(x, TREATMENTS)
    fig.suptitle("Synthetic pore-network benchmark | voxel-scale pore metrics", x=0.05, ha="left", fontsize=13, fontweight="bold")
    fig.text(0.05, 0.012, "Deterministic phantoms, 96³ voxels at 6 µm spacing. These are workflow-demo volumes, not experimental results.", fontsize=7.8, color="#52615a")
    fig.tight_layout(rect=(0, 0.04, 1, 0.92), w_pad=1.2)
    fig.savefig(FIGURES / "pn_voxel_metrics.png", dpi=220, bbox_inches="tight")
    plt.close(fig)

    # Network graph metrics
    fig, axes = plt.subplots(1, 4, figsize=(13.6, 3.4))
    panels = [
        ("junction_nodes", "Junction nodes", "count"),
        ("throats", "Throats", "count"),
        ("cycle_rank", "Cycle rank (E − V + C)", "independent loops"),
        ("mean_node_degree", "Mean node degree", "degree"),
    ]
    for ax, (col, title, ylabel) in zip(axes, panels):
        vals = df[col].to_numpy(float)
        ax.bar(x, vals, color=[COLORS[t] for t in TREATMENTS], edgecolor=EDGE, width=0.68)
        ax.set_title(title)
        ax.set_ylabel(ylabel)
        ax.set_xticks(x, TREATMENTS)
        for xi, value in zip(x, vals):
            ax.text(xi, value, f"{value:.2f}" if col == "mean_node_degree" else f"{value:.0f}", ha="center", va="bottom", fontsize=8, fontweight="bold")
        ax.margins(y=0.18)
        ax.grid(axis="y", color="#d9ded8", linewidth=0.45, alpha=0.6)
        ax.set_axisbelow(True)
    fig.suptitle("Synthetic pore-network benchmark | skeleton-graph complexity", x=0.05, ha="left", fontsize=13, fontweight="bold")
    fig.text(0.05, 0.012, "Degree-2 chains are contracted into throats; junctions are nodes with degree ≥ 3.", fontsize=7.8, color="#52615a")
    fig.tight_layout(rect=(0, 0.04, 1, 0.92), w_pad=1.2)
    fig.savefig(FIGURES / "pn_graph_metrics.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    DERIVED.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    PROJECTIONS.mkdir(parents=True, exist_ok=True)

    archive = np.load(DATA / "pn_benchmark_phantoms.npz")
    spacing = float(archive["spacing_um"])
    rows: list[dict] = []
    graphs: dict[str, dict] = {}
    projections: dict[str, dict[str, Image.Image]] = {}

    for treatment in TREATMENTS:
        pore_mask = archive[treatment].astype(bool)
        metrics, graph, labels = compute_pore_metrics(pore_mask, spacing, connectivity=1)
        row = {"treatment": treatment, "spacing_um": spacing, "shape_voxels": int(pore_mask.size)} | metrics.as_dict()
        rows.append(row)
        graphs[treatment] = graph_to_serialisable(graph)
        classes = classify_volume(pore_mask, labels)
        projections[treatment] = {}
        for view, axis in [("xy", 0), ("xz", 1), ("yz", 2)]:
            img = _mip_colour(classes, axis)
            img.save(PROJECTIONS / f"pn_{treatment}_{view}.png")
            projections[treatment][view] = img

    df = pd.DataFrame(rows)
    df.to_csv(DERIVED / "pn_benchmark_metrics.csv", index=False)
    (DERIVED / "pn_benchmark_graphs.json").write_text(json.dumps(graphs, ensure_ascii=False, indent=2), encoding="utf-8")

    # Concrete qualitative invariants expected from the benchmark design.
    by = df.set_index("treatment")
    validations = {
        "npk_lowest_ci_ratio": bool(by.loc["NPK", "connected_to_isolated_ratio"] == by.connected_to_isolated_ratio.min()),
        "npk_lowest_connection_probability": bool(by.loc["NPK", "connection_probability"] == by.connection_probability.min()),
        "npk_simplest_skeleton": bool(by.loc["NPK", "junction_nodes"] == by.junction_nodes.min() and by.loc["NPK", "cycle_rank"] == by.cycle_rank.min()),
        "npkm_largest_connected_porosity": bool(by.loc["NPKM", "surface_connected_porosity"] == by.surface_connected_porosity.max()),
        "npkm_most_connected_graph": bool(by.loc["NPKM", "connection_probability"] == by.connection_probability.max()),
        "npkm_most_junctions": bool(by.loc["NPKM", "junction_nodes"] == by.junction_nodes.max()),
    }
    if not all(validations.values()):
        raise AssertionError(f"Phantom benchmark invariants failed: {validations}")
    (DERIVED / "pn_demo_validation.json").write_text(json.dumps(validations, indent=2), encoding="utf-8")

    _plot_projection_grid(projections)
    _plot_pn_metrics(df)

    # Static isometric graphs for quick comparison.
    fig, axes = plt.subplots(1, 3, figsize=(13.2, 4.2))
    for ax, treatment in zip(axes, TREATMENTS):
        iso = _isometric(graphs[treatment])
        iso_ax = iso.axes[0]
        for line in iso_ax.lines:
            ax.plot(line.get_xdata(), line.get_ydata(), color=line.get_color(), linewidth=line.get_linewidth(), alpha=line.get_alpha())
        for coll in iso_ax.collections:
            ax.scatter(coll.get_offsets()[:, 0], coll.get_offsets()[:, 1], s=coll.get_sizes(), c=coll.get_facecolors(), edgecolors="#f7f3e3", linewidths=0.45)
        ax.set_aspect("equal")
        ax.axis("off")
        ax.set_title(f"{treatment}\n{int(by.loc[treatment, 'junction_nodes'])} junctions · {int(by.loc[treatment, 'throats'])} throats · {int(by.loc[treatment, 'cycle_rank'])} loops", fontweight="bold")
        plt.close(iso)
    fig.suptitle("Pore-throat graph benchmark | amber nodes are junctions (degree ≥ 3)", x=0.05, ha="left", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.91))
    fig.savefig(FIGURES / "pn_network_graphs.png", dpi=220, bbox_inches="tight")
    plt.close(fig)

    print(json.dumps({"treatments": TREATMENTS, "validations": validations, "metrics": rows}, indent=2))


if __name__ == "__main__":
    main()
