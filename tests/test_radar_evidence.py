"""Synthetic checks for quantitative evidence comparisons."""

import unittest
from copy import deepcopy

from engine.radar.evidence import assess_evidence


def sample(**changes):
    observed = {
        "version": "v2", "subject": "A", "baseline": "B", "metric": "success rate",
        "value": 65, "baseline_value": 80, "unit": "%", "direction": "decrease",
        "negated": False, "denominator": "100 trials", "budget": "10 units per trial",
        "conditions": "condition A",
    }
    observed.update(changes)
    return {
        "paper_id": "synthetic-only", "version": "v2", "locator": "mock table 1",
        "quote": f"Success, A {observed['value']}%, B {observed['baseline_value']}%.",
        "claim": observed.copy(), "observed": observed,
    }


class ComparisonPairs(unittest.TestCase):
    """Eight correct entries, each paired with a changed assertion."""

    def check_pair(self, record, incorrect, label):
        original = deepcopy(record)
        with self.subTest(case="consistent"):
            result = assess_evidence(record)
            self.assertEqual(result["status"], "consistent", result)
            self.assertIn("人工核验", result["reason"])
            self.assertEqual(record, original)
        with self.subTest(case="conflict"):
            record["claim"].update(incorrect)
            result = assess_evidence(record)
            self.assertEqual(result["status"], "conflict", result)
            self.assertIn(label, result["reason"])

    def test_negation(self):
        self.check_pair(sample(direction="increase", negated=True), {"negated": False}, "否定")

    def test_swapped_numbers(self):
        self.check_pair(sample(), {"value": 80, "baseline_value": 65}, "数值")

    def test_direction(self):
        self.check_pair(sample(), {"direction": "increase"}, "方向")

    def test_baseline(self):
        self.check_pair(sample(value=90, direction="increase"), {"baseline": "C"}, "基线")

    def test_denominator(self):
        self.check_pair(sample(), {"denominator": "100 successful trials"}, "分母")

    def test_budget(self):
        self.check_pair(sample(), {"budget": "20 units per trial"}, "预算")

    def test_conditions(self):
        self.check_pair(sample(value=80, direction="unchanged"), {"conditions": "condition B"}, "适用条件")

    def test_version(self):
        self.check_pair(sample(), {"version": "v1"}, "版本")


class EvidenceInputTests(unittest.TestCase):
    def test_source_pointer_required(self):
        for key in sample():
            with self.subTest(key=key):
                record = sample()
                record.pop(key)
                self.assertEqual(assess_evidence(record)["status"], "insufficient")
        self.assertEqual(assess_evidence(None)["status"], "insufficient")
        self.assertEqual(assess_evidence(dict(sample(), quote="  "))["status"], "insufficient")

    def test_all_comparison_fields_required_on_both_sides(self):
        for side in ("observed", "claim"):
            for key in sample()[side]:
                with self.subTest(side=side, key=key):
                    record = sample()
                    record[side].pop(key)
                    self.assertEqual(assess_evidence(record)["status"], "insufficient")

    def test_no_coercion_of_invalid_fields_or_guesses_from_quote(self):
        for key, value in (
            ("value", False), ("value", "6_5"), ("value", "65%"),
            ("value", float("nan")), ("baseline_value", float("inf")),
            ("value", "-Infinity"), ("negated", 0), ("negated", "false"),
            ("budget", " Unknown "), ("conditions", "待核实"), ("unit", []),
            ("direction", "up"), ("unsupported", 3),
        ):
            with self.subTest(key=key, value=value):
                record = sample()
                record["observed"][key] = value
                self.assertEqual(assess_evidence(record)["status"], "insufficient")

    def test_source_version_independent_of_both_entries(self):
        record = sample(version="v1")
        self.assertEqual(assess_evidence(record)["status"], "conflict")

    def test_equal_but_internally_contradictory(self):
        for record in (sample(direction="increase"), sample(negated=True), sample(direction="unchanged")):
            with self.subTest(record=record):
                self.assertEqual(assess_evidence(record)["status"], "conflict")

    def test_units_subject_and_metric(self):
        for key, value in (("unit", "pp"), ("subject", "C"), ("metric", "error rate")):
            with self.subTest(key=key):
                record = sample()
                record["claim"][key] = value
                self.assertEqual(assess_evidence(record)["status"], "conflict")

    def test_decimal_comparison_preserves_precision(self):
        record = sample()
        record["claim"]["value"] = "65.00"
        self.assertEqual(assess_evidence(record)["status"], "consistent")
        record["claim"]["value"] = "65.000000000000000001"
        self.assertEqual(assess_evidence(record)["status"], "conflict")
