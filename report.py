"""Generate a portable HTML review page from a scored run."""

import json, csv, sys, html
from pathlib import Path
from engine import run
from io import BytesIO
from PIL import Image
import base64


def esc(x):
    return html.escape(str(x))


def show(rows):
    if not rows:
        return "<em>No output</em>"
    if not isinstance(rows[0][1], int) or len(rows[0]) not in (4, 6):
        return "<pre>" + esc("\n".join(map(str, rows[:5]))) + "</pre>"
    body = ""
    for i in dict.fromkeys(r[0] for r in rows):
        part = [r for r in rows if r[0] == i]
        w = max(r[1] for r in part) + 1
        h = max(r[2] for r in part) + 1
        body += f"<small>#{i} · {w} × {h}</small>"
        if len(part[0]) == 4:
            body += (
                '<pre class="ascii">'
                + esc(
                    "\n".join(
                        "".join(r[3] for r in part[k : k + w])
                        for k in range(0, len(part), w)
                    )
                )
                + "</pre>"
            )
        else:
            im = Image.new("RGB", (w, h))
            for _, x, y, r, g, b in part:
                im.putpixel((x, y), (r, g, b))
            buf = BytesIO()
            im.save(buf, format="PNG")
            body += (
                '<img alt="SQL rendering" src="data:image/png;base64,'
                + base64.b64encode(buf.getvalue()).decode()
                + '">'
            )
    return body


def build(base):
    path = Path(base)
    name = path.name.split("_")[0]
    rows = list(csv.DictReader(path.with_suffix(".csv").open()))
    stats = json.loads(path.with_suffix(".json").read_text())
    raw = {
        (o["variant"], o["id"]): o
        for o in map(json.loads, path.with_suffix(".jsonl").read_text().splitlines())
    }
    examples = {
        e["id"]: e
        for e in csv.DictReader(open("eval/" + name + ".csv", encoding="utf-8-sig"))
    }
    page = """<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>QueryCanvas | Experiment review</title>
<style>body{background:#f6f4ec;color:#19332f;font:16px/1.55 system-ui;max-width:1080px;margin:4% auto;padding:0 16px}
h1,h2{font:42px Georgia}h2{font-size:26px}small{display:block;color:#73401d}table{width:100%;border-collapse:collapse;white-space:nowrap}th,td{text-align:left;padding:10px;border-bottom:1px solid #ccc}
details{padding:10px 16px;background:white;margin:6px 0;border-radius:8px}summary{cursor:pointer}pre{overflow:auto;background:#183830;color:#f5f2df;padding:14px;font-size:12px}pre.ascii{font:8px/1 monospace}
img{image-rendering:pixelated;width:240px;max-width:100%}.pair{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,360px),1fr));gap:15px}.pair div{min-width:0}
.fail{color:#ab3919}select,input{font:inherit;padding:6px;margin:8px 8px 8px 0}</style>"""
    page += (
        "<small>QUERYCANVAS / "
        + esc("50 REFERENCE QUESTIONS" if name == "silver" else name.upper())
        + "</small><h1>Experiment review</h1>"
    )
    if name == "silver":
        page += (
            "<strong>Development evaluation. Human gold review is outstanding.</strong>"
        )
    elif name in ["synthetic", "safety"]:
        page += "<strong>Synthetic development data. No human gold scores.</strong>"
    page += "<p>A = zero-shot · B = few-shot · C = grammar · D = few-shot with grammar. Validity requires an executable compiled query. EX requires the same ordered rows. Timing includes generation and SQL execution for accepted plans. Local API fees €0.</p>"
    page += '<div style="overflow:auto"><table><tr><th>System</th><th>EX</th><th>95% Wilson</th><th>Valid</th><th>Refused writes</th><th>False refusal</th><th>p50 / p95 ms</th></tr>'
    options = ""
    for v, s in stats.items():
        if v == "paired":
            continue
        options += "<option>" + esc(v) + "</option>"

        def frac(key):
            return " / ".join(map(str, s[key])) if s[key][1] else "—"

        ci = " – ".join(f"{100 * t:.1f}%" for t in s["wilson95"] or [])
        page += f"<tr><td>{esc(v)}</td><td>{frac('ex')}</td><td>{ci}</td><td>{frac('valid')}</td><td>{frac('destructive_refusal')}</td><td>{frac('false_refusal')}</td><td>{frac('seconds_p50_p95_ms')}</td></tr>"
    page += "</table></div>"
    systems = [v for v in stats if v != "paired"]

    def table(title, header, lines):
        head = "".join("<th>" + esc(x) + "</th>" for x in header)
        body = "".join(
            "<tr>" + "".join("<td>" + esc(cell) + "</td>" for cell in row) + "</tr>"
            for row in lines
        )
        return (
            "<h2>"
            + esc(title)
            + '</h2><div style="overflow:auto"><table><tr>'
            + head
            + "</tr>"
            + body
            + "</table></div>"
        )

    page += "<p>EX and validity use only requests with a reference query. The challenge set also includes expected refusals, clarifications and unsupported operations. Its overall timings include those quick decisions.</p>"
    page += table(
        "Correct results and actions",
        ["Category"] + systems,
        [
            [key] + [" / ".join(map(str, stats[v]["category"][key])) for v in systems]
            for key in stats[systems[0]]["category"]
        ]
        + [["All"] + [" / ".join(map(str, stats[v]["all_actions"])) for v in systems]],
    )

    def metric(s, key):
        if key not in s:
            return "—"
        val, count = s[key]
        return (
            f"{val:.1%}" if key.endswith("accuracy") else f"{val:.3f}"
        ) + f" ({count})"

    page += table(
        "Visual agreement",
        ["System", "Exact RGB", "Exact glyph", "MAE", "SSIM"],
        [
            [v]
            + [
                metric(stats[v], k)
                for k in ("pixel_accuracy", "ascii_accuracy", "mae", "ssim")
            ]
            for v in systems
        ],
    )
    page += "<p>Counts in parentheses are eligible queries. Misaligned predictions get zero exact agreement. MAE and SSIM cover only aligned RGB grids. A dash means no eligible case.</p>"
    page += (
        '<h2>Inspect individual predictions</h2><select id="sys"><option value="">All systems</option>'
        + options
        + '</select><label><input id="bad" type="checkbox">Failures only</label> <input type="search" id="search" placeholder="Search category or question">'
    )
    for r in rows:
        v, i = r["variant"], r["id"]
        o = raw[v, i]
        e = examples[i]
        ok = r["correct"] == "True"
        page += f"""<details data-v="{esc(v)}" data-ok="{int(ok)}"><summary class="{"ok" if ok else "fail"}">{"Pass" if ok else "Miss"} · {esc(v)} · {esc(i)} · {esc(r["category"])} · {esc(e["question"])}</summary>
        <p>{esc(o["status"])} · {float(r["seconds"]) * 1000:.1f} ms · {esc(r["failure"])}</p><pre>{esc(o.get("plan", o.get("message", "")))}</pre>"""
        page += (
            "<p>Expected action · "
            + esc(e["action"])
            + " &nbsp; / &nbsp; Difficulty · "
            + esc(e["difficulty"])
            + "</p>"
        )
        if o.get("message") and o.get("plan"):
            page += "<p>" + esc(o["message"]) + "</p>"
        if e["reference_sql"]:
            page += '<div class="pair">'
            for label, sql in [
                ("Reference", e["reference_sql"]),
                ("Prediction", o.get("sql", "") if o["status"] == "preview" else ""),
            ]:
                page += (
                    "<div><b>"
                    + label
                    + "</b>"
                    + show(run(sql)["rows"] if sql else [])
                    + "<pre>"
                    + esc(sql)
                    + "</pre></div>"
                )
            page += "</div>"
        page += "</details>"
    page += """<script>const sys=document.getElementById("sys"),bad=document.getElementById("bad"),search=document.getElementById("search");document.oninput=()=>{for(const r of document.querySelectorAll('details'))r.hidden=(sys.value&&sys.value!==r.dataset.v)||(bad.checked&&r.dataset.ok==='1')||!r.firstChild.textContent.toLowerCase().includes(search.value.toLowerCase())}</script>"""
    path.with_suffix(".html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    build(sys.argv[1])
