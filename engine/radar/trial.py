"""Single-window paired trial from frozen, human-annotated evidence. Offline."""
from __future__ import annotations

import hashlib
import json
import random
import secrets
import sys
from datetime import datetime
from pathlib import Path

from .snapshots import identity

ACTIVE = {"new", "updated"}
CHOICES = {"优先精读", "待核实", "暂时排除", "缺失"}


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _present(value):
    placeholders = {"", "-", "?", "待核", "待核实", "未知", "unknown", "n/a"}
    return isinstance(value, str) and value.strip().casefold() not in placeholders


def _text(row, *fields):
    for key in fields:
        _require(_present(row.get(key)), f"待核字段 {key}")


def _instant(value: str) -> datetime:
    t = datetime.fromisoformat(value.replace("Z", "+00:00"))
    _require(t.utcoffset() is not None, "时间须含 UTC 偏移")
    return t


def _digest(obj):
    data = json.dumps(obj, sort_keys=True, allow_nan=False, separators=(",", ":"))
    return hashlib.sha256(data.encode()).hexdigest()


def _rows(snapshot):
    _require(snapshot.get("export_kind", "snapshot") in ("snapshot", "candidates"),
             "试验只接受完整候选快照，不能使用阅读清单或其他导出文件")
    _require(isinstance(snapshot["items"], list), "快照缺少条目列表")
    rows = {}
    for r in snapshot["items"]:
        _text(r, "paper_id", "title", "status")
        score = r["relevance_score"]
        _require(type(score) in (str, float, int) and 1 <= float(score) <= 5, "原评分须为 1 至 5")
        _require(r["status"] in {"候选差集", "版本待核", "同题异号待核", "已见", "首次基线"}, "未知快照状态")
        rows.setdefault(r["paper_id"], r)  # Exact raw ID only, first occurrence wins.
    return rows


def template(snapshot: dict) -> dict:
    """A candidate snippet is not an original abstract. Start with empty fields."""
    groups = {}
    for pid in _rows(snapshot):
        groups.setdefault(identity(pid)[0], []).append(pid)
    return {
        "snapshot_sha256": _digest(snapshot), "question": "", "start": "", "end": "",
        "works": [{
            "work_id": wid, "ids": ids, "identity_note": "", "state": "", "date_source": "",
            "first_at": "", "version_at": "", "version": "", "link": "", "abstract": "",
            "previous_locator": "", "change": "", "new_locator": "",
            "rubric": [None, None, None], "excluded": None, "transfer_locator": "",
            "evidence": {"kind": "", "reason": "", "locator": "", "claim": ""},
        } for wid, ids in groups.items()],
    }


def _merit(w, rows, start, end):
    """Score for C, or zero if the work fails the B/C gates."""
    _text(w, "state")
    state = w["state"]
    _require(state in ACTIVE | {"old", "pending"}, "state 须为 new/updated/old/pending")
    # These fields are the only user-supplied annotations visible during blind review.
    _require(all(isinstance(w.get(key, ""), str)
                 for key in ("version_at", "version", "link", "abstract")), "盲评卡须为纯文本")
    if state == "pending":
        return 0
    statuses = {rows[pid]["status"] for pid in w["ids"]}
    if statuses & {"同题异号待核", "版本待核"}:
        _text(w, "identity_note")
    _text(w, "first_at", "version_at", "date_source", "version", "link", "abstract")
    first, version = _instant(w["first_at"]), _instant(w["version_at"])
    _require(first <= version <= end, "所选版本不在可用时间范围内")
    if state == "old":
        _require(first <= start, "周窗内首发与 old 冲突")
        return 0
    if state == "new":
        _require(start < first and "已见" not in statuses,
                 "首发时间或已见记录与 new 冲突")
    else:
        _require(first <= start < version, "实质更新须有窗前旧作和窗内新版本")
        _text(w, "previous_locator", "change", "new_locator")

    marks = w["rubric"]
    _require(isinstance(marks, list) and len(marks) == 3 and all(
        type(v) is int and 0 <= v <= cap for v, cap in zip(marks, (2, 2, 1))
    ), "待核 rubric，范围依次为 0–2、0–2、0–1")
    _require(type(w["excluded"]) is bool, "待核 excluded")
    if w["excluded"] and not (marks[2] and _present(w.get("transfer_locator"))):
        return 0
    return sum(marks) if min(marks[:2]) >= 1 and sum(marks) >= 3 else 0


def _ranking(snapshot, annotations):
    _require(annotations["snapshot_sha256"] == _digest(snapshot), "快照与标注不匹配")
    history = snapshot.get("history")
    _require(isinstance(history, list) and history and all(_present(h) for h in history),
             "首次基线只建历史，不计成绩")
    _text(annotations, "question", "start", "end")
    start, end = map(_instant, (annotations["start"], annotations["end"]))
    _require(start < end, "时间窗无效")
    rows = _rows(snapshot)
    _require(not rows or snapshot.get("meta", {}).get("coverage") != "blocked",
             "检索受阻时不能回填候选")
    _require(all(r["status"] != "首次基线" for r in rows.values()), "首次基线不计成绩")
    works, owners, merits, canonical = {}, {}, {}, {}
    for w in annotations["works"]:
        _text(w, "work_id")
        wid = w["work_id"]
        _require(wid not in works and isinstance(w["ids"], list) and w["ids"], "重复或空工作")
        works[wid] = w
        for pid in w["ids"]:
            _require(pid in rows and pid not in owners, f"来源条目归属冲突 {pid}")
            _require(canonical.setdefault(identity(pid)[0], wid) == wid,
                     f"同一规范编号被拆成多项工作 {pid}")
            owners[pid] = wid
        try:
            merits[wid] = _merit(w, rows, start, end)
        except ValueError as exc:
            raise ValueError(f"{wid} · {exc}") from exc
    _require(rows.keys() == owners.keys(), "标注未完整覆盖输入条目")
    # Stable sort retains source order for ties within each canonical work.
    raw = sorted(rows, key=lambda p: (-float(rows[p]["relevance_score"]), owners[p]))
    best = {}
    for pid in raw:
        best.setdefault(owners[pid], pid)
    b = [wid for wid in best if works[wid]["state"] in ACTIVE]
    c = sorted((wid for wid in b if merits[wid]), key=lambda w: -merits[w])
    checked, d = [], []
    for wid in c[:6]:
        e = works[wid]["evidence"]
        _text(e, "kind", "reason")
        _require(e["kind"] in {"full", "abstract", "skip"}, f"{wid} · 待核 evidence.kind")
        checked.append(wid)
        if e["kind"] != "skip":
            _text(e, "locator", "claim")
            # A prior structured conflict cannot silently become a positive result.
            checks = snapshot.get("checks", {})
            for pid in works[wid]["ids"]:
                for record in checks.get(pid, []):
                    if record.get("version") == works[wid]["version"]:
                        _require(record.get("status") != "conflict",
                                 f"{wid} · 对应版本有结构化证据冲突，请核查或标记 skip")
            if e["kind"] == "abstract":
                _require(e["claim"].strip().endswith(("?", "？")), "仅摘要时限提出核查问题")
            d.append(wid)
        if len(d) == 3:
            break
    lists = {"A": raw[:3], "B": [best[w] for w in b[:3]],
             "C": [best[w] for w in c[:3]], "D": [best[w] for w in d]}
    slots = {arm: [owners[x] for x in ids] + [None] * (3 - len(ids)) for arm, ids in lists.items()}
    return {"slots": slots, "paper_ids": lists, "checked": checked}, works, best, rows


def freeze(snapshot: dict, annotations: dict, seeds=None) -> tuple[dict, dict]:
    """Return (private archive, blind packet). Only the second goes to the reader."""
    ranks, works, best, rows = _ranking(snapshot, annotations)
    seeds = seeds or {k: secrets.randbits(52) for k in ("sample", "order", "audit")}
    union = {w for slots in ranks["slots"].values() for w in slots if w}
    rng = random.Random(seeds["sample"])
    strata, selected = {}, sorted(union)
    for name, high, limit in (("high", True, 2), ("low", False, 1)):
        pool = [wid for wid, p in best.items() if wid not in union
                and (float(rows[p]["relevance_score"]) >= 4) == high]
        sample = rng.sample(pool, min(len(pool), limit))
        strata[name] = {"N": len(pool), "n": len(sample), "sample": sample,
                        "p": len(sample) / len(pool) if pool else None}
        selected.extend(sample)
    random.Random(seeds["order"]).shuffle(selected)
    mapping, cards, answers = {}, [], {}
    for n, wid in enumerate(selected, 1):
        w = works[wid]
        cid = f"R{n:03}"
        mapping[cid] = wid
        cards.append({"id": cid, "title": rows[w["ids"][0]]["title"],
                      **{k: w.get(k, "") for k in ("version_at", "version", "abstract", "link")}})
        answers[cid] = dict(choice="", reason="", read_before=None, target="", decision="")
    tag = _digest([snapshot, annotations, seeds])[:20]
    private = dict(round=tag, snapshot=snapshot, annotations=annotations, seeds=seeds,
                   mapping=mapping, strata=strata, **ranks)
    blind = {"cards": dict(round=tag, question=annotations["question"], cards=cards),
             "answers": dict(round=tag, labels=answers)}
    return private, blind


def _labels(frozen, answers, reviewing=True):
    _require(answers["round"] == frozen["round"] and
             answers["labels"].keys() == frozen["mapping"].keys(), "区组或卡片编号不匹配")
    labels = {}
    for cid, a in answers["labels"].items():
        _require(a["choice"] in CHOICES, f"{cid} · 待评，缺席请明确填缺失")
        if a["choice"] != "缺失":
            _text(a, "reason")
            _require(type(a["read_before"]) is bool, f"{cid} · 待核 read_before")
        if a["choice"] == "优先精读":
            _text(a, "target", "decision")
        if reviewing and a["choice"] == "优先精读":
            _text(a, "followup")
            _require(a["support"] in {"正文", "摘要", "不支持", "待核实"}, "待核个人依据")
            if a["support"] in {"正文", "摘要"}:
                _text(a, "locator")
            _require(a["followup"] in {"已读", "未读", "缺失"}, "待核七日回访")
            if a["followup"] == "已读":
                _text(a, "note")
        labels[frozen["mapping"][cid]] = a
    return labels


def _lock(private, name, data):
    _write(private / name, {"data": data, "sha256": _digest(data)})


def _locked(private, name):
    locked = _load(private / name)
    _require(_digest(locked["data"]) == locked["sha256"], f"封存数据已变更 {name}")
    return locked["data"]


def _claims(frozen, works):
    ids = [w for w in frozen["slots"]["D"] if w]
    random.Random(frozen["seeds"]["audit"]).shuffle(ids)
    claims = []
    for n, wid in enumerate(ids, 1):
        w = works[wid]
        e = w["evidence"]
        claims.append(dict(id=f"Q{n:03}", version=w["version"], link=w["link"],
                           scope="摘要可见，正文待查" if e["kind"] == "abstract" else "正文",
                           **{k: e[k] for k in ("locator", "reason", "claim")}))
    return claims


def score(frozen: dict, answers: dict, checks: dict) -> dict:
    """Per-window arithmetic. Ratings are supplied by the reader, never by D."""
    labels = _labels(frozen, answers)
    works = {w["work_id"]: w for w in frozen["annotations"]["works"]}
    claims = _claims(frozen, works)
    flags = checks["checks"]
    _require(checks["round"] == frozen["round"] and flags.keys() == {c["id"] for c in claims},
             "核查表与本轮不匹配")
    _require(all(x in {"支持", "方向错误", "不支持", "待核实"} for x in flags.values()), "待核系统理由")
    read = {w for w, a in labels.items() if a["choice"] == "优先精读"}
    valid = {w for w in read if works[w]["state"] in ACTIVE
             and labels[w]["support"] in {"正文", "摘要"}
             and (not labels[w]["read_before"] or works[w]["state"] == "updated")}
    missing = {w for w, a in labels.items() if a["choice"] == "缺失"}
    union = {w for slots in frozen["slots"].values() for w in slots if w}
    estimates = []
    for s in frozen["strata"].values():
        if s["N"]:
            estimates.append(len(valid.intersection(s["sample"])) * s["N"] / s["n"])
    # For a repeated old work, even its first slot counts. Other works lose
    # only their second and subsequent slots, so no position is counted twice.
    rows = _rows(frozen["snapshot"])
    stale = {wid for wid, w in works.items() if w["state"] == "old"
             and any(rows[p]["status"] == "已见" for p in w["ids"])}
    arms = {}
    for arm, slots in frozen["slots"].items():
        filled = [w for w in slots if w]
        hits = len(valid.intersection(filled))
        duplicates = len(filled) - len(set(filled) - stale)
        arms[arm] = dict(valid=hits, filled=len(filled), empty=3 - len(filled),
                         duplicates=duplicates, utilization=hits / 3,
                         duplicate_rate=duplicates / len(filled) if filled else None,
                         precision=hits / len(filled) if filled else None,
                         estimated_missed=len((valid & union) - set(filled)) + sum(estimates))
    return dict(round=frozen["round"], arms=arms, delta_D_A=arms["D"]["valid"] - arms["A"]["valid"],
                planned=len(labels), completed=len(labels) - len(missing), missing=sorted(missing),
                pending=sorted(w for w in works if works[w]["state"] == "pending"),
                completion=(len(labels) - len(missing)) / len(labels) if labels else None,
                chosen=len(read), read_by_day7=sum(labels[w]["followup"] == "已读" for w in read),
                missing_followup=sum(labels[w]["followup"] == "缺失" for w in read),
                evidence_count=len(flags), supported=sum(v == "支持" for v in flags.values()),
                direction_errors=sum(v == "方向错误" for v in flags.values()))


def _load(path):
    def unique(pairs):
        data = dict(pairs)
        _require(len(data) == len(pairs), f"{path} 含重复的 JSON 字段")
        return data
    obj = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
    _require(isinstance(obj, dict), f"{path} 须为 JSON 对象")
    return obj


def _write(path, obj):
    data = json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as out:
        out.write(data + "\n")


def _run(args):
    if args.step == "init":
        _write(args.out, template(_load(args.snapshot)))
        print(f"待核模板 {args.out}")
        return
    if args.step == "freeze":
        from .blind import write_ballot

        private, blind = freeze(_load(args.snapshot), _load(args.annotations))
        args.out.mkdir(mode=0o700, parents=True)
        _write(args.out / "private" / "frozen.json", private)
        for name, data in blind.items():
            _write(args.out / "blind" / f"{name}.json", data)
        write_ballot(args.out / "blind", blind["cards"], blind["answers"])
        print(f"仅交付盲评目录 {args.out / 'blind'}")
        return
    private = args.directory / "private"
    frozen = _load(private / "frozen.json")
    replay, blind = freeze(frozen["snapshot"], frozen["annotations"], frozen["seeds"])
    _require(_digest(replay) == _digest(frozen), "封存榜单与复算不符")
    _require(blind["cards"] == _load(args.directory / "blind" / "cards.json"), "盲评卡片已变更")
    if args.step == "lock":
        answers = _load(args.answers)
        _labels(frozen, answers, reviewing=False)
        fields = {"choice", "reason", "target", "decision", "read_before"}
        _require(all(a.keys() == fields for a in answers["labels"].values()), "请只填写选择模板字段")
        review = {cid: dict(support="", locator="", followup="", note="")
                  for cid, a in answers["labels"].items() if a["choice"] == "优先精读"}
        _lock(private, "choices.json", answers)
        _write(args.directory / "review" / "review.json", dict(round=frozen["round"], review=review))
        print(f"已锁定个人选择，请核对原文并记录七日回访 {args.directory / 'review'}")
        return
    answers = _locked(private, "choices.json")
    review = _load(args.review) if args.step == "audit" else _locked(private, "review.json")
    expected = {cid for cid, a in answers["labels"].items() if a["choice"] == "优先精读"}
    _require(review["round"] == frozen["round"] and review["review"].keys() == expected,
             "复核表与锁定选择不匹配")
    for cid, fields in review["review"].items():
        _require(fields.keys() == {"support", "locator", "followup", "note"}, "复核表不能改写原选择")
        answers["labels"][cid].update(fields)
    _labels(frozen, answers)
    claims = _claims(frozen, {w["work_id"]: w for w in frozen["annotations"]["works"]})
    audit = args.directory / "audit"
    if args.step == "audit":
        audit.mkdir()
        _lock(private, "review.json", review)
        _write(audit / "claims.json", dict(round=frozen["round"], claims=claims))
        _write(audit / "checks.json", dict(round=frozen["round"], checks={c["id"]: "" for c in claims}))
        print(f"已锁定个人复核，核查系统理由时仅交付 {audit}")
        return
    _require(_load(audit / "claims.json") == dict(round=frozen["round"], claims=claims),
             "核查材料已变更")
    checks = _load(args.checks)
    result = score(frozen, answers, checks)
    _write(private / "report.json", dict(result=result, checks=checks))
    print(json.dumps(result, ensure_ascii=False, indent=2))


def _handle(args):
    try:
        _run(args)
    except (KeyError, ValueError, TypeError, AttributeError, OSError, OverflowError) as exc:
        print(f"雷达试验未完成 · {exc}", file=sys.stderr)
        return 2
    return 0


def register(subparsers):
    trial = subparsers.add_parser("radar-trial", help="Prepare or audit an offline paired radar trial")
    trial.set_defaults(handler=_handle)
    steps = trial.add_subparsers(dest="step", required=True)
    for step, help_text in (("init", "Write a blank annotation template"),
                            ("freeze", "Freeze rankings and create a blind packet"),
                            ("lock", "Lock reading decisions before source review"),
                            ("audit", "Lock follow-ups and prepare a claim audit"),
                            ("score", "Recompute one paired block and write the report")):
        parser = steps.add_parser(step, help=help_text)
        if step in {"init", "freeze"}:
            parser.add_argument("snapshot", type=Path)
            if step == "freeze":
                parser.add_argument("annotations", type=Path)
            parser.add_argument("-o", "--out", required=True, type=Path, help="New file or round directory")
        else:
            parser.add_argument("directory", type=Path)
            parser.add_argument({"lock": "answers", "audit": "review", "score": "checks"}[step], type=Path)
