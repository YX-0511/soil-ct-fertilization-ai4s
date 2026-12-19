"""Compute pore metrics and graphs for a manifest of binary 3-D CT masks."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from pore_metrics import compute_pore_metrics, graph_to_serialisable


REQUIRED = {"sample_id", "site", "treatment", "replicate", "file_path", "spacing_um", "provenance"}


def _load_mask(path: Path) -> np.ndarray:
    if path.suffix.lower() == ".npy":
        array = np.load(path, allow_pickle=False)
    elif path.suffix.lower() == ".npz":
        archive = np.load(path, allow_pickle=False)
        if "pore" not in archive.files:
            raise ValueError(f"{path} has no 'pore' array; keys={archive.files}")
        array = archive["pore"]
    else:
        raise ValueError(f"Unsupported mask format: {path}; use .npy or .npz")
    unique = np.unique(array)
    if not (unique.size <= 2 and np.all(np.isin(unique, [0, 1, False, True]))):
        raise ValueError(f"{path} is not a binary mask; unique values={unique[:10]}")
    array = array.astype(bool)
    if array.ndim != 3:
        raise ValueError(f"{path} must be 3-D, got shape {array.shape}")
    return array


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--connectivity", type=int, default=1, choices=[1, 3])
    args = parser.parse_args()

    manifest_path = Path(args.manifest).resolve()
    output_dir = Path(args.output_dir)
    if not output_dir.is_absolute():
        output_dir = (Path.cwd() / output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest = pd.read_csv(manifest_path)
    missing = REQUIRED - set(manifest.columns)
    if missing:
        raise SystemExit(f"Manifest missing required columns: {sorted(missing)}")
    if manifest.sample_id.duplicated().any():
        raise SystemExit("sample_id must be unique")

    rows: list[dict] = []
    graphs: dict[str, dict] = {}
    qa: dict[str, dict] = {}
    for _, row in manifest.iterrows():
        path = Path(str(row.file_path))
        if not path.is_absolute():
            path = (manifest_path.parent / path).resolve()
        spacing = float(row.spacing_um)
        try:
            mask = _load_mask(path)
            if mask.sum() == 0 or mask.mean() == 1:
                raise ValueError("mask cannot be all matrix or all pore")
            metrics, graph, _ = compute_pore_metrics(mask, spacing, connectivity=args.connectivity)
            rows.append(
                {
                    "sample_id": row.sample_id,
                    "site": row.site,
                    "treatment": row.treatment,
                    "replicate": row.replicate,
                    "provenance": row.provenance,
                    "file_path": str(path),
                    "shape": "x".join(map(str, mask.shape)),
                    "spacing_um": spacing,
                    "connectivity": args.connectivity,
                }
                | metrics.as_dict()
            )
            graphs[str(row.sample_id)] = graph_to_serialisable(graph)
            qa[str(row.sample_id)] = {
                "passed": True,
                "porosity": metrics.porosity,
                "connection_probability_in_bounds": bool(
                    (metrics.connection_probability >= 0) and (metrics.connection_probability <= 1.0000001)
                ),
            }
        except Exception as exc:
            qa[str(row.sample_id)] = {"passed": False, "error": str(exc)}

    if any(not item["passed"] for item in qa.values()):
        (output_dir / "ct_qa.json").write_text(json.dumps(qa, ensure_ascii=False, indent=2), encoding="utf-8")
        raise SystemExit("One or more CT masks failed quality checks; see ct_qa.json")

    result = pd.DataFrame(rows)
    result.to_csv(output_dir / "ct_metrics.csv", index=False)
    (output_dir / "ct_metrics.json").write_text(result.to_json(orient="records", indent=2), encoding="utf-8")
    (output_dir / "ct_graphs.json").write_text(json.dumps(graphs, ensure_ascii=False), encoding="utf-8")
    (output_dir / "ct_qa.json").write_text(json.dumps(qa, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Analysed {len(result)} masks -> {output_dir}")


if __name__ == "__main__":
    main()
