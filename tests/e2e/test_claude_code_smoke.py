"""End-to-end smoke test for Claude Code native dispatch loop.

Skipped unless RUN_E2E=1 is set.  Simulates a "host Claude Code agent" by
polling claude_code_dispatch.jsonl and writing fake completions so the CLI
can advance through INIT→DISCOVERY→DONE without a real claude binary.
"""

from __future__ import annotations

import csv
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(
    os.environ.get("RUN_E2E") != "1",
    reason="set RUN_E2E=1 to run e2e tests",
)

REPO = Path(__file__).resolve().parents[2]
CLI = REPO / "cli.py"

DEMO = REPO / "examples" / "radar"


def _selected(project_dir: Path):
    with (project_dir / "candidates.csv").open(encoding="utf-8", newline="") as stream:
        return [r for r in csv.DictReader(stream) if float(r["relevance_score"]) >= 4]


def _write_mock_analysis(project_dir: Path):
    notes = project_dir / "notes"
    notes.mkdir(exist_ok=True)
    matrix = ["paper_id,method,dataset,category"]
    for row in _selected(project_dir):
        key = row["paper_id"]
        (notes / f"{key}.md").write_text(
            f"---\npaper_id: {key}\ntitle: {row['title']}\n"
            f"relevance_score: {row['relevance_score']}\n---\n"
            f"Synthetic street example. {row['abstract_snippet']}\n", encoding="utf-8",
        )
        matrix.append(f"{key},comparison,demo,Streets")
    (project_dir / "matrix.csv").write_text("\n".join(matrix) + "\n", encoding="utf-8")


def _write_mock_review(project_dir: Path):
    review = [
        "# Synthetic smoke test", "## Taxonomy", "| Category | Dataset |",
        "| --- | --- |", "| Streets | Demo |", "## Detailed Analysis", "### Streets",
    ]
    entries = []
    for row in _selected(project_dir):
        key = row["paper_id"]
        review.append(f"Synthetic street example \\cite{{{key}}}. {row['abstract_snippet']}")
        entries.append(
            f"@misc{{{key}, title={{{row['title']}}}, "
            f"author={{{row['authors']}}}, year={{{row['year']}}}}}"
        )
    review.append("## References\nSee references.bib.")
    (project_dir / "review.md").write_text("\n".join(review), encoding="utf-8")
    (project_dir / "references.bib").write_text("\n".join(entries), encoding="utf-8")


def _fake_host(project_dir: Path, stop_event: threading.Event) -> None:
    """Simulates a Claude Code host: reads dispatch, writes completions."""
    dispatch_file = project_dir / "claude_code_dispatch.jsonl"
    comp_dir = project_dir / "claude_code_completions"
    processed: set[str] = set()

    while not stop_event.is_set():
        if not dispatch_file.exists():
            time.sleep(0.1)
            continue

        try:
            lines = dispatch_file.read_text(encoding="utf-8").splitlines()
        except OSError:
            time.sleep(0.1)
            continue

        for line in lines:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue

            handle = rec.get("handle", "")
            if not handle or handle in processed:
                continue
            processed.add(handle)

            agent_id = rec.get("agent_id", rec.get("subagent_type", ""))
            op = rec.get("op", "")

            if op != "agent":
                continue

            # Write fake output files depending on agent type
            if agent_id == "paper-scout":
                for filename in ("candidates.csv", "search_log.md"):
                    shutil.copyfile(DEMO / "current" / filename, project_dir / filename)
                output = "Wrote the synthetic search results."
            elif agent_id == "paper-analyzer":
                _write_mock_analysis(project_dir)
                output = "Wrote notes and matrix."
            elif agent_id == "review-lead" and "Write gap_report.md" in rec["task"]:
                (project_dir / "gap_report.md").write_text("coverage_score: 0.95\n")
                output = "Wrote gap report."
            elif agent_id == "review-lead":
                _write_mock_review(project_dir)
                output = "Wrote review and bibliography."
            elif agent_id == "verifier":
                # The engine runs its own deterministic checks after dispatch.
                output = "Ready for local verification."
            else:
                output = f"Unknown agent {agent_id}, returning empty."

            # Write completion file
            comp_dir.mkdir(parents=True, exist_ok=True)
            payload = {
                "handle": handle,
                "status": "completed",
                "output": output,
                "artifacts": [],
                "ended_at": "2026-04-17T00:00:00+00:00",
            }
            tmp = comp_dir / f"{handle}.json.tmp"
            final = comp_dir / f"{handle}.json"
            tmp.write_text(json.dumps(payload, indent=2))
            os.replace(tmp, final)

        time.sleep(0.15)


@pytest.fixture
def project_dir(tmp_path):
    p = tmp_path / "smoke-run"
    p.mkdir()
    return p


def test_cli_native_mode_dispatch_loop(project_dir, tmp_path):
    """CLI runs in native mode, fake host satisfies dispatch, run completes."""
    stop = threading.Event()
    host = threading.Thread(target=_fake_host, args=(project_dir, stop), daemon=True)
    host.start()

    env = {
        **os.environ,
        "TRENDR_CC_MODE": "native",
        "CLAUDE_CODE_TEST": "1",  # triggers claude-code platform detection
        "TRENDR_PROJECT_DIR": str(project_dir),
    }

    proc = subprocess.run(
        [
            sys.executable,
            str(CLI),
            "run",
            "--topic",
            "synthetic street example",
            "--platform",
            "claude-code",
            "--project-dir",
            str(project_dir),
            "--depth",
            "A",
            "--min-papers", "16",
            "--target-papers", "16",
            "--no-watchdog",
            "--time-budget",
            "60",
        ],
        capture_output=True,
        env=env,
        timeout=90,
        cwd=str(REPO),
    )

    stop.set()
    host.join(timeout=2)

    assert proc.returncode == 0, (
        f"CLI exited with unexpected code {proc.returncode}\n"
        f"STDOUT:\n{proc.stdout.decode(errors='replace')}\n"
        f"STDERR:\n{proc.stderr.decode(errors='replace')}"
    )

    run_state = project_dir / "run_state.json"
    assert run_state.exists(), "run_state.json was not created"

    state_data = json.loads(run_state.read_text())
    assert state_data["status"] == "completed", state_data["history"][-1]
    assert state_data["current_state"] == "DONE"
    assert json.loads((project_dir / "verify.json").read_text())["pass"] is True

    # The simulated scout output should also work directly as a Radar input.
    snapshot = tmp_path / "pool.json"
    subprocess.run(
        [sys.executable, str(CLI), "radar", str(project_dir),
         "--history", str(DEMO / "previous"), "--snapshot", str(snapshot)],
        cwd=tmp_path, timeout=15, check=True,
    )
    assert json.loads(snapshot.read_text(encoding="utf-8"))["counts"]["候选差集"] == 7
    assert (tmp_path / "radar.html").is_file()
