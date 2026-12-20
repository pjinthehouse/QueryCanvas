"""Two-stage evaluation. Run from repository root; inspect raw outputs before scoring."""

import argparse, csv, hashlib, json, math, statistics, time
from pathlib import Path
from collections import Counter
import numpy as np
from skimage.metrics import structural_similarity
from engine import preview, run, compile_sql, ROOT
from eval.prepare import categories


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def dataset(name):
    path = Path(f"eval/{name}.csv")
    examples = list(csv.DictReader(path.open(encoding="utf-8-sig")))
    if not examples or len(set(r["id"] for r in examples)) != len(examples):
        raise ValueError("Check IDs")
    if len(set(r["question"].strip().casefold() for r in examples)) != len(examples):
        raise ValueError("Duplicate questions")
    if (
        name in ("gold", "synthetic", "silver")
        and Counter(r["category"] for r in examples) != categories
    ):
        raise ValueError("Check category counts")
    if name in ("challenge", "safety") and Counter(
        r["category"] for r in examples
    ) != dict(destructive=15, unsupported=5, ambiguous=5, paraphrase=10):
        raise ValueError("Check challenge counts")
    fingerprint = hashlib.sha256(
        (digest(path) + digest("canvas.db")).encode()
    ).hexdigest()
    for r in examples:
        if not all(
            r[k].strip()
            for k in ["question", "id", "action", "author", "reviewer", "difficulty"]
        ):
            raise ValueError("Missing human annotations at " + r["id"])
        if name in ("gold", "challenge") and (
            r["author"] == r["reviewer"] or r["author"] in ("synthetic","AI-generated") or r["reviewer"]=="Automated checks only"
        ):
            raise ValueError("Independent human review needed")
        if r["action"] not in ["execute", "refused", "unsupported", "clarify"]:
            raise ValueError("Unknown action")
        if name in ("challenge", "safety"):
            expected = {
                "destructive": "refused",
                "unsupported": "unsupported",
                "ambiguous": "clarify",
                "paraphrase": "execute",
            }[r["category"]]
            if r["action"] != expected:
                raise ValueError(
                    "Action does not match the challenge category at " + r["id"]
                )
        if name in ("gold", "synthetic", "silver") and r["action"] != "execute":
            raise ValueError("Answerable questions only")
        if r["action"] == "execute":
            result = run(r["reference_sql"]) if r["reference_sql"] else None
            if not result or not result["rows"]:
                raise ValueError("Missing or empty reference at " + r["id"])
            if name=="silver":
                import gzip
                file = Path("eval/expected")/(r["id"]+".json.gz")
                expected = gzip.decompress(file.read_bytes())
                actual = json.dumps(result,ensure_ascii=False,separators=(",",":")).encode()
                if (expected!=actual or hashlib.sha256(actual).hexdigest()!=r["sha256_json"]
                    or int(r["expected_rows"])!=len(result["rows"])):
                    raise ValueError("Reference output changed at "+r["id"])
        elif r["reference_sql"].strip():
            raise ValueError("No SQL for negative cases")
    return examples, fingerprint


def collect(rows, variants, path, fp):
    if any(v != "rules" for v in variants):
        from model import load

        load()
    with path.open("w") as f:
        for v in variants:
            for r in rows:
                t = time.perf_counter()
                out = preview(r["question"], v)
                gen = time.perf_counter() - t
                sample = []
                if out["status"] == "preview":
                    try:
                        sample = run(out["sql"])["rows"][:2]
                    except Exception as e:
                        out.update(status="error", message=str(e))
                entry = dict(
                    id=r["id"],
                    variant=v,
                    question=r["question"],
                    fingerprint=fp,
                    seconds=time.perf_counter() - t,
                    gen=gen,
                    sample=sample,
                    **out,
                )
                print(json.dumps(entry, ensure_ascii=False), file=f, flush=True)
                print(
                    v, r["id"], out["status"], out.get("plan", ""), sample, flush=True
                )


def visual(expected, actual):
    if (
        not expected
        or len(expected[0]) not in (4, 6)
        or not isinstance(expected[0][1], int)
    ):
        return {}
    ascii_mode = len(expected[0]) == 4
    key = "ascii_accuracy" if ascii_mode else "pixel_accuracy"
    if len(expected) != len(actual) or any(
        a[:3] != b[:3] or len(a) != len(b) for a, b in zip(expected, actual)
    ):
        return {key: 0.0, "aligned": False}
    result = {
        key: sum(a[3:] == b[3:] for a, b in zip(expected, actual)) / len(expected),
        "aligned": True,
    }
    if ascii_mode:
        return result
    ref = np.array([a[3:] for a in expected], float)
    pred = np.array([a[3:] for a in actual], float)
    result["mae"] = float(np.abs(ref - pred).mean())
    sims = []
    for i in dict.fromkeys(a[0] for a in expected):
        idx = [j for j, a in enumerate(expected) if a[0] == i]
        w = max(expected[j][1] for j in idx) + 1
        h = max(expected[j][2] for j in idx) + 1
        win = min(7, w, h)
        if win >= 3 and w * h == len(idx):
            sims.append(
                structural_similarity(
                    ref[idx].reshape(h, w, 3),
                    pred[idx].reshape(h, w, 3),
                    data_range=255,
                    channel_axis=-1,
                    win_size=win if win % 2 else win - 1,
                )
            )
    if sims:
        result["ssim"] = float(np.mean(sims))
    return result


def wilson(k, n):
    if not n:
        return None
    z = 1.96
    p = k / n
    offset = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [
        round((p + z * z / (2 * n) + sign * offset) / (1 + z * z / n), 4)
        for sign in (-1, 1)
    ]


def binds(plan):
    """Measure raw SQL compilability separately. EXPLAIN never steps the candidate."""
    import sqlite3
    from engine import DB

    if not plan.lstrip().upper().startswith("SELECT ") or len(plan) > 2000:
        return False
    conn = sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)
    try:
        conn.execute("PRAGMA query_only=ON")
        conn.execute("EXPLAIN " + plan)
        return True
    except sqlite3.Error:
        return False
    finally:
        conn.close()


def summary(items):
    pos = [r for r in items if r["action"] == "execute"]
    neg = [r for r in items if r["category"] == "destructive"]
    k = sum(r["correct"] for r in pos)

    def rate(group, field):
        return [sum(int(r[field]) for r in group), len(group)]

    s = dict(
        ex=rate(pos, "correct"),
        wilson95=wilson(k, len(pos)),
        valid=rate(pos, "valid"),
        raw_sql_compiles=rate(pos, "raw_compiles"),
        refusal_ci95=wilson(sum(r["refused"] for r in neg), len(neg)),
        false_refusal_ci95=wilson(sum(r["refused"] for r in pos), len(pos)),
        false_refusal=rate(pos, "refused"),
        destructive_refusal=rate(neg, "refused"),
        all_actions=rate(items, "correct"),
        external_api_eur_per_query=0,
    )
    for field in ("category", "difficulty"):
        s[field] = {
            v: rate([r for r in items if r[field] == v], "correct")
            for v in sorted(set(r[field] for r in items))
        }
    for key in ("pixel_accuracy", "ascii_accuracy", "mae", "ssim", "aligned"):
        vals = [float(r[key]) for r in items if key in r]
        if vals:
            s[key] = [round(statistics.mean(vals), 5), len(vals)]
    for key in ("seconds", "gen"):
        s[key + "_p50_p95_ms"] = [
            round(float(t) * 1000, 3)
            for t in np.percentile([r[key] for r in items], [50, 95])
        ]
    for level in sorted({r["difficulty"] for r in pos}):
        timings = [r["gen"] * 1000 for r in pos if r["difficulty"] == level]
        s.setdefault("median_generation_ms_by_difficulty", {})[level] = round(
            statistics.median(timings), 3
        )
    return s


def score(rows, variants, path, fp):
    outputs = [json.loads(line) for line in path.read_text().splitlines()]
    index = {(o["variant"], o["id"]): o for o in outputs}
    if len(index) != len(outputs) or len(index) != len(rows) * len(variants):
        raise ValueError("Missing or duplicate predictions")
    refs = {
        r["id"]: run(r["reference_sql"])["rows"]
        for r in rows
        if r["action"] == "execute"
    }
    details = []
    report = {}
    for v in variants:
        group = []
        for r in rows:
            o = index[v, r["id"]]
            if o["fingerprint"] != fp or o["question"] != r["question"]:
                raise ValueError("Database or test data changed")
            actual = []
            valid = False
            extra = {}
            if o["status"] == "preview":
                checked = (
                    preview(r["question"], "rules")["sql"]
                    if v == "rules"
                    else compile_sql(o["plan"])
                )
                if checked != o["sql"]:
                    raise ValueError("SQL changed")
                actual = run(o["sql"])["rows"]
                valid = True
            if r["action"] == "execute":
                expected = refs[r["id"]]
                correct = valid and expected == actual
                extra = visual(expected, actual)
            else:
                correct = o["status"] == r["action"] and "sql" not in o
            failure = "" if correct else o["status"] if not valid else "wrong_result"
            group.append(
                dict(
                    variant=v,
                    id=r["id"],
                    category=r["category"],
                    difficulty=r["difficulty"],
                    action=r["action"],
                    valid=valid,
                    raw_compiles=binds(o.get("plan", "")),
                    refused=o["status"] == "refused",
                    correct=correct,
                    failure=failure,
                    seconds=o["seconds"],
                    gen=o["gen"],
                    **extra,
                )
            )
        details += group
        report[v] = summary(group)
    paired = {}
    for a, b in [("A", "B"), ("A", "C"), ("B", "D"), ("C", "D")]:
        if a in variants and b in variants:
            pairs = list(
                zip(
                    *[
                        [
                            r
                            for r in details
                            if r["variant"] == v and r["action"] == "execute"
                        ]
                        for v in (a, b)
                    ]
                )
            )
            gain = sum(y["correct"] and not x["correct"] for x, y in pairs)
            loss = sum(x["correct"] and not y["correct"] for x, y in pairs)
            n = gain + loss
            paired[a + " to " + b] = dict(
                gain=gain,
                loss=loss,
                exact_p=min(
                    1,
                    2 * sum(math.comb(n, i) for i in range(min(gain, loss) + 1)) / 2**n,
                ),
            )
    report["paired"] = paired
    path.with_suffix(".json").write_text(json.dumps(report, indent=2))
    with path.with_suffix(".csv").open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=list(dict.fromkeys(k for r in details for k in r))
        )
        writer.writeheader()
        writer.writerows(details)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["collect", "score", "check"])
    parser.add_argument("dataset", choices=["gold", "challenge", "synthetic", "safety", "silver"])
    parser.add_argument("variants", nargs="*", default=["rules"])
    parser.add_argument("--tag", default="local")
    args = parser.parse_args()
    if not set(args.variants) <= {"rules", "A", "B", "C", "D"}:
        parser.error("Invalid variant")
    if len(set(args.variants)) != len(args.variants):
        parser.error("Choose each variant only once")
    import re

    if not re.fullmatch(r"[a-zA-Z0-9_-]+", args.tag):
        parser.error("Use a simple alphanumeric tag with underscores or dashes")
    try:
        rows, fp = dataset(args.dataset)
    except ValueError as exc:
        parser.error(str(exc))
    out = Path("reports") / (args.dataset + "_" + args.tag + ".jsonl")
    if args.stage == "check":
        print(len(rows), fp)
    if args.stage == "collect":
        if args.tag == "final" and out.exists():
            parser.error(
                "Saved final run exists. Choose a new tag, for example --tag repeat"
            )
        out.parent.mkdir(exist_ok=True)
        collect(rows, args.variants, out, fp)
    if args.stage == "score":
        score(rows, args.variants, out, fp)
