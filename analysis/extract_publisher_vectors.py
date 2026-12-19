"""Audit Figure 1 digitisation directly from the publisher's vector PDF.

This optional script is not run by the default pipeline because the source PDF
is not redistributed. Place the open-access publisher PDF at ``work/paper/main.pdf``
(or pass ``--pdf``) and run it to verify the committed derived CSV files.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pymupdf


COLORS = {"green": (0.0, 0.57647, 0.0), "yellow": (0.92941, 0.77647, 0.41177), "white": (1.0, 1.0, 1.0)}


def _write_csv(path: Path, rows: list[dict]) -> None:
    import csv

    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def extract(pdf: Path, output: Path) -> dict[str, int]:
    page = pymupdf.open(pdf)[2]
    drawings = page.get_drawings()
    bars: list[dict] = []
    for drawing in drawings:
        fill = drawing.get("fill")
        rect = drawing["rect"]
        if not fill:
            continue
        colour = next((name for name, rgb in COLORS.items() if all(abs(a - b) < 0.02 for a, b in zip(fill, rgb))), None)
        if not colour or rect.width < 2 or rect.height < 1:
            continue
        if 12.2 < rect.width < 12.5 and rect.y0 < 200:
            panel = "a"
        elif 5.6 < rect.width < 5.9 and 200 < rect.y0 < 340:
            panel = "b"
        elif 12.2 < rect.width < 12.5 and rect.y0 > 400:
            panel = "c"
        else:
            continue
        bars.append({"panel": panel, "color": colour, "x0": rect.x0, "x1": rect.x1, "y0": rect.y0, "y1": rect.y1, "h": rect.height})

    caps: list[dict] = []
    for drawing in drawings:
        for item in drawing.get("items", []):
            if item[0] != "l":
                continue
            a, b = item[1], item[2]
            if abs(a.y - b.y) < 0.02 and 2.5 < abs(a.x - b.x) < 3.1:
                caps.append({"xc": (a.x + b.x) / 2, "y": a.y})

    def upper_se(top_y: float, xc: float, scale: float) -> float:
        candidates = [(top_y - cap["y"]) / scale for cap in caps if abs(cap["xc"] - xc) < 0.7 and -0.05 <= top_y - cap["y"] <= 25]
        return round(max(candidates), 3) if candidates else 0.0

    # Panel a
    sites_a = ["GZL", "LC", "YL", "JX", "MC"]
    ranges_a = [(110, 180), (185, 250), (255, 315), (320, 385), (395, 455)]
    letters_a = {"GZL": ["b", "a", "a"], "LC": ["b", "a", "a"], "YL": ["b", "b", "a"], "JX": ["b", "a", "a"], "MC": ["c", "b", "a"]}
    scale_a = (181.764 - 64.199) / 10
    rows_a = []
    for site_index, (site, (lo, hi)) in enumerate(zip(sites_a, ranges_a)):
        subset = [bar for bar in bars if bar["panel"] == "a" and lo < bar["x0"] < hi]
        xs = sorted(set(round(bar["x0"], 2) for bar in subset))
        for treatment_index, (x, treatment) in enumerate(zip(xs, ["Control", "NPK", "NPKM"])):
            parts = [bar for bar in subset if round(bar["x0"], 2) == x]
            green = next(bar for bar in parts if bar["color"] == "green")
            yellow = next(bar for bar in parts if bar["color"] == "yellow")
            top = min(green["y0"], yellow["y0"])
            baseline = 181.764 if site_index < 3 else 181.553
            rows_a.append(
                {
                    "site": site,
                    "treatment": treatment,
                    "surface_connected_porosity_pct": round((green["y1"] - green["y0"]) / scale_a, 3),
                    "isolated_porosity_pct": round((yellow["y1"] - yellow["y0"]) / scale_a, 3),
                    "image_based_porosity_pct": round((baseline - top) / scale_a, 3),
                    "se_total_pct": upper_se(top, (green["x0"] + green["x1"]) / 2, scale_a),
                    "published_letter_total": letters_a[site][treatment_index],
                    "digitization": "vector geometry, Ding et al. (2025) Fig. 1a",
                }
            )
    _write_csv(output / "figure1_panel_a_digitized.csv", rows_a)

    # Panel b
    sites_b = ["GZL", "LC", "YL", "JX", "MC"]
    ranges_b = [(110, 190), (195, 275), (275, 350), (350, 430), (430, 515)]
    bins = ["<30", "30-100", ">100"]
    letters_b = {
        "GZL": {"<30": ["b", "a", "a"], "30-100": ["b", "a", "a"], ">100": ["a", "a", "a"]},
        "LC": {"<30": ["b", "a", "a"], "30-100": ["b", "a", "ab"], ">100": ["a", "a", "a"]},
        "YL": {"<30": ["b", "ab", "a"], "30-100": ["b", "ab", "a"], ">100": ["a", "a", "a"]},
        "JX": {"<30": ["b", "a", "a"], "30-100": ["b", "a", "a"], ">100": ["b", "a", "a"]},
        "MC": {"<30": ["b", "a", "a"], "30-100": ["c", "b", "a"], ">100": ["b", "b", "a"]},
    }
    scale_b = (336.39 - 226.29) / 7.5
    rows_b = []
    for site, (lo, hi) in zip(sites_b, ranges_b):
        subset = [bar for bar in bars if bar["panel"] == "b" and lo < bar["x0"] < hi]
        for treatment_index, (treatment, colour) in enumerate([("Control", "white"), ("NPK", "yellow"), ("NPKM", "green")]):
            treatment_bars = sorted([bar for bar in subset if bar["color"] == colour], key=lambda bar: bar["x0"])
            for size_index, bar in enumerate(treatment_bars):
                rows_b.append(
                    {
                        "site": site,
                        "treatment": treatment,
                        "size_class_um": bins[size_index],
                        "porosity_pct": round(bar["h"] / scale_b, 3),
                        "se_pct": upper_se(bar["y0"], (bar["x0"] + bar["x1"]) / 2, scale_b),
                        "published_letter": letters_b[site][bins[size_index]][treatment_index],
                        "digitization": "vector geometry, Ding et al. (2025) Fig. 1b",
                    }
                )
    _write_csv(output / "figure1_panel_b_digitized.csv", rows_b)

    # Panel c
    sites_c = ["GZL", "LC", "JX", "MC", "YL"]
    ranges_c = [(110, 190), (190, 260), (260, 332), (332, 404), (404, 480)]
    letters_c = {"GZL": ["a", "a", "a"], "LC": ["a", "b", "b"], "JX": ["a", "b", "b"], "MC": ["a", "a", "a"], "YL": ["a", "a", "a"]}
    scale_c = (493.29 - 375.40) / 240
    rows_c = []
    for site, (lo, hi) in zip(sites_c, ranges_c):
        subset = [bar for bar in bars if bar["panel"] == "c" and lo < bar["x0"] < hi]
        for treatment_index, (treatment, colour) in enumerate([("Control", "white"), ("NPK", "yellow"), ("NPKM", "green")]):
            bar = next(bar for bar in subset if bar["color"] == colour)
            rows_c.append(
                {
                    "site": site,
                    "treatment": treatment,
                    "distance_to_pores_um": round(bar["h"] / scale_c, 2),
                    "se_um": upper_se(bar["y0"], (bar["x0"] + bar["x1"]) / 2, scale_c),
                    "published_letter": letters_c[site][treatment_index],
                    "digitization": "vector geometry, Ding et al. (2025) Fig. 1c",
                }
            )
    _write_csv(output / "figure1_panel_c_digitized.csv", rows_c)
    return {"panel_a": len(rows_a), "panel_b": len(rows_b), "panel_c": len(rows_c)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", default="work/paper/main.pdf", help="Path to Ding et al. (2025) publisher PDF")
    parser.add_argument("--output-dir", default="data", help="Directory for the three derived CSV files")
    args = parser.parse_args()
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    counts = extract(Path(args.pdf), output)
    print(json.dumps(counts, indent=2))


if __name__ == "__main__":
    main()
