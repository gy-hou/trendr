"""Local-only reader, CLI and masking regression checks."""
import csv
import json
from pathlib import Path
import re
import subprocess
import sys

import pytest

from engine.radar import reader
from engine.radar.blind import write_ballot
from engine.radar.snapshots import FIELDS
from tests.test_radar_snapshots import paper

CLI = Path(__file__).resolve().parents[1] / "cli.py"


def snapshots(tmp_path):
    baseline, current = tmp_path / "first", tmp_path / "next"
    for i, root in enumerate((baseline, current), 1):
        root.mkdir()
        with (root / "candidates.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, FIELDS)
            writer.writeheader()
            writer.writerow(paper())
            if i == 2:
                writer.writerow(paper("new", "</script><b>this must stay text</b>"))
        (root / "search_log.md").write_text(
            f'# Search Log: fixture\nDate: 2025-09-0{i}\n## Query 1: "sample query"\n'
            f'- arXiv: {i} results\n', encoding="utf-8")
    return baseline, current


def invoke(tmp_path, *args):
    return subprocess.run(
        [sys.executable, "-B", CLI, "radar", *args], cwd=tmp_path, text=True,
        capture_output=True, timeout=15,
    )


def test_build_timeline_and_safe_html(tmp_path):
    baseline, current = snapshots(tmp_path)
    result = invoke(tmp_path, current, "--history", baseline, "--snapshot", "snapshot.json")
    assert result.returncode == 0, result.stderr
    html = (tmp_path / "radar.html").read_text(encoding="utf-8")
    assert reader.MARKER in html
    assert str(tmp_path) not in html
    assert "</script><b>this must stay text" not in html
    match = re.search(r'<script type="application/json" id="payload">(.*?)</script>', html)
    data = json.loads(match[1])
    assert len(data["frames"]) == 2
    latest = json.loads((tmp_path / "snapshot.json").read_text(encoding="utf-8"))
    assert data["frames"][-1] == latest
    assert latest["source_rows"] == [1, 2]
    assert latest["counts"] == {"已见": 1, "候选差集": 1}
    assert latest["meta"]["date"] == "2025-09-02"
    assert latest["items"][-1]["title"].startswith("</script>")
    assert data["frames"][0]["history"] == []
    assert 'src="http' not in html


def test_input_failure_keeps_last_good_reader(tmp_path):
    baseline, current = snapshots(tmp_path)
    assert invoke(tmp_path, baseline).returncode == 0
    previous = (tmp_path / "radar.html").read_bytes()
    assert invoke(tmp_path, baseline, "--history", current).returncode == 2
    assert (tmp_path / "radar.html").read_bytes() == previous
    assert invoke(tmp_path, current, "--history", baseline).returncode == 0
    assert (tmp_path / "radar.html").read_bytes() != previous


def test_other_html_never_overwritten(tmp_path):
    _, current = snapshots(tmp_path)
    target = tmp_path / "radar.html"
    target.write_text("keep", encoding="utf-8")
    assert invoke(tmp_path, current).returncode == 2
    assert target.read_text(encoding="utf-8") == "keep"


def test_reader_evidence_is_explicit_and_scoped(tmp_path):
    baseline, current = snapshots(tmp_path)
    evidence = tmp_path / "evidence.json"
    evidence.write_text('[{"paper_id":"new"}]', encoding="utf-8")
    first, second = reader.build_data(current, [baseline], evidence)
    assert "checks" not in first
    assert second["checks"]["new"][0]["status"] == "insufficient"
    evidence.write_text('[{"paper_id":"unrelated"}]', encoding="utf-8")
    with pytest.raises(ValueError):
        reader.build_data(current, [baseline], evidence)


def test_blind_page_whitelist(tmp_path):
    cards = {"question": "Is the evidence useful?", "round": "test", "cards": [
        dict(id="R001", title="Demo", version_at="", version="", abstract="</script><svg>",
             link="", reason="HIDDEN_REASON", group="HIDDEN_LABEL")
    ]}
    write_ballot(tmp_path, cards, {"round": "test", "labels": {"R001": {}}})
    content = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert "HIDDEN_" not in content and "</script><svg>" not in content
    assert "relevance_score" not in content and "abstract_snippet" not in content


def test_optional_plan_without_pandoc(tmp_path, monkeypatch):
    sample = tmp_path / "test.md"
    sample.write_text("Plan <span>untrusted</span>", encoding="utf-8")
    monkeypatch.setattr(reader.shutil, "which", lambda _: None)
    assert "&lt;span&gt;" in reader._study(sample)


def test_readme_demo_uses_only_sample_records(tmp_path):
    root = CLI.parent / "examples" / "radar"
    result = invoke(tmp_path, root / "current", "--history", root / "previous",
                    "--profile", root / "profile.json", "-o", ".trendr/demo.html")
    assert result.returncode == 0, result.stderr
    html = (tmp_path / ".trendr/demo.html").read_text(encoding="utf-8")
    data = json.loads(re.search(
        r'<script type="application/json" id="payload">(.*?)</script>', html
    )[1])
    assert set(data) == {"build", "frames", "topics", "hints"}
    assert len(data["topics"]) == 1
    previous, current = data["frames"]
    assert current["counts"] == {"候选差集": 7, "已见": 8, "同题异号待核": 1}
    assert current["meta"]["coverage"] == "ok"
    for frame in (previous, current):
        assert all(row["paper_id"].startswith("DEMO-") and "虚构样例" in row["abstract_snippet"]
                   for row in frame["items"])
    assert set(data["hints"]) <= {row["paper_id"] for row in current["items"]}
