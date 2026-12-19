"""End-to-end integrity checks for data, figures, SKILL, report and Pages package."""

from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import ndimage as ndi


ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    checks: list[dict] = []

    def add(name: str, passed: bool, detail: str = "") -> None:
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    # Data contracts
    try:
        a = pd.read_csv(ROOT / "data/figure1_panel_a_digitized.csv")
        b = pd.read_csv(ROOT / "data/figure1_panel_b_digitized.csv")
        c = pd.read_csv(ROOT / "data/figure1_panel_c_digitized.csv")
        t1 = pd.read_csv(ROOT / "data/table1_ding2025.csv")
        add("benchmark_row_counts", (len(a), len(b), len(c), len(t1)) == (15, 45, 15, 15), f"{len(a)}, {len(b)}, {len(c)}, {len(t1)}")
        add("benchmark_no_missing_values", not any(frame.isna().any().any() for frame in [a, b, c, t1]))
        add("panel_a_stack_consistency", float(np.max(np.abs(a.surface_connected_porosity_pct + a.isolated_porosity_pct - a.image_based_porosity_pct))) < 0.006)
        cp = t1.connection_probability
        add("table1_connection_probability_bounds", bool(((cp >= 0) & (cp <= 1)).all()), f"range=[{cp.min():.2f}, {cp.max():.2f}]")
    except Exception as exc:
        add("benchmark_data_load", False, str(exc))

    # Critically check the two narrative percentage reductions.
    try:
        for site, expected in [("LC", 30.5), ("JX", 28.1)]:
            ck = float(c[(c.site == site) & (c.treatment == "Control")].distance_to_pores_um.iloc[0])
            organic = float(c[(c.site == site) & (c.treatment == "NPKM")].distance_to_pores_um.iloc[0])
            reduction = (ck - organic) / ck * 100
            add(f"distance_reduction_{site}", abs(reduction - expected) < 0.25, f"{reduction:.2f}% vs published ~{expected}%")
    except Exception as exc:
        add("distance_reduction_check", False, str(exc))

    # Published claims and benchmark JSON
    try:
        result = json.loads((ROOT / "derived/benchmark_results.json").read_text(encoding="utf-8"))
        statuses = [x["status"] for x in result["summary"]["published_claim_checks"]]
        add("claim_checks_all_verified", all(s in {"verified", "verified-summary"} for s in statuses), f"{statuses}")
        cp_check = next(x for x in result["summary"]["published_claim_checks"] if "connection probability" in x["claim"])
        add("jx_cp_nuance_recorded", "0.24 ab" in cp_check.get("finding", "") and "0.07 b" in cp_check.get("finding", ""))
        add("replicate_limitation_recorded", "HTTP 403" in result["provenance"]["replicates"])
    except Exception as exc:
        add("benchmark_result_load", False, str(exc))

    # Recompute phantom metrics from the archive and compare to saved output.
    try:
        from pore_metrics import compute_pore_metrics

        archive = np.load(ROOT / "data/pn_benchmark_phantoms.npz")
        saved = pd.read_csv(ROOT / "derived/pn_benchmark_metrics.csv").set_index("treatment")
        spacing = float(archive["spacing_um"])
        fresh = {}
        for treatment in ["CK", "NPK", "NPKM"]:
            mask = archive[treatment].astype(bool)
            metrics, _, labels = compute_pore_metrics(mask, spacing, connectivity=1)
            fresh[treatment] = metrics
            labels2, n = ndi.label(mask)
            sizes = np.bincount(labels2.ravel())[1:]
            cp_independent = float(np.sum(sizes.astype(float) ** 2) / sizes.sum() ** 2)
            add(f"cp_formula_{treatment}", abs(cp_independent - metrics.connection_probability) < 1e-12)
            add(f"metrics_reproducible_{treatment}", abs(metrics.porosity - float(saved.loc[treatment, "porosity"])) < 1e-12)
        add("cp_bounds_all", all(0 <= m.connection_probability <= 1 for m in fresh.values()))
        add("npk_lowest_ci", fresh["NPK"].connected_to_isolated_ratio < min(fresh["CK"].connected_to_isolated_ratio, fresh["NPKM"].connected_to_isolated_ratio))
        add("npkm_most_complex", fresh["NPKM"].junction_nodes > max(fresh["CK"].junction_nodes, fresh["NPK"].junction_nodes) and fresh["NPKM"].cycle_rank > max(fresh["CK"].cycle_rank, fresh["NPK"].cycle_rank))
        validation = json.loads((ROOT / "derived/pn_demo_validation.json").read_text(encoding="utf-8"))
        add("pn_validation_all_true", all(validation.values()), json.dumps(validation))
    except Exception as exc:
        add("phantom_recompute", False, str(exc))

    # Manifest runner output
    try:
        ct = pd.read_csv(ROOT / "derived/ct_user_results/ct_metrics.csv")
        ct_qa = json.loads((ROOT / "derived/ct_user_results/ct_qa.json").read_text(encoding="utf-8"))
        add("ct_manifest_runner", len(ct) == 3 and all(v["passed"] for v in ct_qa.values()), f"rows={len(ct)}")
        add("ct_manifest_synthetic_labels", bool((ct.provenance == "synthetic").all()))
    except Exception as exc:
        add("ct_manifest_runner", False, str(exc))

    # Skill contract and mirror
    try:
        canonical = ROOT / "skills/soil-ct-fertilization-pore-network/SKILL.md"
        mirror = ROOT / ".agents/skills/soil-ct-fertilization-pore-network/SKILL.md"
        text = canonical.read_text(encoding="utf-8")
        front = text.split("---", 2)[1]
        add("skill_frontmatter", "name: soil-ct-fertilization-pore-network" in front and "description:" in front)
        add("skill_official_mirror", mirror.exists() and mirror.read_bytes() == canonical.read_bytes())
        add("skill_required_sections", all(term in text for term in ["Outcome", "Input contract", "Workflow", "Quality-check", "Required outputs"]))
        for resource in ["references/input-schema.md", "references/method-notes.md", "references/statistical-guardrails.md", "scripts/run_workflow.py"]:
            add(f"skill_resource_{Path(resource).stem}", (canonical.parent / resource).exists())
    except Exception as exc:
        add("skill_contract", False, str(exc))

    # Site and Pages checks
    required_site = [
        "site/index.html",
        "site/assets/styles.css",
        "site/assets/app.js",
        "site/data/site-data.js",
        "site/assets/figures/fig1a_reproduction.png",
        "site/assets/figures/fig1b_reproduction.png",
        "site/assets/figures/fig1c_reproduction.png",
        "site/assets/figures/table1_heatmaps.png",
        "site/assets/figures/pn_phantom_projections.png",
        "site/assets/figures/pn_voxel_metrics.png",
        "site/assets/figures/pn_graph_metrics.png",
        "site/assets/figures/pn_network_graphs.png",
    ]
    missing_site = [p for p in required_site if not (ROOT / p).exists() or (ROOT / p).stat().st_size == 0]
    add("site_assets_complete", not missing_site, f"missing={missing_site}")
    try:
        html_text = (ROOT / "site/index.html").read_text(encoding="utf-8")
        refs = re.findall(r'(?:src|href)=["\']([^"\']+)["\']', html_text)
        local_refs = [r for r in refs if not r.startswith(("#", "http://", "https://", "data:"))]
        missing_refs = [r for r in local_refs if not (ROOT / "site" / r.split("#", 1)[0]).exists()]
        add("site_local_links_exist", not missing_refs, f"missing={missing_refs}")
    except Exception as exc:
        add("site_local_links_exist", False, str(exc))
    try:
        js = (ROOT / "site/data/site-data.js").read_text(encoding="utf-8")
        payload = json.loads(js.removeprefix("window.AI4S_DATA = ").removesuffix(";\n"))
        add("site_data_json_parse", len(payload["panel_b"]) == 45 and len(payload["pn"]["metrics"]) == 3)
        notes_text = " ".join(payload["provenance"]["notes"]).lower()
        add("site_provenance_payload", "source experimental replicates" in notes_text and "http 403" in notes_text)
    except Exception as exc:
        add("site_data_json_parse", False, str(exc))

    workflow = ROOT / ".github/workflows/pages.yml"
    if workflow.exists():
        wf = workflow.read_text(encoding="utf-8")
        add("pages_workflow_actions", all(token in wf for token in ["actions/configure-pages@v5", "actions/upload-pages-artifact@v4", "actions/deploy-pages@v4", "pages: write", "id-token: write"]))
    else:
        add("pages_workflow_actions", False, "workflow missing")

    passed = all(item["passed"] for item in checks)
    report = {"passed": passed, "n_checks": len(checks), "n_passed": sum(x["passed"] for x in checks), "checks": checks}
    (ROOT / "derived/qa_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"passed": passed, "n_checks": len(checks), "n_passed": report["n_passed"], "failed": [x["name"] for x in checks if not x["passed"]]}, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
