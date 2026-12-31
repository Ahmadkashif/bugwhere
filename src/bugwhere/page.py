"""The demo page: a report on one side, the project's files lit up by suspicion on the other."""
import html
import json
import pathlib
import re

from .words import TOKEN, words

H = html.escape

CSS = """
:root{--ink:#17203a;--soft:#5a6480;--line:#d5dbe7;--ground:#eef1f6;--card:#fff;--heat:#c2410c;--mark:#ffdcb8;--cool:#7c8aa8}
*{box-sizing:border-box}body{margin:0;background:var(--ground);color:var(--ink);font:16px/1.55 "Avenir Next","Segoe UI",system-ui,sans-serif}
main{max-width:1120px;margin:0 auto;padding:44px 24px 72px}h1{font-size:clamp(30px,5vw,46px);line-height:1.08;letter-spacing:-.025em;margin:0 0 10px;max-width:17em;text-wrap:balance}
h2{font-size:24px;letter-spacing:-.01em;margin:56px 0 6px}p{margin:0 0 12px;max-width:66ch}.lead{font-size:18px;color:var(--soft)}.note{color:var(--soft);font-size:14px}
.two{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,7fr);gap:22px;margin-top:26px;align-items:start}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:20px 22px}.report h3{font-size:19px;line-height:1.3;margin:0 0 12px}.report p{margin:0 0 12px}
mark{background:var(--mark);color:inherit;border-radius:3px;padding:0 2px;margin:0 -2px}.tag{font-size:13px;color:var(--soft);margin:0 0 10px}
.tree{font:14px/1.3 ui-monospace,"SF Mono",Menlo,Consolas,monospace}.dir{color:var(--soft);padding:12px 0 3px}
.file{display:grid;grid-template-columns:minmax(0,12em) 1fr 3.4em;gap:12px;align-items:center;width:100%;min-height:34px;padding:4px 8px 4px 16px;border:0;border-radius:6px;background:none;color:inherit;font:inherit;text-align:left;cursor:pointer}
.file:hover{background:#f3f5f9}.file[aria-pressed=true]{background:#e6ebf5;box-shadow:inset 3px 0 var(--ink)}.file:focus-visible{outline:2px solid var(--ink);outline-offset:1px}
.bar{height:12px;border-radius:0 4px 4px 0;background:var(--heat);min-width:2px}.pc{text-align:right;font-variant-numeric:tabular-nums}
.why{margin-top:22px}.why h3{font:600 17px ui-monospace,Menlo,Consolas,monospace;margin:0 0 8px;overflow-wrap:anywhere}.why ul{margin:0 0 14px;padding-left:20px}.why li{margin:3px 0}
pre{margin:0;padding:14px 16px;background:#17203a;color:#e8ecf6;border-radius:8px;overflow-x:auto;font:13px/1.55 ui-monospace,Menlo,Consolas,monospace}pre mark{background:#8a3a10;color:#fff}
.big{display:grid;grid-template-columns:repeat(3,1fr);gap:22px;margin:18px 0 26px}.big b{display:block;font-size:34px;letter-spacing:-.02em;line-height:1.15}.big span{font-size:14px;color:var(--soft)}
.dots{display:grid;grid-template-columns:minmax(0,15em) 1fr;gap:0 16px;font-size:14px;align-items:center}.dots .n{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.track{position:relative;height:28px;border-bottom:1px solid var(--line)}.track i{position:absolute;top:50%;width:12px;height:12px;margin:-6px 0 0 -6px;border-radius:50%;border:2px solid var(--card)}
.track i.a{background:var(--heat);width:14px;height:14px;margin:-7px 0 0 -7px}.track i.b{background:var(--cool)}.track u{position:absolute;top:50%;height:2px;margin-top:-1px;background:var(--line)}
.axis{display:flex;justify-content:space-between;color:var(--soft);font-size:12px;padding-top:4px}.key{display:flex;gap:20px;flex-wrap:wrap;font-size:14px;margin:0 0 10px}.key i{display:inline-block;width:12px;height:12px;border-radius:50%;margin-right:7px;vertical-align:-1px}
table{border-collapse:collapse;width:100%;font-size:15px}th,td{text-align:right;padding:8px 10px;border-bottom:1px solid var(--line);font-variant-numeric:tabular-nums}th:first-child,td:first-child{text-align:left;padding-left:0}th{font-weight:600;color:var(--soft);font-size:13px}.scroll{overflow-x:auto}
@media(max-width:760px){main{padding:28px 16px 48px}.two,.big{grid-template-columns:minmax(0,1fr)}.big{gap:12px}.card{padding:16px}.file{grid-template-columns:minmax(0,9.5em) 1fr 2.8em;gap:8px;padding-left:8px;min-height:44px}.dots{grid-template-columns:minmax(0,1fr);gap:0}.dots .n{padding-top:8px}.dots .blank{display:none}}
"""

JS = """
const D=JSON.parse(document.getElementById('d').textContent);const show=p=>{const f=D[p];document.querySelectorAll('.file').forEach(b=>b.setAttribute('aria-pressed',b.dataset.p===p));
document.getElementById('why').innerHTML=f.why;document.getElementById('report').innerHTML=f.report};
document.querySelectorAll('.file').forEach(b=>b.addEventListener('click',()=>show(b.dataset.p)));
"""


def light(text, chosen):
    """Escape a text and mark the words that a file shares with the report."""
    out, at = [], 0
    for m in TOKEN.finditer(text):
        out.append(H(text[at:m.start()]))
        out.append(f"<mark>{H(m.group())}</mark>" if chosen & set(words(m.group())) else H(m.group()))
        at = m.end()
    return "".join(out) + H(text[at:])


def report_html(title, body, chosen):
    return f"<h3>{light(title, chosen)}</h3>" + "".join(f"<p>{light(re.sub(chr(10), ' ', p), chosen)}</p>" for p in body.split("\n\n"))


def why_html(f, reasons, root, shared):
    code = pathlib.Path(root, f.path).read_text().split("\n")[f.lines[0] - 1:f.lines[1]]
    items = "".join(f"<li>{H(r)}</li>" for r in reasons(f)) or "<li>Nothing in it points to this report.</li>"
    return f"<h3>{H(f.path)}</h3><ul>{items}</ul><pre tabindex=0>{light(chr(10).join(code).rstrip(), shared)}</pre>"


def real(r):
    m, best = "bugwhere", "named files first, then best block"
    t = r["table"]
    rows = sorted(r["by_project"].items(), key=lambda kv: (-kv[1][m], kv[0]))
    x = lambda v: round(2 * max(0, v - 50), 1)      # the scale runs from 50% to 100%
    dots = "".join(
        f'<div class=n>{H(n)}</div><div class=track title="{H(n)}: bugwhere {v[m]}%, simple rule {v[best]}%, {v["reports"]} reports">'
        f'<u style="left:{x(min(v[m], v[best]))}%;width:{2 * abs(v[m] - v[best]):.1f}%"></u><i class=b style="left:{x(v[best])}%"></i><i class=a style="left:{x(v[m])}%"></i></div>' for n, v in rows)
    names = {"bugwhere": "bugwhere", best: "Files the report names, then the best 40 lines", "named files first, then words": "Files the report names, then shared words", "words in file and path": "Shared words, file and path", "words in the file": "Shared words, file only"}
    table = "".join(f"<tr><td>{names[k]}</td>" + "".join(f"<td>{t[k][c]}%</td>" for c in ("1", "3", "5", "10")) + "</tr>" for k in names)
    low = r["lead_top5"][best]
    return f"""<h2>On real bugs</h2>
<p>{r['reports']} real bug reports from {r['projects']} open-source projects that were set aside until the end. The right answer is a file that the real fix changed.</p>
<div class=big><div><b>{t[m]['5']}%</b><span>of reports have a right file in the first five</span></div>
<div><b>{t[m]['1']}%</b><span>have a right file in first place</span></div>
<div><b>{low[0]:+} points</b><span>against the best simple rule in the first five (95% interval {low[1]} to {low[2]})</span></div></div>
<div class=key><span><i style="background:var(--heat)"></i>bugwhere</span><span><i style="background:var(--cool)"></i>best simple rule: files the report names, then the best 40 lines</span></div>
<div class=dots>{dots}<div class="n blank"></div><div class=axis><span>50%</span><span>right file in the first five</span><span>100%</span></div></div>
<div class=scroll style="margin-top:28px"><table><tr><th>Right file in the first</th><th>1</th><th>3</th><th>5</th><th>10</th></tr>{table}</table></div>
<p class=note style="margin-top:12px">Every project counts the same. Python projects only. Reports: JetBrains Long Code Arena, Apache 2.0.</p>"""


def build(title, body, files, found, reasons, root):
    asked = set(words(title + " " + body))
    data, tree, last = {}, [], None
    high = max(f.chance for f in found)
    by_path = {f.path: f for f in found}
    for path in sorted(by_path):
        f = by_path[path]
        shared = asked & set(files[path].bag)
        data[path] = {"why": why_html(f, reasons, root, shared), "report": report_html(title, body, shared)}
        folder, name = path.rsplit("/", 1)
        if folder != last:
            tree.append(f"<div class=dir>{H(folder)}/</div>")
            last = folder
        pc = "&lt;1%" if f.chance < 0.005 else f"{100 * f.chance:.0f}%"
        tree.append(f'<button class=file data-p="{H(path)}" aria-pressed={"true" if f is found[0] else "false"}><span>{H(name)}</span>'
                    f'<span class=bar style="width:{100 * f.chance / high:.1f}%;opacity:{0.35 + 0.65 * f.chance / high:.2f}"></span><span class=pc>{pc}</span></button>')
    first = data[found[0].path]
    results = pathlib.Path(__file__).with_name("results.json")
    below = real(json.loads(results.read_text())) if results.exists() else ""
    blob = json.dumps(data).replace("<", "\\u003c")
    return f"""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>bugwhere</title><style>{CSS}</style>
<main><h1>Someone reports a bug. Which file do you open first?</h1>
<p class=lead>bugwhere reads the report and the project, and lights up the files where the bug probably is.</p>
<div class=two><div class="card report"><p class=tag>The bug report (made up)</p><div id=report>{first['report']}</div><p class=note>In this story the mistake is in <b>shrink.py</b>: it saves a smaller copy without turning the photo first. That is bugwhere's second guess, not its first.</p></div>
<div class=card><p class=tag>The project (made up). Longer bar, better guess. Pick a file to see why.</p><div class=tree>{''.join(tree)}</div></div></div>
<div class="card why" id=why aria-live=polite>{first['why']}</div>
{below}</main><script type="application/json" id=d>{blob}</script><script>{JS}</script></html>"""
