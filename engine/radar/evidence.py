"""Compare two human-entered quantitative records without interpreting source text.

The source pointer is paper_id, version, locator and quote. Both claim and
observed must supply the fields in _FIELDS. A direction describes a raw numeric
comparison of value to baseline_value, independent of which result is better.
For example, increase with negated=True means "did not increase". This does
not encode statistical significance. Text and units are case-sensitive.
"""

import re
from decimal import Decimal, InvalidOperation


_SOURCE = {"paper_id": "论文编号", "version": "来源版本", "locator": "原文位置", "quote": "原文摘录"}
_FIELDS = {
    "version": "版本", "subject": "研究对象", "metric": "指标", "baseline": "基线",
    "value": "对象数值", "baseline_value": "基线数值", "unit": "单位",
    "direction": "比较方向", "negated": "否定标记", "denominator": "分母",
    "budget": "预算", "conditions": "适用条件",
}
_UNKNOWN = {"", "-", "?", "n/a", "null", "none", "unknown", "unknown.", "未知", "待核", "待核实", "未提供"}
_NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")


def _text(value: object) -> str | None:
    if isinstance(value, str) and value.strip().casefold() not in _UNKNOWN:
        return value.strip()
    return None


def _field(key: str, raw: object) -> str | bool | Decimal | None:
    if key == "negated":
        return raw if isinstance(raw, bool) else None
    if key in ("value", "baseline_value"):
        if type(raw) not in (str, int, float, Decimal):
            return None
        try:
            text = str(raw).strip()
            return Decimal(text) if _NUMBER.fullmatch(text) else None
        except (ValueError, InvalidOperation):
            return None
    text = _text(raw)
    if key == "direction" and text not in ("increase", "decrease", "unchanged"):
        return None
    return text


def assess_evidence(record: dict) -> dict:
    """Return status and reason for one pair. Never infer fields from the quote."""
    if not isinstance(record, dict):
        return {"status": "insufficient", "reason": "证据记录格式有误。"}
    for key, label in _SOURCE.items():
        if _text(record.get(key)) is None:
            return {"status": "insufficient", "reason": f"请补充{label}。"}

    rows = {}
    for side, name in (("claim", "待核断言"), ("observed", "原文记录")):
        raw = record.get(side)
        if not isinstance(raw, dict):
            return {"status": "insufficient", "reason": f"请补充{name}的结构化字段。"}
        if raw.keys() - _FIELDS.keys():
            return {"status": "insufficient", "reason": f"{name}包含无法自动比较的字段。"}
        row = {key: _field(key, raw.get(key)) for key in _FIELDS}
        missing = [label for key, label in _FIELDS.items() if row[key] is None]
        if missing:
            return {"status": "insufficient", "reason": f"请核对{name}中的{'、'.join(missing)}。"}
        rows[side] = row

    claim, observed = rows["claim"], rows["observed"]
    differences = [label for key, label in _FIELDS.items() if claim[key] != observed[key]]
    if observed["version"] != record["version"].strip():
        differences.append("来源版本")
    if differences:
        return {"status": "conflict", "reason": f"{'、'.join(differences)}不一致。"}

    # Equal entries could still repeat the same transcription mistake.
    a, b = observed["value"], observed["baseline_value"]
    matches = {"increase": a > b, "decrease": a < b, "unchanged": a == b}[observed["direction"]]
    if observed["negated"]:
        matches = not matches
    if not matches:
        return {"status": "conflict", "reason": "两项数值与比较方向或否定标记矛盾。"}
    return {"status": "consistent", "reason": "两份结构化记录一致。摘录和原文仍需人工核验。"}
