---
name: soil-ct-fertilization-pore-network
description: Analyze soil X-ray CT pore networks from fertilization experiments, reproduce Ding et al. (2025) published pore-structure evidence, and run 3-D connected/isolated porosity and pore-throat graph metrics. Use for binary or labelled CT volumes, fertilization treatment comparisons, and reproducible AI4S figures/reports; do not activate for soil chemistry without 3-D pore-space data.
metadata:
  short-description: Reproducible fertilization x soil-CT pore-network workflow
---

# Soil-CT fertilization pore-network workflow

## Outcome

Produce a traceable answer to: **how do fertilization regimes change soil pore volume, pore-size distribution, surface connectivity, and pore-network complexity?** The workflow separates three evidence tiers so that published evidence and demonstration data are never conflated:

1. **Published summaries** - exact numbers transcribed from an accessible publisher table (this project: Ding et al., 2025, Table 1).
2. **Vector-digitised figures** - means/errors reconstructed from the publisher's vector figure geometry, with published significance letters retained.
3. **Measured or synthetic 3-D volumes** - metrics computed directly from binary masks. Synthetic phantoms must be labelled `synthetic` in every table and figure.

Read [references/method-notes.md](references/method-notes.md) before interpreting connectivity or network complexity, [references/input-schema.md](references/input-schema.md) before loading user CT volumes, and [references/statistical-guardrails.md](references/statistical-guardrails.md) before running treatment statistics.

## Input contract

For measured CT data, require one isotropic binary pore mask per sample and a manifest containing `sample_id, site, treatment, replicate, file_path, spacing_um`. Treat the plot or physical core as the experimental unit; never use voxels as ANOVA replicates. Accept `.npy` (boolean/0-1) or `.npz` with a `pore` array. If source data are grayscale or anisotropic, segment and resample first, save the threshold/ROI/spacing steps in the manifest, and retain both versions.

For the built-in reproduction, the inputs are the provenance-tagged CSV files in `data/` and deterministic phantoms in `data/pn_benchmark_phantoms.npz`. The Figshare source linked by Ding et al. (2025) returned HTTP 403 during construction; therefore the project does **not** claim a re-run of the authors' ANOVA. Use the digitised summaries only for exact table/figure reproduction and descriptive checks.

## Workflow

1. **Validate provenance.** Record DOI, licence, access date, whether values are publisher-exact, vector-digitised, measured, or synthetic, and any inaccessible upstream data.
2. **Preprocess CT masks.** Confirm 3-D shape, isotropic spacing, binary values, bounded crop, and non-zero pore space. Preserve a preprocessing record; do not remove boundary-connected pores because surface connectivity depends on the chosen crop boundary.
3. **Compute voxel metrics.** Use 6-connectivity by default (report if 26-connectivity is used): total porosity, surface-connected porosity, isolated porosity, connected/isolated ratio, connection probability, component counts, mean distance-transform pore diameter, and interface surface-area density. Exact definitions are in [references/method-notes.md](references/method-notes.md).
4. **Build the pore-throat graph.** Skeletonise only the surface-connected pore mask. Collapse degree-2 chains into throats; voxels with degree not equal to 2 become nodes. Report node, throat, junction, endpoint, mean degree, and cycle rank. State that this compact graph is reproducible and lightweight; calibrated max-ball networks require production PNM software.
5. **Compare treatments.** For measured replicates, inspect assumptions, run one-way ANOVA with a stated post-hoc method (LSD only when reproducing the benchmark; otherwise prefer Tukey or Holm-adjusted contrasts), and fall back to Kruskal-Wallis when assumptions fail. Report effect sizes with uncertainty. Preserve published letters only when reproducing a published figure; do not invent letters from synthetic data.
6. **Plot and write.** Reproduce benchmark panels in the published style, label significance and evidence tier, then build the static report with interactive treatment/network views. Save machine-readable results under `derived/`, figures under `site/assets/figures/`, and the web report under `site/`.
7. **Quality-check.** Run `analysis/validate_project.py`. Fail the run when provenance is missing, a mask is invalid, connection probability falls outside its bounds, the synthetic benchmark invariants fail, figures/data are stale, or the Pages artifact lacks required files.

## Commands

From the project root:

```bash
python skills/soil-ct-fertilization-pore-network/scripts/run_workflow.py --demo
python analysis/run_ct_manifest.py --manifest data/template_ct_manifest.csv --output-dir derived/ct_user_results
python analysis/validate_project.py
```

`--demo` regenerates deterministic phantoms, reproduces Figure 1 and Table 1 summaries, builds figures/site data, and runs validation. `run_ct_manifest.py` runs the same pore-metric code on a user CT manifest.

## Required outputs

- `derived/benchmark_results.json`, `derived/npkm_vs_control_effects.csv`
- `derived/pn_benchmark_metrics.csv`, `derived/pn_benchmark_graphs.json`, `derived/pn_demo_validation.json`
- `derived/qa_report.json`, `logs/workflow_invocation.json`
- `site/index.html`, `site/assets/figures/*`, `site/data/site-data.js`
- For measured CT data: `ct_metrics.csv`, `ct_metrics.json`, `ct_graphs.json`, `ct_qa.json`

## Scientific boundaries

The benchmark establishes a fertilization-pore-structure association, not a universal causal law across soils. Yu et al. (2018) is the pore-network-method reference (`doi:10.1111/ejss.12513`); Ding et al. (2025) is the primary open-access figure/table benchmark (`doi:10.1038/s43247-025-02648-9`). Keep the distinction between aggregate-scale CT findings, synthetic phantoms, and any new field replicates explicit.

## Specification references

- OpenAI Codex Agent Skills: <https://developers.openai.com/codex/skills>
- GitHub Pages custom workflows: <https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages>
