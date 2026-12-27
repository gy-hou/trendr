"""A separate offline ballot. The generated file never receives the source pool."""

import hashlib
import json
from pathlib import Path

from .reader import WEB, _b64


def write_ballot(directory: Path, cards: dict, answers: dict) -> None:
    """Whitelist fields so a later change to private outputs cannot leak into the page."""
    fields = ("id", "title", "version_at", "version", "abstract", "link")
    packet = {
        "round": cards["round"],
        "question": cards["question"],
        "cards": [{k: c[k] for k in fields} for c in cards["cards"]],
    }
    if cards["round"] != answers["round"] or set(answers["labels"]) != {c["id"] for c in packet["cards"]}:
        raise ValueError("盲评卡片和答题表不匹配")
    data = json.dumps(packet, ensure_ascii=False).replace("<", "\\u003c")
    css = (WEB / "style.css").read_text(encoding="utf-8")
    js = (WEB / "ballot.js").read_text(encoding="utf-8")
    digest = _b64(hashlib.sha256(js.encode()).digest())
    document = f"""<!doctype html><html lang="zh-CN">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'sha256-{digest}'; base-uri 'none'; form-action 'none'">
<title>TrendR · 独立阅读</title><style>{css}
[hidden]{{display:none!important}}
#question{{font:650 27px/1.5 var(--serif);margin:12px 0 19px}}
#abstract{{font:18px/1.8 var(--serif);margin:24px 0;white-space:pre-line}}
#title{{font:650 28px/1.24 var(--serif);margin:15px 0}}
#title,#abstract,#question{{overflow-wrap:anywhere}}
#progress,#message{{font-size:13px;color:var(--muted)}}
#pages{{display:flex;gap:7px;flex-wrap:wrap;margin-bottom:20px}}
#pages button{{background:#fff;border:1px solid var(--line);border-radius:6px;padding:6px 11px}}
#pages button[aria-current=true]{{color:white;background:#234eac}}
#form label{{display:block;margin:15px 0 6px;font-size:14px}}
#form input,#form textarea,#form select{{width:100%;background:#fafbfe;border:1px solid var(--line);border-radius:8px;padding:10px;font-size:14px}}
#form select{{appearance:auto}}#form textarea{{min-height:90px}}
#message{{margin-top:11px}}.body .btns{{flex-wrap:wrap}}
</style></head>
<body><header><div class="wrap top"><b class="word">TrendR</b><span>独立阅读</span>
<span id="progress"></span></div></header>
<main class="wrap body"><div class="eyebrow">研究问题</div><h1 id="question"></h1>
<div id="pages"></div><div class="two reading">
<article class="panel article"><div id="version" class="eyebrow"></div>
<h2 id="title"></h2><p id="abstract"></p><a id="link" target="_blank" rel="noreferrer noopener" class="soft" hidden>查看材料 ↗</a>
<div class="split"></div><div class="btns"><button id="prev" class="soft">上一篇</button>
<button id="next" class="primary">下一篇</button></div></article>
<aside class="panel notes"><h3>我的判断</h3><div id="form">
<label for="choice">阅读选择</label><select id="choice"><option value="">请选择</option>
<option>优先精读</option><option>待核实</option><option>暂时排除</option><option>缺失</option></select>
<div id="details"><label for="read_before">此前是否读过</label>
<select id="read_before"><option value="">请选择</option><option value="true">读过</option><option value="false">没读过</option></select>
<label for="reason">为什么这样选</label><textarea id="reason"></textarea>
<div id="extra"><label for="target">准备核对的表格、假设或方法</label><input id="target">
<label for="decision">可能改变的研究决定</label><input id="decision"></div></div></div>
<button id="export" class="primary wide">导出判断</button><p role="status" id="message"></p>
<small>导出后请保存文件，交由主管锁定选择。本页不显示推荐顺序或理由。</small></aside>
</div></main><script type="application/json" id="packet">{data}</script>
<script>{js}</script></body></html>"""
    with (directory / "index.html").open("x", encoding="utf-8") as f:
        f.write(document)
