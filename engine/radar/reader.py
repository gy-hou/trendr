"""Assemble a self-contained reader from validated local Paper Scout runs."""

import base64
import hashlib
import html
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import webbrowser

from .evidence import assess_evidence
from .snapshots import timeline
from .resources import resources

WEB = Path(__file__).parent / "web"
SCRIPTS = ("model", "layout", "library", "reader", "tracking", "data", "collection", "digest", "events")
MARKER = '<meta name="generator" content="TrendR Radar">'
DEFAULT_PROFILE = {
    "topics": [{
        "name": "全部研究方向", "question": "什么发现会改变下一步研究决定？",
        "include": "*", "exclude": "",
    }],
}


def _json_file(path):
    def reject(value):
        raise ValueError(f"{path}: non-finite number {value}")
    return json.loads(Path(path).read_text(encoding="utf-8"), parse_constant=reject)


def _profile(path):
    profile = _json_file(path) if path else DEFAULT_PROFILE
    topics = profile.get("topics") if isinstance(profile, dict) else None
    if not isinstance(topics, list) or not topics:
        raise ValueError("Expected a profile with at least one topic")
    names = set()
    for t in topics:
        if not isinstance(t, dict) or not all(isinstance(t.get(k), str) for k in
                                               ("name", "question", "include", "exclude")):
            raise ValueError("Each topic needs name, question, include and exclude")
        if not t["name"].strip() or t["name"] in names or not t["include"].strip():
            raise ValueError("Topic names must be unique and include terms cannot be empty")
        names.add(t["name"])
    hints = profile.get("hints", {})
    if not isinstance(hints, dict) or not all(
        isinstance(h, dict) and all(isinstance(v, str) for v in h.values())
        for h in hints.values()
    ):
        raise ValueError("Expected hints indexed by Paper Scout paper_id")
    return {"topics": topics, "hints": hints}


def _study(path):
    """Markdown rendering is optional. Never load scripts or remote assets from it."""
    if not path:
        return ""
    source = Path(path).read_text(encoding="utf-8")
    if shutil.which("pandoc"):
        result = subprocess.run(
            ["pandoc", "--from=gfm-raw_html", "-t", "html5", "--wrap=none"],
            input=source, capture_output=True, encoding="utf-8", check=True,
        )
        return result.stdout
    return "<pre>" + html.escape(source) + "</pre>"


def _evidence(path, rows):
    if not path:
        return {}
    records = _json_file(path)
    if not isinstance(records, list):
        raise ValueError("Expected evidence JSON array")
    by_id = {}
    ids = {r["paper_id"] for r in rows}
    for r in records:
        pid = r.get("paper_id") if isinstance(r, dict) else None
        if not isinstance(pid, str) or pid not in ids:
            raise ValueError(f"Evidence does not refer to a current paper: {pid!r}")
        by_id.setdefault(pid, []).append({
            **assess_evidence(r), **{k: r.get(k, "") for k in ("version", "locator", "quote")},
        })
    return by_id


def build_data(current, history, evidence=None):
    """Publish run labels rather than the user's absolute paths."""
    frames = list(timeline(current, history))
    for frame in frames:
        frame["current"] = Path(frame["current"]).name
        frame["history"] = [Path(d).name for d in frame["history"]]
    for f in frames:
        f["source_rows"] = list(range(1, len(f["items"]) + 1))
    if evidence:
        frames[-1]["checks"] = _evidence(evidence, frames[-1]["items"])
    return frames


def _b64(data):
    return base64.b64encode(data).decode("ascii")


def render(frames, profile=None, plan=None, extras=None):
    """Use the very same JS for built-in, imported and earlier snapshots."""
    def read(name):
        return (WEB / name).read_text(encoding="utf-8")

    profile_data = _profile(profile)
    revision = hashlib.sha256(json.dumps([frames, profile_data], sort_keys=True).encode()).hexdigest()[:20]
    payload = json.dumps(
        {"build": revision, "frames": frames, **profile_data, **(extras or {})}, ensure_ascii=False, allow_nan=False,
        separators=(",", ":"),
    ).replace("<", "\\u003c")
    icons = read("icons.json")
    script = "\n".join(["'use strict';", f"const ICONS={icons};",
                        "const DATA=JSON.parse(document.getElementById('payload').textContent);",
                        *(read(part + ".js") for part in SCRIPTS)])
    digest = _b64(hashlib.sha256(script.encode()).digest())
    img = _b64((WEB / "landscape.png").read_bytes())
    license_text = read("LUCIDE-LICENSE.txt").replace("--", "—")
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">{MARKER}
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'sha256-{digest}'; base-uri 'none'; form-action 'none'">
<title>TrendR · 前沿雷达</title>
<style>{read('style.css')}
{read('collections.css')}
.hero{{background-image:url('data:image/png;base64,{img}')}}</style></head>
<body><header id="bar"></header><main id="main"></main><dialog id="modal"></dialog>
<div id="toast" role="status"></div><template id="study">{_study(plan)}</template>
<!-- Icons from Lucide
{license_text} -->
<script type="application/json" id="payload">{payload}</script>
<script>{script}</script></body></html>
"""


def _atomic_write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     delete=False, prefix=".radar-") as f:
        temp = Path(f.name)
        try:
            f.write(content)
            f.close()
            os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)


def run(args):
    output = args.output.expanduser().absolute()
    snapshot = args.snapshot.expanduser().absolute() if args.snapshot else None
    if output.suffix.lower() != ".html" or (snapshot and snapshot.suffix.lower() != ".json"):
        raise ValueError("Use an .html output and a .json snapshot")
    for target in [output, snapshot]:
        if target and (target.is_symlink() or target.exists() and not target.is_file()):
            raise ValueError(f"Not a regular output file: {target}")
    if output.exists():
        with output.open(encoding="utf-8") as old:
            if MARKER not in old.read(512):
                raise ValueError(f"Refusing to overwrite an unrelated HTML file: {output}")
    if snapshot and snapshot.exists():
        previous = _json_file(snapshot)
        if not isinstance(previous, dict) or not {"items", "history", "current"} <= previous.keys():
            raise ValueError(f"Refusing to overwrite unrelated JSON: {snapshot}")
    frames = build_data(args.current, args.history, args.evidence)
    page = render(frames, args.profile, args.plan, resources(args.resources, output))
    latest = frames[-1]
    if snapshot:
        _atomic_write(snapshot, json.dumps(latest, ensure_ascii=False, indent=2) + "\n")
    _atomic_write(output, page)
    print(f"{len(frames)} 轮 · {len(latest['items'])} 条候选 · "
          f"{latest['counts']} · {latest['meta']['coverage']}")
    print(output)
    if args.open and not webbrowser.open(output.as_uri()):
        print("浏览器未能自动打开。请用浏览器打开上面的 HTML 文件。")
    return 0


def register(subparsers):
    parser = subparsers.add_parser("radar", help="Build an offline Paper Scout reading center")
    parser.add_argument("current", type=Path, help="Current Paper Scout directory")
    parser.add_argument("--history", type=Path, nargs="+", default=[],
                        help="Earlier runs on the same question, oldest first")
    parser.add_argument("-o", "--output", type=Path, default=Path("radar.html"))
    parser.add_argument("--snapshot", type=Path, help="Also save the current comparison as JSON")
    parser.add_argument("--profile", type=Path, help="Topics and optional editorial hints (JSON)")
    parser.add_argument("--evidence", type=Path, help="Manual quantitative comparisons (JSON)")
    parser.add_argument("--plan", type=Path, help="Optional local Markdown study plan")
    parser.add_argument("--resources", type=Path, help="Local-only holdings, affiliations and institutional digest")
    parser.add_argument("--open", action="store_true", help="Open the generated local HTML")
    parser.set_defaults(handler=run)
