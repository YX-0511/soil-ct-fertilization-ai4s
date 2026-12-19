"""Assemble every derived dataset into one JSON payload for the static site."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DERIVED = ROOT / "derived"
SITE_DATA = ROOT / "site" / "data"


def _records(path: Path) -> list[dict[str, Any]]:
    frame = pd.read_csv(path)
    records = frame.where(pd.notna(frame), None).to_dict(orient="records")
    cleaned = []
    for row in records:
        out = {}
        for key, value in row.items():
            if hasattr(value, "item"):
                value = value.item()
            if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
                value = None
            out[key] = value
        cleaned.append(out)
    return cleaned


def main() -> None:
    SITE_DATA.mkdir(parents=True, exist_ok=True)
    benchmark = json.loads((DERIVED / "benchmark_results.json").read_text(encoding="utf-8"))
    pn_graphs = json.loads((DERIVED / "pn_benchmark_graphs.json").read_text(encoding="utf-8"))
    pn_validation = json.loads((DERIVED / "pn_demo_validation.json").read_text(encoding="utf-8"))
    provenance = json.loads((DATA / "digitization_provenance.json").read_text(encoding="utf-8"))

    payload = {
        "meta": {
            "title": "施肥方式与土壤孔隙结构",
            "subtitle": "AI4S 可复现研究：显微 CT × 孔隙网络模型",
            "generated": "2026-12-19",
            "primary_reference": benchmark["reference"],
            "pn_reference": {
                "citation": "Yu X, Hong C, Peng G, Lu S. Response of pore structures to long-term fertilization by a combination of synchrotron radiation X-ray microcomputed tomography and a pore network model. European Journal of Soil Science 69:290–302 (2018).",
                "doi": "10.1111/ejss.12513",
            },
        },
        "sites": ["GZL", "LC", "YL", "JX", "MC"],
        "treatments": ["Control", "NPK", "NPKM"],
        "site_names": {
            "GZL": "公主岭 · 黑土",
            "LC": "栾城 · 潮土",
            "YL": "杨凌 · 塿土",
            "JX": "进贤 · 红壤",
            "MC": "蒙城 · 砂姜黑土",
        },
        "panel_a": _records(DATA / "figure1_panel_a_digitized.csv"),
        "panel_b": _records(DATA / "figure1_panel_b_digitized.csv"),
        "panel_c": _records(DATA / "figure1_panel_c_digitized.csv"),
        "table1": _records(DATA / "table1_ding2025.csv"),
        "effects": benchmark["summary"]["effect_table"],
        "claim_checks": benchmark["summary"]["published_claim_checks"],
        "benchmark_notes": benchmark["notes"],
        "provenance": provenance,
        "pn": {
            "metrics": _records(DERIVED / "pn_benchmark_metrics.csv"),
            "graphs": pn_graphs,
            "validations": pn_validation,
        },
    }
    (SITE_DATA / "site-data.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    js = "window.AI4S_DATA = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n"
    (SITE_DATA / "site-data.js").write_text(js, encoding="utf-8")
    print(f"Wrote site payload: {len(json.dumps(payload, ensure_ascii=False)):,} characters")


if __name__ == "__main__":
    main()
