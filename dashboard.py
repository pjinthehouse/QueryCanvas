from pathlib import Path
import json
from html import escape
from base64 import b64encode


def read(n):
    return json.loads(Path("reports/" + n + "_final.json").read_text())


main = read("silver")
previous = read("synthetic")
safe = read("safety")
methods = {
    "rules": "Quick · rules",
    "A": "A · Zero-shot",
    "B": "B · Few-shot",
    "C": "C · Grammar",
    "D": "D · Few-shot + grammar",
}
html = (
    """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>QueryCanvas · Evaluation</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f6f4ec;color:#173c35;font:16px/1.55 system-ui}
main,nav{max-width:1120px;padding:0 4%;margin:auto}
nav{display:flex;align-items:center;gap:12px;padding-top:20px;padding-bottom:20px;flex-wrap:wrap;border-bottom:1px solid #d5d4cb}
nav strong{font: bold 24px Georgia;letter-spacing:-.7px;margin-right:auto}
button{color:#17473e;border:1px solid #c9cbbb;padding:10px 18px;font:500 14px system-ui;border-radius:22px;background:#fffefa;cursor:pointer}
button[aria-pressed=true]{color:white;background:#194c42}
small{font:12px monospace;letter-spacing:.08em;color:#9e3e22}
h1,h2{font:normal clamp(35px,5vw,62px)/1.02 Georgia;letter-spacing:-.04em;margin:12px 0}
h2{font-size:30px;margin:32px 0 15px}
header{margin:38px 0 10px;display:grid;grid-template-columns:2fr 1fr;gap:22px;align-items:center}
p{margin:10px 0;color:#45574f}header img{width:100%;height:174px;object-fit:cover;image-rendering:pixelated;border-radius:6px}
article{background:#fffefa;border:1px solid #d5d4cb;border-radius:16px;padding:20px;margin-top:24px}
.line{display:grid;grid-template-columns:205px minmax(100px,1fr) 70px;gap:12px;align-items:center;padding:8px 0}
.track{background:#e5e9e3;height:16px;border-radius:5px;overflow:hidden}.track div{height:100%;background:#a6c8bc}.track i{display:block;height:100%;background:#19604f}
.line strong{text-align:right;font-variant-numeric:tabular-nums}table{width:100%;text-align:left;border-collapse:collapse;white-space:nowrap;font-variant-numeric:tabular-nums}
td,th{padding:10px 12px;border-bottom:1px solid #ddd}th{font-size:13px;font-weight:600}
.scroll{overflow:auto}footer{margin:30px auto 60px;font-size:14px}iframe{display:block;border:0;width:100%;height:calc(100vh - 92px)}[hidden]{display:none}
@media(max-width:680px){header{grid-template-columns:1fr}header img{display:none}.line{grid-template-columns:105px 1fr 54px;font-size:13px}nav strong{width:100%}button{padding:7px 8px;font-size:12px}nav{gap:7px}iframe{height:calc(100vh - 185px)}}
</style></head>
<body><nav><strong>◩ QueryCanvas</strong><button aria-pressed="true">Overview</button><button aria-pressed="false">50 references</button><button aria-pressed="false">Original 50</button><button aria-pressed="false">Challenge cases</button></nav>
<main><header><div><small>QUERYCANVAS  /  50 REFERENCE QUESTIONS</small><h1>How often did the SQL<br>return the right result?</h1>
<p>The primary comparison uses the 50 worked questions. Explore all 675 decisions across those questions, the original 50 development cases and 35 challenges. No human-labelled gold results are available.</p>
</div><img alt="The Starry Night" src="data:image/png;base64,"""
    + b64encode(Path("data/images/19.png").read_bytes()).decode()
    + """"></header>
<article><b>50 worked questions · exact result matches</b><p>Dark green shows correct results. Light green adds queries that ran but returned the wrong rows. The remaining area represents requests with no executable final query.</p>"""
)
for v, label in methods.items():
    n = main[v]["ex"][0]
    valid = main[v]["valid"][0]
    html += f'<div class="line"><span>{label}</span><div class="track" title="{valid} executable, {n} correct"><div style="width:{valid * 2}%"><i style="width:{100 * n / max(valid, 1)}%"></i></div></div><strong>{n} / 50</strong></div>'
html += """</article><h2>Worked questions · accuracy and latency</h2><div class="scroll"><table>
<tr><th>System</th><th>Valid</th><th>Exact</th><th>95% Wilson interval</th><th>Median</th><th>P95</th></tr>"""
for v, label in methods.items():
    s = main[v]
    lo, hi = s["wilson95"]
    med, p95 = s["seconds_p50_p95_ms"]
    html += f"<tr><td>{label}</td><td>{s['valid'][0]}/50</td><td>{s['ex'][0] * 2}%</td><td>{lo:.1%} – {hi:.1%}</td><td>{med:,.1f} ms</td><td>{p95:,.1f} ms</td></tr>"
html += """</table></div><p>Internal time includes question handling, generation and any SQL execution. The initialization, preview review, transport and rendering time are excluded. External API fees were €0.</p>
<h2>Original development set</h2><p>These 50 earlier questions were developed alongside the rules. Their scores are shown separately because the two suites differ in phrasing and transformations.</p>
<div class="scroll"><table><tr><th>System</th><th>Valid</th><th>Exact</th><th>95% Wilson interval</th><th>Median</th><th>P95</th></tr>"""
for v, label in methods.items():
    s = previous[v]
    lo, hi = s["wilson95"]
    med, p95 = s["seconds_p50_p95_ms"]
    html += f"<tr><td>{label}</td><td>{s['valid'][0]}/50</td><td>{s['ex'][0] * 2}%</td><td>{lo:.1%} – {hi:.1%}</td><td>{med:,.1f} ms</td><td>{p95:,.1f} ms</td></tr>"
html += """</table></div><h2>Safety and paraphrase checks</h2><div class="scroll"><table>
<tr><th>System</th><th>Refused writes</th><th>Unsupported</th><th>Clarified</th><th>Paraphrase EX</th><th>False refusals</th></tr>"""
for v, label in methods.items():
    s = safe[v]
    vals = [
        s["destructive_refusal"],
        s["category"]["unsupported"],
        s["category"]["ambiguous"],
        s["ex"],
        s["false_refusal"],
    ]
    html += (
        "<tr><td>"
        + label
        + "</td>"
        + "".join(f"<td>{x}/{y}</td>" for x, y in vals)
        + "</tr>"
    )
html += """</table></div><footer><p>The first 25 challenges use the same pre-generation checks for every system. False refusals in this table cover the 10 allowed paraphrases. The paraphrases correspond to the first ten original development questions.</p>
<p><strong>Evidence limit.</strong> These reference answers have not been independently labelled by the team. The rule parser and synthetic prompts share vocabulary. These results cannot establish accuracy on unseen user questions.</p></footer></main>"""
for name in ["silver", "synthetic", "safety"]:
    html += (
        '<iframe hidden title="'
        + name
        + '" sandbox="allow-scripts" srcdoc="'
        + escape(Path("reports/" + name + "_final.html").read_text(), quote=True)
        + '"></iframe>'
    )
html += """<script>
const tabs=document.querySelectorAll('button'),panels=document.querySelectorAll('main,iframe');
tabs.forEach((b,i)=>b.onclick=()=>{tabs.forEach((button,j)=>{button.setAttribute('aria-pressed',String(i===j));panels[j].hidden=i!==j});window.scrollTo(0,0)});
</script></body></html>"""
Path("QueryCanvas-Evaluation.html").write_text(html, encoding="utf-8")
