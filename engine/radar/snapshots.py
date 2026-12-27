"""Read-only comparison of local Paper Scout tables and their search logs.

Statuses describe observed IDs and versions, never publication dates. Keep
source rows in file order so the reader can take users back to the evidence.
"""

import csv
import math
import re
import unicodedata
from collections import Counter
from datetime import date
from pathlib import Path
from urllib.parse import unquote

from engine.artifacts.paths import ArtifactPaths
from engine.validators import ArtifactValidator

FIELDS = (
    "paper_id,title,authors,year,source,venue,citation_count,"
    "relevance_score,has_code,abstract_snippet"
).split(",")

_SOURCES = (
    "arxiv", "semantic_scholar", "openalex", "pubmed", "crossref", "dblp",
    "europepmc", "biorxiv", "paperswithcode",
)
_SOURCE_KEYS = {name.replace("_", ""): name for name in _SOURCES}
_FAILURE = re.compile(
    r"\b(?:errors?|fail(?:ed|ure)?|timeout|timed out|blocked|invalid|malformed|"
    r"could not resolve|unavailable|http\s*[45]\d\d|[45]\d\d(?!\s+(?:results?|hits?|papers?)))\b"
    r"|失败|超时|解析错误|受阻", re.I,
)
_DETAILS = {
    "blocked": "日志显示所列来源均未成功响应，不能据此判断没有相关论文。",
    "empty": "日志显示所列来源均有有效响应，候选表为空。",
    "partial": "仅部分检索有可确认的有效响应，覆盖不完整。",
    "fallback": "检索日志记录了备用检索。候选表的来源分布不代表各接口均可用。",
    "ok": "日志中列出的检索均有有效响应。",
    "unknown": "检索日志信息不足，无法确认来源覆盖。",
}


def identity(raw: str) -> tuple[str, str | None]:
    """Normalize a DOI, modern/legacy arXiv ID or opaque source identifier."""
    key = raw.casefold().strip()
    if re.match(r"^https?://(?:(?:dx\.)?doi\.org|(?:www\.)?arxiv\.org)/", key):
        key = unquote(re.split(r"[?#]", key, maxsplit=1)[0]).casefold()
    key = re.sub(r"^(?:doi:\s*|https?://(?:dx\.)?doi\.org/)", "", key)
    arxiv = re.fullmatch(
        r"(?:10\.48550/arxiv\.|arxiv:\s*|https?://(?:www\.)?arxiv\.org/(?:abs|pdf)/)?"
        r"(\d{4}\.\d{4,5}|[a-z.-]+/\d{7})(v\d+)?(?:\.pdf)?/?", key,
    )
    return arxiv.groups() if arxiv else (key, None)


def _read_rows(files: ArtifactPaths) -> list[dict]:
    for result in (ArtifactValidator.validate_candidates_csv(files.candidates, min_rows=0),
                   ArtifactValidator.validate_search_log(files.search_log)):
        if not result.ok:
            raise ValueError(f"{files.project_dir}: {result.message}")
    records = []
    with files.candidates.open(encoding="utf-8", newline="") as stream:
        rows = csv.DictReader(stream, strict=True)
        if rows.fieldnames != FIELDS:
            raise ValueError(f"{files.candidates}: expected the 10 Paper Scout columns in order")
        for row in rows:
            where = f"{files.candidates}:{rows.line_num}"
            if (None in row or None in row.values() or not identity(row["paper_id"])[0]
                    or not row["title"].strip() or not re.fullmatch(r"[A-Za-z0-9_-]+", row["source"])):
                raise ValueError(f"{where}: invalid Paper Scout record")
            try:
                score = float(row["relevance_score"])
            except ValueError as exc:
                raise ValueError(f"{where}: invalid relevance_score") from exc
            if not math.isfinite(score) or not 1 <= score <= 5:
                raise ValueError(f"{where}: relevance_score outside 1–5")
            records.append(row)
    return records


def _source_key(label: str) -> str:
    return _SOURCE_KEYS.get(re.sub(r"[\s_-]+", "", label.casefold()).removesuffix("api"), "")


def _sources(log: str) -> list[dict]:
    """Parse documented Paper Scout result lines, keeping repeated attempts."""
    attempts = []
    selected = []
    for label, outcome in re.findall(r"^[-*]\s+([^:\n]+):[ \t]*(.*)$", log, re.M):
        if label.casefold().replace(" ", "_") == "selected_sources":
            selected.extend(_source_key(name) for name in re.split(r"[+,/]", outcome))
            continue
        source = _source_key(label)
        if not source:
            continue
        count = re.match(r"^(\d+)(?:\s+(?:results?|hits?|papers?)\b|\s*$)", outcome, re.I)
        value = int(count[1]) if count else None
        if _FAILURE.search(outcome):
            status, value = "failed", None
        elif value is not None:
            status = "ok" if value else "empty"
        else:
            status = "unknown"
        attempts.append({"source": source, "status": status, "count": value})
    present = {attempt["source"] for attempt in attempts}
    for name in dict.fromkeys(selected):
        if name and name not in present:
            attempts.append({"source": name, "status": "unknown", "count": None})
    return attempts


def _metadata(log: str, size: int, history_sizes: list[int]) -> dict:
    day = re.search(r"^Date:[ \t]*(\d{4}-\d\d-\d\d)\b", log, re.M | re.I)
    try:
        stamp = date.fromisoformat(day[1]).isoformat() if day else ""
    except ValueError:
        stamp = ""
    query = re.search(r"^#{1,3} +Query(?: +\d+)?:[ \t]*(?:\"([^\"\n]*)\"|(.*))", log, re.M | re.I)
    sources = _sources(log)
    states = {item["status"] for item in sources}
    fallback = re.search(r"^[-*] +fallback[ _]triggered: *(?:yes|true)\b", log, re.M | re.I)
    if fallback:
        coverage = "fallback"
    elif states == {"failed"}:
        coverage = "blocked"
    elif states & {"ok", "empty"}:
        if states & {"failed", "unknown"}:
            coverage = "partial"
        else:
            coverage = "ok" if size else "empty"
    else:
        coverage = "unknown"
    return {
        "date": stamp, "query": (query[1] or query[2] or "").strip() if query else "",
        "coverage": coverage, "detail": _DETAILS[coverage],
        "history_sizes": history_sizes, "sources": sources,
    }


def timeline(current: Path, history: list[Path]) -> list[dict]:
    """Return each round against only its predecessors, in the requested order.

    Unknown dates remain unknown. Compare known dates across any gaps, allowing
    multiple snapshots on the same date. Each input is validated and parsed once
    per timeline, even if it participates in several comparisons.
    """
    directories = [Path(path).resolve(strict=True) for path in [*history, current]]
    if len(directories) != len(set(directories)):
        raise ValueError("each snapshot directory must occur only once")

    seen: dict[str, set[str | None]] = {}
    titles = set()
    rounds, sizes, paths = [], [], []
    previous_day = ""
    for directory in directories:
        files = ArtifactPaths(directory)
        rows = _read_rows(files)
        log = files.search_log.read_text(encoding="utf-8")
        meta = _metadata(log, len(rows), sizes.copy())
        if meta["date"]:
            if meta["date"] < previous_day:
                raise ValueError(f"{directory}: snapshot date {meta['date']} precedes {previous_day}")
            previous_day = meta["date"]

        for row in rows:
            key, version = identity(row["paper_id"])
            title = re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", row["title"]).casefold())
            if key in seen:
                status = "版本待核" if version and version not in seen[key] else "已见"
            elif title and title in titles:
                status = "同题异号待核"
            else:
                status = "候选差集" if paths else "首次基线"
            seen.setdefault(key, set()).add(version)
            titles.add(title)
            row["status"] = status
        rounds.append({
            "current": str(directory), "history": paths.copy(),
            "counts": dict(Counter(row["status"] for row in rows)), "items": rows,
            "meta": meta,
        })
        paths.append(str(directory))
        sizes.append(len(rows))
    return rounds


def compare(current: Path, history: list[Path]) -> dict:
    """Compare with all supplied historical runs, then earlier rows of this run."""
    return timeline(current, history)[-1]
