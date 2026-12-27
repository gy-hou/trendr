"""Attach local-only holdings and a dated, source-linked research digest.

These sidecars never enter a trial, blind ballot or portable Paper Scout pool.
"""

from datetime import date
import json
from pathlib import Path
import re
from urllib.parse import urlsplit


def _read(path):
    obj = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(obj, dict):
        raise ValueError(f"Expected an object in {path.name}")
    return obj


def _check_text(row, fields):
    if not isinstance(row, dict) or any(
        not isinstance(row.get(f), str) or not row[f].strip() for f in fields.split()
    ):
        raise ValueError(f"Missing required fields: {fields}")


def _url(value):
    if not isinstance(value, str) or not value.startswith("https://") or not urlsplit(value).hostname:
        raise ValueError(f"Expected an HTTPS research source: {value!r}")
    return value


def _institutions(obj):
    if not isinstance(obj, dict) or not isinstance(obj.get("institutions"), list):
        raise ValueError("Expected an institution list")
    if not all(isinstance(i, str) and i.strip() for i in obj["institutions"]):
        raise ValueError("Invalid institution")
    if obj["institutions"]:
        _check_text(obj, "basis")
    for key in ("source", "latestSource"):
        if obj.get(key):
            _url(obj[key])
    return obj


def _shelf(directory, target):
    holdings = _read(directory / "馆藏.json")
    labels = _read(directory / "本地机构.json")
    seen = set()
    for p in holdings["items"]:
        _check_text(p, "id category key title topic")
        if p["id"] in seen or p["category"] not in ("A", "B", "C", "R") or not p["files"]:
            raise ValueError(f"Invalid holding {p['id']}")
        seen.add(p["id"])
        for f in p["files"]:
            if not re.fullmatch(r"[a-f0-9]{64}", f["sha256"]):
                raise ValueError("Invalid PDF reference")
            pdf = target.parent / "馆藏原文" / (f["sha256"] + ".pdf")
            if not pdf.is_file() or pdf.is_symlink():
                raise ValueError(f"Missing local copy for {p['id']}")
        info = labels.get(p["id"], {"institutions": []})
        if info.get("key") and info["key"] != p["key"]:
            raise ValueError(f"Affiliation index needs review: {p['id']}")
        p["byline"] = _institutions(info)
    return holdings


def _chronology(root):
    settings = _read(root / "设置.json")
    baseline = date.fromisoformat(settings["baseline"])
    allowed = settings.get("allowedCountries")
    if "allowedCountries" in settings and (
        not isinstance(allowed, list)
        or not allowed
        or not all(isinstance(name, str) and name.strip() for name in allowed)
        or len(set(allowed)) != len(allowed)
    ):
        raise ValueError("Invalid allowedCountries in digest settings")
    orgs, entries, issues = {}, [], []
    for kind, filename in (("school", "高校.json"), ("lab", "实验室.json")):
        data = _read(root / filename)
        for org in data["orgs"]:
            _check_text(org, "id name group country focus url region")
            if allowed is not None and org["country"] not in allowed:
                raise ValueError(f"Institution outside the monitored countries: {org['id']}")
            if org["region"] not in {"北美洲", "南美洲", "欧洲", "亚洲", "非洲", "大洋洲", "南极洲"}:
                raise ValueError(f"Invalid region for {org['id']}")
            aliases = org.get("bylineNames", [])
            if not isinstance(aliases, list) or any(
                not isinstance(a, str) or not a.strip() for a in aliases
            ):
                raise ValueError(f"Invalid byline aliases for {org['id']}")
            if not re.fullmatch(r"[a-z0-9_-]+", org["id"]) or org["id"] in orgs:
                raise ValueError(f"Duplicate or invalid institution: {org['id']}")
            _url(org["url"])
            if org.get("location_url"):
                _url(org["location_url"])
            orgs[org["id"]] = dict(org, kind=kind)
        entries.extend(data["items"])

    if (root / "检索入口.json").exists():
        feeds = _read(root / "检索入口.json")
        if set(feeds) != set(orgs):
            raise ValueError("Missing monitored research feeds")
        for key, urls in feeds.items():
            if not isinstance(urls, list) or not urls:
                raise ValueError("Missing research source list")
            orgs[key]["feeds"] = [_url(url) for url in urls]

    seen = set()

    def append_issue(stamp, items, checks):
        stamp_date = date.fromisoformat(stamp)
        if stamp != stamp_date.isoformat() or not isinstance(items, list):
            raise ValueError("Invalid issue file")
        if issues and stamp <= issues[-1]["stamp"]:
            raise ValueError("New issues must follow the initial collection date")
        for item in items:
            _check_text(item, "org title url topic summary question source")
            if item["org"] not in orgs:
                raise ValueError(f"Unknown institution: {item['org']}")
            _url(item["url"])
            if item.get("evidence_url"):
                _url(item["evidence_url"])
            published = item.get("date", "")
            if issues and (not isinstance(published, str) or len(published) != 10):
                raise ValueError("Weekly sources must give a publication day")
            if published:
                if not re.fullmatch(r"\d{4}(-\d{2}(-\d{2})?)?", published):
                    raise ValueError(f"Invalid public date {published}")
                suffix = {4: "-01-01", 7: "-01", 10: ""}[len(published)]
                age = (stamp_date - date.fromisoformat(published + suffix)).days
                if issues and age > 7:
                    raise ValueError("Source outside the weekly window")
                if age < 0:
                    raise ValueError("Source published after issue date")
            fingerprint = item["url"].split("#", 1)[0].split("?", 1)[0].rstrip("/")
            key = (item["org"], fingerprint)
            if key in seen:
                raise ValueError(f"Repeated digest item: {key}")
            seen.add(key)
        issues.append({"stamp": stamp, "items": items, "checks": checks})

    append_issue(baseline.isoformat(), entries, [])
    for path in sorted((root / "周报").glob("*.json")):
        doc = _read(path)
        checks = doc["checks"]
        if len(checks) != len(orgs) or {c["org"] for c in checks} != set(orgs):
            raise ValueError("Every institution needs a coverage outcome in the weekly log")
        for c in checks:
            if c["status"] not in ("ok", "partial", "failed"):
                raise ValueError("Invalid source status")
            _check_text(c, "note")
            _url(c["url"])
        failed = {c["org"] for c in checks if c["status"] == "failed"}
        if any(i["org"] in failed for i in doc["items"]):
            raise ValueError("A failed source cannot supply new entries")
        append_issue(path.stem, doc["items"], checks)
    return {**settings, "orgs": list(orgs.values()), "issues": issues}


def resources(directory, target):
    if directory is None:
        return {}
    directory = Path(directory)
    labels = _read(directory / "候选机构.json")
    for record in labels.values():
        _institutions(record)
        if record["institutions"]:
            _url(record.get("source"))
    return {
        "holdings": _shelf(directory, target),
        "affiliations": labels,
        "digest": _chronology(directory / "全球观察"),
    }
