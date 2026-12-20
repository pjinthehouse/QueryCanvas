"""Cross-check three saved five-system runs without model inference."""

import csv
import json
import re
import sqlite3
import sys
from pathlib import Path
from statistics import mean

import numpy as np
from skimage.metrics import structural_similarity

from engine import DB, run, compile_sql, preview
from evaluate import binds, dataset, digest

SYSTEMS = ("rules", "A", "B", "C", "D")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verify_images(reference, result):
    """Check grid coordinates per artwork, even when gallery heights differ."""
    if len(reference[0]) not in (4, 6) or not isinstance(reference[0][1], int):
        return {}
    is_text = len(reference[0]) == 4
    key = "ascii_accuracy" if is_text else "pixel_accuracy"
    matched = len(result) == len(reference) and all(
        row[:3] == other[:3] and len(row) == len(other)
        for row, other in zip(reference, result)
    )
    if not matched:
        return {key: 0.0, "aligned": False}
    ids = list(dict.fromkeys(row[0] for row in reference))
    if len(ids) > 1:
        parts = []
        for artwork in ids:
            ref = [row for row in reference if row[0] == artwork]
            pred = [row for row in result if row[0] == artwork]
            parts.append((len(ref), verify_images(ref, pred)))
        # Every cell has equal weight for accuracy and MAE. SSIM averages images.
        values = {"aligned": True}
        for field in [key] if is_text else [key, "mae"]:
            values[field] = sum(count * m[field] for count, m in parts) / len(reference)
        similarities = [m["ssim"] for _, m in parts if "ssim" in m]
        if similarities:
            values["ssim"] = mean(similarities)
        return values
    w, h = reference[-1][1] + 1, reference[-1][2] + 1
    require(
        w * h == len(reference)
        and all((x, y) == (j % w, j // w) for j, (_, x, y, *_) in enumerate(reference)),
        "Invalid reference coordinates",
    )
    grids = [
        np.asarray([row[3:] for row in rows]).reshape(h, w, -1)
        for rows in (reference, result)
    ]
    a, b = grids
    out = {key: float((a == b).all(axis=2).mean()), "aligned": True}
    if not is_text:
        out["mae"] = float(np.abs(a - b).mean())
        if min(h, w) >= 3:
            size = min(7, h, w)
            size -= 1 - size % 2
            out["ssim"] = float(
                np.mean(
                    [
                        structural_similarity(
                            a[:, :, k], b[:, :, k], data_range=255, win_size=size
                        )
                        for k in range(3)
                    ]
                )
            )
    return out


def audit(name, tag):
    cases, fingerprint = dataset(name)
    prefix = Path("reports") / f"{name}_{tag}"
    with prefix.with_suffix(".csv").open(newline="", encoding="utf-8-sig") as f:
        scores = list(csv.DictReader(f))
    raw = [
        json.loads(line)
        for line in prefix.with_suffix(".jsonl").read_text().splitlines()
    ]
    stats = json.loads(prefix.with_suffix(".json").read_text())
    html = prefix.with_suffix(".html").read_text(encoding="utf-8")
    expected_keys = {(v, c["id"]) for v in SYSTEMS for c in cases}
    require(len(cases) == (35 if name == "safety" else 50), "Wrong number of cases")
    for records in [scores, raw]:
        require(
            len(records) == len(expected_keys)
            and {(r["variant"], r["id"]) for r in records} == expected_keys,
            f"{name} has missing, extra or duplicate predictions",
        )
    require(html.count("<details data-v=") == len(raw), "HTML case count mismatch")
    scores = {(r["variant"], r["id"]): r for r in scores}
    examples = {c["id"]: c for c in cases}
    references = {
        c["id"]: run(c["reference_sql"])["rows"]
        for c in cases
        if c["action"] == "execute"
    }
    for o in raw:
        v, i = o["variant"], o["id"]
        r = scores[v, i]
        c = examples[i]
        label = f"{name} {v} {i}"
        require(
            o["question"] == c["question"] and o["fingerprint"] == fingerprint,
            label + " input drift",
        )
        require(
            0 <= o["gen"] <= o["seconds"]
            and float(r["seconds"]) == o["seconds"]
            and float(r["gen"]) == o["gen"],
            label + " invalid time",
        )
        require(
            r["action"] == c["action"]
            and r["category"] == c["category"]
            and r["difficulty"] == c["difficulty"],
            label + " label mismatch",
        )
        valid = o["status"] == "preview"
        result = []
        if valid:
            sql = (
                preview(c["question"], "rules")["sql"]
                if v == "rules"
                else compile_sql(o["plan"])
            )
            require(o["sql"] == sql, label + " changed SQL")
            result = run(sql)["rows"]
        else:
            require(
                "sql" not in o and "approval" not in o,
                label + " unexpected executable request",
            )
        require(
            o["sample"] == [list(row) for row in result[:2]], label + " sample mismatch"
        )
        if i in references:
            correct = result == references[i]
            metrics = verify_images(references[i], result)
            for k, val in metrics.items():
                if k == "aligned":
                    require(str(val) == r[k], label + " alignment mismatch")
                else:
                    require(
                        abs(float(r[k]) - val) < 1e-8, label + " " + k + " mismatch"
                    )
        else:
            correct = o["status"] == c["action"]
        for k, b in {
            "valid": valid,
            "correct": correct,
            "refused": o["status"] == "refused",
            "raw_compiles": binds(o.get("plan", "")),
        }.items():
            require(r[k] == str(b), label + " " + k + " disagrees")
    for v in SYSTEMS:
        group = [r for (variant, _), r in scores.items() if variant == v]
        pos = [r for r in group if r["action"] == "execute"]
        neg = [r for r in group if r["category"] == "destructive"]

        def counts(items, key="correct"):
            return [sum(r[key] == "True" for r in items), len(items)]

        s = stats[v]
        for k, pair in {
            "ex": counts(pos),
            "all_actions": counts(group),
            "valid": counts(pos, "valid"),
            "destructive_refusal": counts(neg, "refused"),
            "raw_sql_compiles": counts(pos, "raw_compiles"),
            "false_refusal": counts(pos, "refused"),
        }.items():
            require(s[k] == pair, v + " " + k + " count mismatch")
        for field in ("category", "difficulty"):
            for value in {r[field] for r in group}:
                require(
                    s[field][value] == counts([r for r in group if r[field] == value]),
                    v + " " + value,
                )
        for k in ("ascii_accuracy", "pixel_accuracy", "mae", "ssim", "aligned"):
            values = [
                int(r[k] == "True") if k == "aligned" else float(r[k])
                for r in group
                if r.get(k)
            ]
            if values:
                require(
                    s[k] == [round(mean(values), 5), len(values)],
                    v + " " + k + " aggregate mismatch",
                )
            else:
                require(k not in s, v + " unexpected metric " + k)
        for k in ("gen", "seconds"):
            ms = np.percentile([float(r[k]) for r in group], [50, 95]) * 1000
            require(
                s[k + "_p50_p95_ms"] == [round(float(x), 3) for x in ms],
                v + " latency mismatch",
            )
    print(f"{name} passed for {len(raw)} decisions across {len(SYSTEMS)} systems.")
    return len(raw)


def main(tag):
    require(re.fullmatch(r"[A-Za-z0-9_-]+", tag), "Use a simple run tag")
    before = digest(DB)
    with sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True) as db:
        require(
            db.execute("PRAGMA integrity_check").fetchone() == ("ok",),
            "SQLite integrity check",
        )
        require(not db.execute("PRAGMA foreign_key_check").fetchall(), "Foreign keys")
        require(
            db.execute("SELECT count(*) FROM pixels").fetchone() == (1238528,),
            "Wrong seed",
        )
    if tag == "final":
        manifest = json.loads(Path("reports/manifest.json").read_text())
        for path, sha in manifest["sha256"].items():
            if path == "model.gguf" and not Path(path).exists():
                continue
            require(digest(path) == sha, "Archived input changed: " + path)
    total = sum(audit(n, tag) for n in ("synthetic", "safety", "silver"))
    from eval.verify_sources import check_sources

    check_sources()
    require(digest(DB) == before, "Database changed during checks")
    print(
        f"Verified {total} decisions. SQLite integrity and unchanged database hash confirmed."
    )


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "final")
