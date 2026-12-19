#!/usr/bin/env python3
"""Entry point for the project skill's reproducible workflow."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


def find_project_root(explicit: str | None) -> Path:
    if explicit:
        return Path(explicit).resolve()
    here = Path(__file__).resolve()
    for candidate in [here.parents[3], here.parents[4], *here.parents]:
        if (candidate / "analysis" / "run_pipeline.py").exists():
            return candidate.resolve()
    raise SystemExit("Could not find project root; pass --project-root")


def run(cmd: list[str], cwd: Path) -> dict:
    started = datetime.now(timezone.utc)
    proc = subprocess.run(cmd, cwd=cwd, text=True, capture_output=True)
    ended = datetime.now(timezone.utc)
    record = {
        "command": cmd,
        "cwd": str(cwd),
        "started_utc": started.isoformat(),
        "ended_utc": ended.isoformat(),
        "returncode": proc.returncode,
        "stdout_tail": proc.stdout[-1800:],
        "stderr_tail": proc.stderr[-1800:],
    }
    if proc.returncode != 0:
        print(proc.stdout)
        print(proc.stderr, file=sys.stderr)
        raise SystemExit(proc.returncode)
    return record


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", help="Project root override")
    parser.add_argument("--demo", action="store_true", help="Regenerate the complete benchmark and static report")
    parser.add_argument("--ct-manifest", help="Run quantitative metrics on a measured/synthetic CT manifest")
    parser.add_argument("--output-dir", default="derived/ct_user_results", help="Output directory for manifest analysis")
    args = parser.parse_args()
    if not args.demo and not args.ct_manifest:
        parser.error("choose --demo and/or --ct-manifest")

    root = find_project_root(args.project_root)
    commands: list[list[str]] = []
    if args.demo:
        commands.extend(
            [
                [sys.executable, "analysis/generate_phantoms.py"],
                [sys.executable, "analysis/reproduce_ding2025.py"],
                [sys.executable, "analysis/analyze_pn_demo.py"],
                [sys.executable, "analysis/build_site_data.py"],
                [sys.executable, "analysis/validate_project.py"],
            ]
        )
    if args.ct_manifest:
        commands.append(
            [
                sys.executable,
                "analysis/run_ct_manifest.py",
                "--manifest",
                args.ct_manifest,
                "--output-dir",
                args.output_dir,
            ]
        )

    records = [run(cmd, root) for cmd in commands]
    log_dir = root / "logs"
    log_dir.mkdir(exist_ok=True)
    payload = {
        "skill": "soil-ct-fertilization-pore-network",
        "skill_path": str(Path(__file__).resolve().parents[1]).replace("\\", "/"),
        "invocation": "explicit custom skill workflow run",
        "project_root": str(root),
        "completed_utc": datetime.now(timezone.utc).isoformat(),
        "steps": records,
    }
    (log_dir / "workflow_invocation.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Workflow completed: {len(records)} steps; log={log_dir / 'workflow_invocation.json'}")


if __name__ == "__main__":
    main()
