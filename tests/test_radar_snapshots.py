"""Visible, synthetic development checks. These are not a held-out evaluation."""

import csv
import tempfile
import unittest
from pathlib import Path

from engine.radar.snapshots import FIELDS, compare, identity, timeline


def paper(pid="synthetic-1", title="Synthetic title", **changes):
    return {**dict.fromkeys(FIELDS, ""), "paper_id": pid, "title": title,
            "source": "arxiv", "relevance_score": "3.80", "has_code": "unknown",
            **changes}


class Snapshots(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.index = 0

    def snapshot(self, *rows, log="", day="2026-04-09"):
        self.index += 1
        path = self.root / str(self.index)
        path.mkdir()
        with (path / "candidates.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        (path / "search_log.md").write_text(
            f'# Search Log: synthetic\nDate: {day}\n## Query 1: "example" (test)\n{log}\n',
            encoding="utf-8",
        )
        return path

    def check_status(self, before, after, expected):
        result = compare(self.snapshot(after), [self.snapshot(before)])
        self.assertEqual(result["items"], [{**after, "status": expected}])
        self.assertEqual(result["counts"], {expected: 1})


class IdentityDevelopment(Snapshots):
    """Check identifier normalization, titles and version changes."""

    def test_i01_doi_case(self):
        self.check_status(paper("doi: 10.1234/AbC"), paper("10.1234/abc"), "已见")

    def test_i02_doi_url(self):
        self.check_status(paper("10.1234/ABC"), paper("https://dx.doi.org/10.1234%2Fabc"), "已见")

    def test_i03_arxiv_doi(self):
        self.check_status(paper("10.48550/ARXIV.0000.00001"), paper("arXiv:0000.00001"), "已见")

    def test_i04_legacy_arxiv_url(self):
        self.assertEqual(identity("https://arxiv.org/pdf/demo/0000001v2.pdf?x"), ("demo/0000001", "v2"))

    def test_i05_revision(self):
        self.check_status(paper("0000.00001v1"), paper("0000.00001v2"), "版本待核")

    def test_i06_first_explicit_version(self):
        self.check_status(paper("0000.00001"), paper("0000.00001v1"), "版本待核")

    def test_i07_same_title_different_id(self):
        self.check_status(paper("a"), paper("b"), "同题异号待核")

    def test_i08_same_title_normalized(self):
        self.check_status(paper("a", "Ｔｅｓｔ 甲"), paper("b", "test-甲!"), "同题异号待核")

    def test_i09_same_id_renamed(self):
        self.check_status(paper(), paper(title="A new title"), "已见")

    def test_i10_same_work_in_one_snapshot(self):
        run = self.snapshot(paper("0000.00001"), paper("arxiv:0000.00001", "Other title"))
        self.assertEqual(compare(run, [])["counts"], {"首次基线": 1, "已见": 1})

    def test_i11_no_date_at_baseline(self):
        result = compare(self.snapshot(paper(), day="unknown"), [])
        self.assertEqual(result["meta"]["date"], "")
        self.assertEqual(result["counts"], {"首次基线": 1})

    def test_i12_no_date_does_not_imply_recent(self):
        current = self.snapshot(paper(), day="2026-04-31")
        result = compare(current, [self.snapshot()])
        self.assertEqual(result["meta"]["date"], "")
        self.assertEqual(result["counts"], {"候选差集": 1})


class SourceDevelopment(Snapshots):
    """Eight source, empty-result and malformed-response development checks."""

    def check_coverage(self, log, coverage, *rows):
        result = compare(self.snapshot(*rows, log=log), [])
        self.assertEqual(result["meta"]["coverage"], coverage)
        self.assertEqual(len(result["items"]), len(rows))
        return result["meta"]["sources"]

    def test_s01_valid_zero(self):
        attempts = self.check_coverage("- arXiv: 0 results", "empty")
        self.assertEqual(attempts, [{"source": "arxiv", "status": "empty", "count": 0}])

    def test_s02_two_valid_zeroes(self):
        self.check_coverage("- arXiv: 0 results\n- Semantic Scholar: 0 results", "empty")

    def test_s03_timeout_with_results(self):
        self.check_coverage("- DBLP: timeout\n- arXiv: 1 result", "partial", paper())

    def test_s04_timeout_with_zero(self):
        self.check_coverage("- arXiv: 0 results\n- OpenAlex: HTTP 503", "partial")

    def test_s05_dns_errors(self):
        attempts = self.check_coverage(
            "- arXiv API: 0 results (curl error 6: Could not resolve host)\n"
            "- Semantic Scholar API: 0 results (curl error 6: Could not resolve host)", "blocked")
        self.assertEqual([i["count"] for i in attempts], [None, None])

    def test_s06_all_sources_throttled(self):
        self.check_coverage("- Crossref: HTTP 429\n- PubMed: HTTP 429", "blocked")

    def test_s07_invalid_api_response(self):
        self.check_coverage("- OpenAlex: 0 results (invalid JSON)", "blocked")

    def test_s08_invalid_source_record(self):
        with self.assertRaisesRegex(ValueError, "invalid Paper Scout record"):
            compare(self.snapshot(paper(source="")), [])


class SnapshotContract(Snapshots):
    def test_nonfinite_and_out_of_range_scores(self):
        for score in ("NaN", "inf", "-inf", "0", "5.01", "", "unscored"):
            with self.subTest(score=score), self.assertRaisesRegex(ValueError, "relevance_score"):
                compare(self.snapshot(paper(relevance_score=score)), [])

    def test_duplicate_raw_ids_rejected_by_validator(self):
        with self.assertRaisesRegex(ValueError, "Duplicate paper_ids"):
            compare(self.snapshot(paper(), paper()), [])

    def test_duplicate_directory_rejected(self):
        run = self.snapshot()
        with self.assertRaisesRegex(ValueError, "only once"):
            compare(run, [run])

    def test_unknown_without_successful_source_metadata(self):
        for log in ("", "- OpenAlex: ???", "- selected_sources: arXiv + DBLP"):
            with self.subTest(log=log):
                self.assertEqual(compare(self.snapshot(log=log), [])["meta"]["coverage"], "unknown")

    def test_fallback_distinct_from_empty(self):
        current = self.snapshot(paper(), log="- DBLP: failed\n- Fallback triggered: yes")
        meta = compare(current, [])["meta"]
        self.assertEqual(meta["coverage"], "fallback")
        self.assertEqual(meta["query"], "example")

    def test_known_date_reversal_even_across_unknown_date(self):
        early = self.snapshot(day="2026-04-08")
        with self.assertRaisesRegex(ValueError, "precedes"):
            timeline(early, [self.snapshot(), self.snapshot(day="")])

    def test_timeline_uses_all_and_only_prior_runs(self):
        first = self.snapshot(paper("a", "title A"))
        second = self.snapshot(paper("b", "title B"), paper("c", "title C"))
        last = self.snapshot(paper("a", "renamed"), paper("d", "title D"), log="- arXiv: 2 results")
        snapshots = timeline(last, [first, second])
        self.assertEqual([s["meta"]["history_sizes"] for s in snapshots], [[], [1], [1, 2]])
        self.assertEqual([s["counts"] for s in snapshots],
                         [{"首次基线": 1}, {"候选差集": 2}, {"已见": 1, "候选差集": 1}])
        self.assertEqual(snapshots[-1]["meta"]["coverage"], "ok")
        self.assertEqual(snapshots[-1], compare(last, [first, second]))
