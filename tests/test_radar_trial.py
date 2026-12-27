"""Only synthetic examples, unrelated to the frozen research datasets."""
import argparse
import json
import tempfile
import unittest
from pathlib import Path

from engine.radar import trial

SEEDS = dict(sample=173, order=529, audit=768)


def example(scores=(5, 4, 3)):
    items = [dict(paper_id=f"x{i:02}", title=f"Fixture {i}", relevance_score=str(value),
                  status="候选差集", abstract_snippet="NEVER_COPY_SNIPPET")
             for i, value in enumerate(scores)]
    snap = dict(current="synthetic", history=["previous"], items=items)
    data = trial.template(snap)
    data.update(question="Test question", start="2025-01-01T00:00:00+02:00",
                end="2025-01-08T00:00:00+02:00")
    for i, w in enumerate(data["works"]):
        w.update(state="new", first_at=data["end"], version_at=data["end"], date_source="fixture",
                 version="v1", link=f"https://example.invalid/{i}", abstract="Fixture abstract",
                 rubric=[1, 1, 1], excluded=False,
                 evidence=dict(kind="full", reason="HIDDEN", locator="page 7", claim="test claim"))
    return snap, data


def complete(packet):
    answers = packet["answers"]
    for a in answers["labels"].values():
        a.update(choice="优先精读", reason="own reason", read_before=False,
                 decision="baseline", target="table 1")
    return answers


def all_valid(private, packet):
    answers = complete(packet)
    for a in answers["labels"].values():
        a.update(support="正文", locator="p1", followup="未读")
    n = sum(bool(w) for w in private["slots"]["D"])
    return trial.score(private, answers, dict(round=private["round"],
                       checks={f"Q{i+1:03}": "支持" for i in range(n)}))


class RankingTests(unittest.TestCase):
    def test_duplicate_work_occupies_two_slots_but_scores_once(self):
        snap, a = example((5, 4.9, 4.8, 4.7))
        alias = a["works"].pop(1)
        a["works"][0]["ids"].extend(alias["ids"])
        private, packet = trial.freeze(snap, a, SEEDS)
        self.assertEqual(private["slots"]["A"], ["x00", "x00", "x02"])
        self.assertEqual(private["slots"]["B"], ["x00", "x02", "x03"])
        self.assertEqual(len(packet["cards"]["cards"]), 3)
        results = all_valid(private, packet)
        self.assertEqual(results["arms"]["A"]["valid"], 2)
        self.assertEqual(results["arms"]["A"]["duplicates"], 1)
        self.assertEqual(results["delta_D_A"], 1)

    def test_exact_duplicate_rows_collapse_and_canonical_aliases_cannot_split(self):
        snap, _ = example()
        snap["items"][0]["paper_id"] = "arXiv:0000.00002v1"
        snap["items"][1]["paper_id"] = "10.48550/ARXIV.0000.00002"
        snap["items"].append(snap["items"][0].copy())
        t = trial.template(snap)
        self.assertEqual(len(t["works"]), 2)
        self.assertEqual(len(t["works"][0]["ids"]), 2)
        t.update(question="Q", start="2025-01-01T00:00Z", end="2025-01-08T00:00Z")
        t["works"].append(dict(work_id="dup", ids=[t["works"][0]["ids"].pop()]))
        for w in t["works"]:
            w["state"] = "pending"
        with self.assertRaisesRegex(ValueError, "规范编号"):
            trial.freeze(snap, t)

    def test_time_boundaries_and_material_updates(self):
        snap, a = example()
        w, u, old = a["works"]
        old.update(state="old", first_at=a["start"], version_at=a["start"])
        w["first_at"] = a["start"]
        u.update(state="updated", first_at=a["start"])
        with self.assertRaisesRegex(ValueError, "首发时间"):
            trial.freeze(snap, a)
        w["first_at"] = "2024-12-31T22:00:01Z"
        with self.assertRaisesRegex(ValueError, "previous_locator"):
            trial.freeze(snap, a)
        u.update(previous_locator="v0 p5", new_locator="v1 p6", change="extra baseline")
        f, packet = trial.freeze(snap, a)
        self.assertEqual(f["slots"]["B"], ["x00", "x01", None])
        self.assertEqual(all_valid(f, packet)["arms"]["A"]["valid"], 2)

    def test_rubric_exclusion_and_abstract(self):
        snap, a = example((5, 4.5, 4, 3.5, 3))
        x, y, z, u, v = a["works"]
        x.update(excluded=True, rubric=[2, 2, 1])
        y.update(rubric=[0, 2, 1])
        v.update(excluded=True, rubric=[2, 2, 1], transfer_locator="p2")
        z["evidence"]["kind"] = "abstract"
        with self.assertRaisesRegex(ValueError, "摘要"):
            trial.freeze(snap, a)
        z["evidence"]["claim"] = "Why?"
        u["evidence"].update(kind="skip", reason="unavailable")
        f, _ = trial.freeze(snap, a)
        self.assertEqual(f["slots"]["C"], ["x04", "x02", "x03"])
        self.assertEqual(f["slots"]["D"], ["x04", "x02", None])

    def test_non_snapshot_exports_rejected_in_both_stages(self):
        snap, a = example()
        for kind in ("reading-list", "notes", "other", None):
            snap["export_kind"] = kind
            with self.assertRaisesRegex(ValueError, "完整候选快照"):
                trial.template(snap)
            a["snapshot_sha256"] = trial._digest(snap)
            with self.assertRaisesRegex(ValueError, "完整候选快照"):
                trial.freeze(snap, a)

    def test_seen_alias_blocks_first_publication_and_history_counts_once_per_slot(self):
        snap, a = example()
        snap["items"][1]["status"] = "已见"
        a["snapshot_sha256"] = trial._digest(snap)
        x = a["works"][0]
        x["ids"].extend(a["works"].pop(1)["ids"])
        with self.assertRaisesRegex(ValueError, "已见"):
            trial.freeze(snap, a)
        x.update(state="old", first_at=a["start"])
        frozen, packet = trial.freeze(snap, a, SEEDS)
        result = all_valid(frozen, packet)
        self.assertEqual(result["arms"]["A"]["duplicates"], 2)
        self.assertEqual(result["arms"]["A"]["duplicate_rate"], 2 / 3)
        self.assertEqual(result["arms"]["B"]["duplicates"], 0)
        x.update(state="updated", change="new control", previous_locator="p1", new_locator="p2")
        frozen, packet = trial.freeze(snap, a, SEEDS)
        self.assertEqual(all_valid(frozen, packet)["arms"]["A"]["duplicates"], 1)

    def test_ambiguous_work_needs_explicit_resolution(self):
        snap, a = example()
        for unresolved in ("同题异号待核", "版本待核"):
            snap["items"][0]["status"] = unresolved
            a["snapshot_sha256"] = trial._digest(snap)
            a["works"][0]["identity_note"] = ""
            with self.assertRaisesRegex(ValueError, "identity_note"):
                trial.freeze(snap, a)
            a["works"][0]["identity_note"] = "manually checked against the fixture"
            f, _ = trial.freeze(snap, a)
            self.assertEqual(f["slots"]["B"][0], "x00")

    def test_conflicting_inputs_do_not_pass_d(self):
        snap, a = example()
        snap["checks"] = {"x00": [{"version": "v1", "status": "conflict"}]}
        with self.assertRaisesRegex(ValueError, "快照与标注"):
            trial.freeze(snap, a)
        a["snapshot_sha256"] = trial.template(snap)["snapshot_sha256"]
        with self.assertRaisesRegex(ValueError, "结构化证据冲突"):
            trial.freeze(snap, a)
        a["works"][0]["evidence"].update(kind="skip", reason="conflicting values")
        f, _ = trial.freeze(snap, a)
        self.assertEqual(f["slots"]["D"], ["x01", "x02", None])

    def test_blocked_sources_cannot_be_backfilled(self):
        snap, a = example()
        snap["meta"] = {"coverage": "blocked"}
        a["snapshot_sha256"] = trial.template(snap)["snapshot_sha256"]
        with self.assertRaisesRegex(ValueError, "受阻"):
            trial.freeze(snap, a)
        snap["items"].clear()
        a["works"].clear()
        a["snapshot_sha256"] = trial.template(snap)["snapshot_sha256"]
        f, p = trial.freeze(snap, a)
        self.assertIsNone(all_valid(f, p)["completion"])

    def test_no_seventh_check_and_no_score_leak(self):
        snap, a = example([5] * 8 + [3] * 5)
        for w in a["works"][:6]:
            w["evidence"]["kind"] = "skip"
        f, packet = trial.freeze(snap, a, SEEDS)
        self.assertEqual(f["slots"]["D"], [None] * 3)
        self.assertEqual(len(f["checked"]), 6)
        self.assertEqual((f["strata"]["high"]["N"], f["strata"]["high"]["n"]), (5, 2))
        self.assertEqual(f["strata"]["low"]["p"], .2)
        self.assertEqual(len(f["mapping"]), 6)
        self.assertEqual((f, packet), trial.freeze(snap, a, SEEDS))
        for name in ("relevance_score", "slots", "HIDDEN", "NEVER_COPY_SNIPPET", "sample", "work_id"):
            self.assertNotIn(name, json.dumps(packet))
        results = all_valid(f, packet)
        self.assertEqual(results["arms"]["D"]["estimated_missed"], 13)
        self.assertIsNone(results["arms"]["D"]["precision"])

    def test_eligibility_uses_personal_evidence(self):
        snapshot, ann = example()
        frozen, packet = trial.freeze(snapshot, ann, SEEDS)
        a, b, c = complete(packet)["labels"].values()
        a.update(support="正文", locator="p3", followup="已读", note="p6")
        b.update(support="不支持", followup="缺失")
        c.update(choice="缺失")
        checks = dict(round=frozen["round"], checks={"Q001": "方向错误", "Q002": "支持", "Q003": "待核实"})
        result = trial.score(frozen, packet["answers"], checks)
        self.assertEqual(result["arms"]["D"]["valid"], 1)
        self.assertEqual(result["direction_errors"], 1)
        self.assertEqual((result["completed"], result["planned"]), (2, 3))
        self.assertEqual((result["read_by_day7"], result["missing_followup"]), (1, 1))

    def test_pending_baseline_unknown_score_and_empty(self):
        snap, a = example()
        with self.assertRaisesRegex(ValueError, "待核字段"):
            trial.freeze(snap, trial.template(snap))
        a["works"][0]["state"] = "pending"
        f, p = trial.freeze(snap, a)
        self.assertEqual(all_valid(f, p)["arms"]["A"]["valid"], 2)
        snap["history"] = []
        with self.assertRaisesRegex(ValueError, "基线"):
            trial.freeze(snap, trial.template(snap))
        snap["items"][0]["relevance_score"] = "NaN"
        with self.assertRaisesRegex(ValueError, "原评分"):
            trial.template(snap)
        snap, a = example(())
        f, packet = trial.freeze(snap, a)
        empty = all_valid(f, packet)
        self.assertEqual(empty["planned"], 0)
        self.assertEqual(empty["arms"]["B"]["empty"], 3)


class TrialCLI(unittest.TestCase):
    def test_end_to_end_locks_replay_and_rejects_overwrite(self):
        p = argparse.ArgumentParser()
        trial.register(p.add_subparsers())
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run = root / "block"
            snapshot, annotations = example()
            source, sidecar = root / "pool.json", root / "annotations.json"

            def invoke(step, *args):
                opts = p.parse_args(["radar-trial", step, *map(str, args)])
                return opts.handler(opts)

            def write(path, data):
                path.write_text(json.dumps(data), encoding="utf-8")

            write(source, snapshot)
            self.assertEqual(invoke("init", source, "-o", sidecar), 0)
            self.assertEqual(invoke("freeze", source, sidecar, "-o", run), 2)
            self.assertFalse(run.exists())
            write(sidecar, annotations)
            self.assertEqual(invoke("freeze", source, sidecar, "-o", run), 0)
            ballot = (run / "blind/index.html").read_text(encoding="utf-8")
            self.assertNotIn("NEVER_COPY_SNIPPET", ballot)
            self.assertNotIn("HIDDEN", ballot)
            frozen_path = run / "private/frozen.json"
            frozen = trial._load(frozen_path)
            answers = run / "blind/answers.json"
            review = run / "review/review.json"
            checks = run / "audit/checks.json"
            self.assertEqual(invoke("lock", run, answers), 2)
            labels = complete(dict(answers=trial._load(answers)))
            write(answers, labels)
            cards = run / "blind/cards.json"
            visible = trial._load(cards)
            write(cards, {**visible, "score": "leaked"})
            self.assertEqual(invoke("lock", run, answers), 2)
            write(cards, visible)
            self.assertEqual(invoke("lock", run, answers), 0)
            self.assertEqual(invoke("lock", run, answers), 2)
            followup = trial._load(review)
            for r in followup["review"].values():
                r.update(support="摘要", locator="abstract", followup="未读")
            cid = next(iter(followup["review"]))
            followup["review"][cid]["choice"] = "改写"
            write(review, followup)
            self.assertEqual(invoke("audit", run, review), 2)
            del followup["review"][cid]["choice"]
            write(review, followup)
            self.assertEqual(invoke("audit", run, review), 0)
            self.assertEqual(invoke("score", run, checks), 2)
            flags = trial._load(checks)
            flags["checks"] = dict.fromkeys(flags["checks"], "支持")
            write(checks, flags)
            write(frozen_path, {**frozen, "slots": {}})
            self.assertEqual(invoke("score", run, checks), 2)
            write(frozen_path, frozen)
            self.assertEqual(invoke("score", run, checks), 0)
            report = trial._load(run / "private/report.json")
            self.assertEqual(report["result"]["arms"]["C"]["valid"], 3)
            self.assertEqual(invoke("score", run, checks), 2)
