"""Orchestrate the complete benchmark, static-site, and validation pipeline."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STEPS = [
    "analysis/generate_phantoms.py",
    "analysis/reproduce_ding2025.py",
    "analysis/analyze_pn_demo.py",
    "analysis/build_site_data.py",
]


def main() -> None:
    for step in STEPS:
        print(f"==> {step}")
        subprocess.run([sys.executable, step], cwd=ROOT, check=True)
    subprocess.run(
        [
            sys.executable,
            "analysis/run_ct_manifest.py",
            "--manifest",
            "data/template_ct_manifest.csv",
            "--output-dir",
            "derived/ct_user_results",
        ],
        cwd=ROOT,
        check=True,
    )
    subprocess.run([sys.executable, "analysis/validate_project.py"], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
