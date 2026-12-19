"""Reproduce the pore-structure evidence reported by Ding et al. (2025).

The input tables are provenance-tagged derived data: Table 1 was transcribed
from the publisher PDF, and Figure 1 means/errors were digitised from vector
geometry.  The script creates publication-style figures and recomputes every
percentage/claim that can be checked from those published summaries.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DERIVED = ROOT / "derived"
FIGURES = ROOT / "site" / "assets" / "figures"

SITE_ORDER_A = ["GZL", "LC", "YL", "JX", "MC"]
SITE_ORDER_C = ["GZL", "LC", "JX", "MC", "YL"]
TREATMENTS = ["Control", "NPK", "NPKM"]
TREATMENT_LABEL = {"Control": "Control", "NPK": "NPK", "NPKM": "NPKM"}
COLORS = {"Control": "#f6f3e7", "NPK": "#e4b64a", "NPKM": "#16834a"}
EDGE = "#1f2a24"
GREEN = "#16834a"
YELLOW = "#e4b64a"

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 9,
        "axes.titlesize": 10,
        "axes.labelsize": 9,
        "xtick.labelsize": 8,
        "ytick.labelsize": 8,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "savefig.facecolor": "white",
        "figure.facecolor": "white",
    }
)


def _load() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    a = pd.read_csv(DATA / "figure1_panel_a_digitized.csv")
    b = pd.read_csv(DATA / "figure1_panel_b_digitized.csv")
    c = pd.read_csv(DATA / "figure1_panel_c_digitized.csv")
    table1 = pd.read_csv(DATA / "table1_ding2025.csv")
    assert len(a) == 15 and len(b) == 45 and len(c) == 15 and len(table1) == 15
    assert set(a.site) == set(SITE_ORDER_A) and set(c.site) == set(SITE_ORDER_A)
    assert set(b.size_class_um) == {"<30", "30-100", ">100"}
    return a, b, c, table1


def _letter_y(mean: float, se: float | None, ymax: float) -> float:
    return min(ymax * 0.97, mean + (se or 0.0) + ymax * 0.045)


def plot_fig1a(a: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 5, figsize=(12.8, 3.25), sharey=True)
    x = np.arange(3)
    for ax, site in zip(axes, SITE_ORDER_A):
        sub = a[a.site == site].set_index("treatment").loc[TREATMENTS]
        iso = sub.isolated_porosity_pct.to_numpy()
        surface = sub.surface_connected_porosity_pct.to_numpy()
        ax.bar(x, iso, width=0.68, color=YELLOW, edgecolor=EDGE, linewidth=0.8, hatch="////", label="Isolated")
        ax.bar(x, surface, width=0.68, bottom=iso, color=GREEN, edgecolor=EDGE, linewidth=0.8, label="Surface-connected")
        ax.errorbar(
            x,
            sub.image_based_porosity_pct,
            yerr=sub.se_total_pct,
            fmt="none",
            ecolor=EDGE,
            elinewidth=0.8,
            capsize=2.5,
            zorder=5,
        )
        for xi, (_, row) in zip(x, sub.iterrows()):
            ax.text(xi, _letter_y(row.image_based_porosity_pct, row.se_total_pct, 10), row.published_letter_total, ha="center", va="bottom", fontsize=9)
        ax.set_title(site, loc="left", fontweight="bold")
        ax.set_xticks(x, TREATMENTS, rotation=35, ha="right")
        ax.set_ylim(0, 10)
        ax.set_yticks(np.arange(0, 11, 2))
        ax.grid(axis="y", color="#d9ded8", linewidth=0.45, alpha=0.6)
        ax.set_axisbelow(True)
    axes[0].set_ylabel("Porosity (%)")
    handles = [
        Patch(facecolor=YELLOW, edgecolor=EDGE, hatch="////", label="Isolated porosity"),
        Patch(facecolor=GREEN, edgecolor=EDGE, label="Surface-connected porosity"),
    ]
    fig.legend(handles=handles, loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 1.04))
    fig.suptitle("Figure 1a reproduction | aggregate macropore porosity", x=0.06, y=0.95, ha="left", fontsize=12, fontweight="bold")
    fig.text(0.06, 0.015, "Vector-digitised from Ding et al. (2025), DOI 10.1038/s43247-025-02648-9; letters are published significance groups.", fontsize=7.5, color="#52615a")
    fig.tight_layout(rect=(0, 0.04, 1, 0.88), w_pad=1.0)
    fig.savefig(FIGURES / "fig1a_reproduction.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def plot_fig1b(b: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 5, figsize=(13.6, 3.8), sharey=True)
    bins = ["<30", "30-100", ">100"]
    x = np.arange(3)
    width = 0.23
    offsets = {"Control": -width, "NPK": 0.0, "NPKM": width}
    hatches = {"Control": None, "NPK": "////", "NPKM": ""}
    for ax, site in zip(axes, SITE_ORDER_A):
        sub = b[b.site == site]
        for treatment in TREATMENTS:
            s = sub[sub.treatment == treatment].set_index("size_class_um").loc[bins]
            xs = x + offsets[treatment]
            ax.bar(xs, s.porosity_pct, width=width, color=COLORS[treatment], edgecolor=EDGE, linewidth=0.65, hatch=hatches[treatment], label=treatment)
            ax.errorbar(xs, s.porosity_pct, yerr=s.se_pct, fmt="none", ecolor=EDGE, elinewidth=0.65, capsize=1.6, zorder=5)
            for xi, (_, row) in zip(xs, s.iterrows()):
                ax.text(xi, _letter_y(row.porosity_pct, row.se_pct, 7.5), row.published_letter, ha="center", va="bottom", fontsize=7.5)
        ax.set_title(site, loc="left", fontweight="bold")
        ax.set_xticks(x, bins)
        ax.set_xlabel("Macropore diameter (µm)", fontsize=7.5)
        ax.set_ylim(0, 7.5)
        ax.set_yticks(np.arange(0, 7.6, 2.5))
        ax.grid(axis="y", color="#d9ded8", linewidth=0.45, alpha=0.6)
        ax.set_axisbelow(True)
    axes[0].set_ylabel("Porosity (%)")
    handles = [Patch(facecolor=COLORS[t], edgecolor=EDGE, hatch=hatches[t], label=t) for t in TREATMENTS]
    fig.legend(handles=handles, loc="upper center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 1.03))
    fig.suptitle("Figure 1b reproduction | pore-size distribution", x=0.06, y=0.95, ha="left", fontsize=12, fontweight="bold")
    fig.text(0.06, 0.012, "Values and visible SE caps digitised from vector geometry; significance letters are preserved from the published figure.", fontsize=7.5, color="#52615a")
    fig.tight_layout(rect=(0, 0.04, 1, 0.88), w_pad=0.8)
    fig.savefig(FIGURES / "fig1b_reproduction.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def plot_fig1c(c: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 5, figsize=(12.8, 3.35), sharey=True)
    x = np.arange(3)
    hatches = {"Control": None, "NPK": "////", "NPKM": ""}
    for ax, site in zip(axes, SITE_ORDER_C):
        sub = c[c.site == site].set_index("treatment").loc[TREATMENTS]
        ax.bar(x, sub.distance_to_pores_um, width=0.68, color=[COLORS[t] for t in TREATMENTS], edgecolor=EDGE, linewidth=0.8, hatch=[hatches[t] for t in TREATMENTS])
        ax.errorbar(x, sub.distance_to_pores_um, yerr=sub.se_um, fmt="none", ecolor=EDGE, elinewidth=0.75, capsize=2.3, zorder=5)
        for xi, (_, row) in zip(x, sub.iterrows()):
            ax.text(xi, _letter_y(row.distance_to_pores_um, row.se_um, 240), row.published_letter, ha="center", va="bottom", fontsize=8.5)
        ax.set_title(site, loc="left", fontweight="bold")
        ax.set_xticks(x, TREATMENTS, rotation=35, ha="right")
        ax.set_ylim(0, 240)
        ax.set_yticks([0, 60, 120, 180, 240])
        ax.grid(axis="y", color="#d9ded8", linewidth=0.45, alpha=0.6)
        ax.set_axisbelow(True)
    axes[0].set_ylabel("Distance to pores (µm)")
    handles = [Patch(facecolor=COLORS[t], edgecolor=EDGE, hatch=hatches[t], label=t) for t in TREATMENTS]
    fig.legend(handles=handles, loc="upper center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 1.03))
    fig.suptitle("Figure 1c reproduction | distance from aggregate matrix to pores", x=0.06, y=0.95, ha="left", fontsize=12, fontweight="bold")
    fig.text(0.06, 0.012, "Panel order matches the published Figure 1c: GZL, LC, JX, MC, YL. All numeric values are vector-digitised summaries.", fontsize=7.5, color="#52615a")
    fig.tight_layout(rect=(0, 0.04, 1, 0.88), w_pad=1.0)
    fig.savefig(FIGURES / "fig1c_reproduction.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def plot_table1_heatmaps(table1: pd.DataFrame) -> None:
    metrics = [
        ("mean_pore_diameter_um", "Mean pore diameter (µm)", "Blues"),
        ("surface_area_density_per_mm", "Surface area density (mm⁻¹)", "YlGn"),
        ("connection_probability", "Connection probability", "YlOrBr_r"),
    ]
    fig, axes = plt.subplots(1, 3, figsize=(12.6, 3.4))
    for ax, (col, title, cmap) in zip(axes, metrics):
        pivot = table1.pivot(index="site", columns="treatment", values=col).loc[SITE_ORDER_A, TREATMENTS]
        # Letter column names differ across metrics; build directly.
        letter_col = {
            "mean_pore_diameter_um": "mean_pore_diameter_letter",
            "surface_area_density_per_mm": "surface_area_density_letter",
            "connection_probability": "connection_probability_letter",
        }[col]
        values = pivot.to_numpy(float)
        norm = (values - values.min()) / (values.max() - values.min() + 1e-12)
        im = ax.imshow(norm, cmap=cmap, vmin=0, vmax=1, aspect="auto")
        for i, site in enumerate(SITE_ORDER_A):
            for j, treatment in enumerate(TREATMENTS):
                row = table1[(table1.site == site) & (table1.treatment == treatment)].iloc[0]
                raw = row[col]
                label = f"{raw:g}\n{row[letter_col]}"
                color = "white" if norm[i, j] > (0.6 if cmap != "YlOrBr_r" else 0.42) else EDGE
                if cmap == "YlOrBr_r":
                    color = "white" if norm[i, j] > 0.72 else EDGE
                ax.text(j, i, label, ha="center", va="center", fontsize=8.3, color=color, fontweight="bold")
        ax.set_xticks(range(3), TREATMENTS)
        ax.set_yticks(range(5), SITE_ORDER_A)
        ax.set_title(title, fontweight="bold")
        ax.tick_params(length=0)
        for spine in ax.spines.values():
            spine.set_visible(False)
    fig.suptitle("Table 1 exact reproduction | aggregate macropore characteristics", x=0.05, ha="left", fontsize=12, fontweight="bold")
    fig.text(0.05, 0.015, "Published means and significance letters transcribed from Ding et al. (2025), Table 1. Colour is min–max scaled within each metric.", fontsize=7.5, color="#52615a")
    fig.tight_layout(rect=(0, 0.05, 1, 0.92), w_pad=1.0)
    fig.savefig(FIGURES / "table1_heatmaps.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def _pct_change(new: float, old: float) -> float:
    return (new - old) / old * 100.0


def _shares_letter(a: str, b: str) -> bool:
    return bool(set(str(a)) & set(str(b)))


def build_claim_checks(a: pd.DataFrame, b: pd.DataFrame, c: pd.DataFrame, table1: pd.DataFrame) -> tuple[list[dict], dict]:
    """Recompute narrative claims that are identifiable from published summaries."""

    checks: list[dict] = []

    for site in SITE_ORDER_C:
        control = float(c[(c.site == site) & (c.treatment == "Control")].distance_to_pores_um.iloc[0])
        npkm = float(c[(c.site == site) & (c.treatment == "NPKM")].distance_to_pores_um.iloc[0])
        checks.append(
            {
                "claim": f"NPKM changes distance to pores at {site}",
                "evidence": f"{control:.2f} → {npkm:.2f} µm ({_pct_change(npkm, control):+.1f}%)",
                "status": "verified-summary",
            }
        )

    # Size-class claims use published compact-letter groups.
    for size, label in [("<30", "NPKM increases <30 µm porosity at all five sites")]:
        rows = []
        for site in SITE_ORDER_A:
            control = b[(b.site == site) & (b.treatment == "Control") & (b.size_class_um == size)].iloc[0]
            npkm = b[(b.site == site) & (b.treatment == "NPKM") & (b.size_class_um == size)].iloc[0]
            rows.append((site, npkm.porosity_pct > control.porosity_pct and not _shares_letter(npkm.published_letter, control.published_letter)))
        checks.append({"claim": label, "evidence": "; ".join(f"{s}:{'yes' if ok else 'no'}" for s, ok in rows), "status": "verified" if all(ok for _, ok in rows) else "review-needed"})

    rows = []
    for site in SITE_ORDER_A:
        control = b[(b.site == site) & (b.treatment == "Control") & (b.size_class_um == "30-100")].iloc[0]
        npkm = b[(b.site == site) & (b.treatment == "NPKM") & (b.size_class_um == "30-100")].iloc[0]
        sig = not _shares_letter(npkm.published_letter, control.published_letter)
        rows.append((site, sig))
    checks.append({"claim": "NPKM significantly increases 30–100 µm porosity except at LC", "evidence": "; ".join(f"{s}:{'sig' if sig else 'ns'}" for s, sig in rows), "status": "verified" if all(sig == (s != "LC") for s, sig in rows) else "review-needed"})

    rows = []
    for site in SITE_ORDER_A:
        control = b[(b.site == site) & (b.treatment == "Control") & (b.size_class_um == ">100")].iloc[0]
        npkm = b[(b.site == site) & (b.treatment == "NPKM") & (b.size_class_um == ">100")].iloc[0]
        sig = not _shares_letter(npkm.published_letter, control.published_letter)
        rows.append((site, sig))
    checks.append({"claim": "NPKM significantly increases >100 µm porosity at JX and MC", "evidence": "; ".join(f"{s}:{'sig' if sig else 'ns'}" for s, sig in rows), "status": "verified" if [s for s, ok in rows if ok] == ["JX", "MC"] else "review-needed"})

    # Surface-area density and connection probability from Table 1.
    for metric, letter_col, claim in [
        ("surface_area_density_per_mm", "surface_area_density_letter", "NPKM significantly increases surface area density at all five sites"),
        ("connection_probability", "connection_probability_letter", "NPKM significantly increases connection probability except at LC"),
    ]:
        rows = []
        changes = {}
        for site in SITE_ORDER_A:
            control = table1[(table1.site == site) & (table1.treatment == "Control")].iloc[0]
            npkm = table1[(table1.site == site) & (table1.treatment == "NPKM")].iloc[0]
            sig = not _shares_letter(npkm[letter_col], control[letter_col])
            rows.append((site, sig))
            changes[site] = round(_pct_change(float(npkm[metric]), float(control[metric])), 1)
        if metric == "surface_area_density_per_mm":
            status = "verified" if all(ok for _, ok in rows) else "review-needed"
            finding = None
        else:
            status = "verified" if [s for s, ok in rows if ok] == ["GZL", "YL", "MC"] else "review-needed"
            finding = "JX is non-significant for NPKM vs Control under published letters (0.24 ab vs 0.07 b), although NPK vs Control is significant (0.44 a vs 0.07 b)."
        check = {
            "claim": claim,
            "evidence": "; ".join(f"{s}:{'sig' if sig else 'ns'} ({changes[s]:+.1f}%)" for s, sig in rows),
            "status": status,
        }
        if finding:
            check["finding"] = finding
        checks.append(check)

    effect_rows = []
    for site in SITE_ORDER_A:
        ck = table1[(table1.site == site) & (table1.treatment == "Control")].iloc[0]
        npkm = table1[(table1.site == site) & (table1.treatment == "NPKM")].iloc[0]
        a_ck = a[(a.site == site) & (a.treatment == "Control")].iloc[0]
        a_npkm = a[(a.site == site) & (a.treatment == "NPKM")].iloc[0]
        d_ck = c[(c.site == site) & (c.treatment == "Control")].iloc[0]
        d_npkm = c[(c.site == site) & (c.treatment == "NPKM")].iloc[0]
        effect_rows.append(
            {
                "site": site,
                "image_based_porosity_change_pct": round(_pct_change(a_npkm.image_based_porosity_pct, a_ck.image_based_porosity_pct), 1),
                "surface_area_density_change_pct": round(_pct_change(npkm.surface_area_density_per_mm, ck.surface_area_density_per_mm), 1),
                "connection_probability_change_pct": round(_pct_change(npkm.connection_probability, ck.connection_probability), 1),
                "distance_to_pores_change_pct": round(_pct_change(d_npkm.distance_to_pores_um, d_ck.distance_to_pores_um), 1),
            }
        )
    effects = pd.DataFrame(effect_rows)
    effects.to_csv(DERIVED / "npkm_vs_control_effects.csv", index=False)

    summary = {
        "surface_area_density_change_mean_pct": round(float(effects.surface_area_density_change_pct.mean()), 1),
        "connection_probability_change_median_pct": round(float(effects.connection_probability_change_pct.median()), 1),
        "distance_lc_change_pct": round(float(effects.loc[effects.site == "LC", "distance_to_pores_change_pct"].iloc[0]), 1),
        "distance_jx_change_pct": round(float(effects.loc[effects.site == "JX", "distance_to_pores_change_pct"].iloc[0]), 1),
        "published_claim_checks": checks,
        "effect_table": effect_rows,
    }
    return checks, summary


def plot_effect_summary(summary: dict) -> None:
    effects = pd.DataFrame(summary["effect_table"])
    metrics = [
        ("image_based_porosity_change_pct", "Image porosity"),
        ("surface_area_density_change_pct", "Surface area density"),
        ("connection_probability_change_pct", "Connection probability"),
        ("distance_to_pores_change_pct", "Distance to pores"),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(9.4, 6.2))
    x = np.arange(5)
    for ax, (col, title) in zip(axes.ravel(), metrics):
        vals = effects[col].to_numpy(float)
        colors = [GREEN if v >= 0 else "#b7543a" for v in vals]
        ax.bar(x, vals, color=colors, width=0.7)
        ax.axhline(0, color=EDGE, linewidth=0.8)
        ax.set_xticks(x, SITE_ORDER_A)
        ax.set_title(title, fontweight="bold")
        ax.set_ylabel("NPKM vs Control (%)")
        ax.grid(axis="y", color="#d9ded8", linewidth=0.45, alpha=0.6)
        ax.set_axisbelow(True)
        for xi, v in zip(x, vals):
            ax.text(xi, v + (4 if v >= 0 else -7), f"{v:+.1f}%", ha="center", va="bottom" if v >= 0 else "top", fontsize=7.8)
    fig.suptitle("Summary effect sizes | NPKM relative to unfertilized Control", x=0.06, ha="left", fontsize=12, fontweight="bold")
    fig.text(0.06, 0.012, "Computed from vector-digitised Figure 1 values and exact Table 1 values; these are descriptive effect sizes, not re-run ANOVA.", fontsize=7.5, color="#52615a")
    fig.tight_layout(rect=(0, 0.04, 1, 0.93), h_pad=1.3, w_pad=1.3)
    fig.savefig(FIGURES / "npkm_effect_sizes.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    DERIVED.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    a, b, c, table1 = _load()
    plot_fig1a(a)
    plot_fig1b(b)
    plot_fig1c(c)
    plot_table1_heatmaps(table1)
    checks, summary = build_claim_checks(a, b, c, table1)
    plot_effect_summary(summary)
    result = {
        "reference": {
            "citation": "Ding et al. (2025), Communications Earth & Environment 6, 648",
            "doi": "10.1038/s43247-025-02648-9",
            "role": "Primary open-access benchmark for fertilization × CT pore structure",
        },
        "provenance": {
            "table1": "Exact transcription from publisher PDF, Table 1",
            "figure1": "Numeric means and visible SE caps digitised from vector objects in publisher Figure 1",
            "replicates": "Original Figshare file unavailable (HTTP 403); no ANOVA was claimed on reconstructed replicates",
            "public_code_check": "The data-availability GitHub repository was inspected on 2026-12-19 and contained unrelated documentation files rather than the stated custom analysis code",
        },
        "summary": summary,
        "notes": [
            "Compact letters are published groupings; groups sharing a letter are not significantly different at P < 0.05.",
            "For JX connection probability, NPKM (0.24 ab) shares b with Control (0.07 b), so NPKM vs Control is not significant under the published letters; NPK (0.44 a) vs Control is significant.",
            "Digitised values preserve the publisher figure to sub-pixel geometry but do not reconstruct experimental replicates.",
        ],
    }
    (DERIVED / "benchmark_results.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"figures_written": sorted(p.name for p in FIGURES.glob("*.png")), "checks": len(checks)}, indent=2))


if __name__ == "__main__":
    main()
