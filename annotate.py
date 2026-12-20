"""Local tool for humans to enter and inspect their own labels. Never calls a model."""

import csv, sys
from pathlib import Path
from engine import run


def annotate(name):
    file = Path("eval") / (name + ".csv")
    rows = list(csv.DictReader(file.open(encoding="utf-8-sig")))
    by_id = {r["id"]: r for r in rows}
    while True:
        pending = [r["id"] for r in rows if not r["reviewer"]]
        print(len(pending), "unreviewed", ", ".join(pending[:8]))
        key = input("ID, or Enter to exit: ").strip()
        if not key:
            return
        if key not in by_id:
            continue
        row = by_id[key]
        print(
            row["question"],
            row["reference_sql"],
            row["action"],
            row["author"],
            sep="\n",
        )
        updated = row.copy()
        review = input("Enter e to edit or r to review: ").strip()
        if review == "e":
            updated["question"] = (
                input("Your question (Enter keeps wording): ").strip()
                or row["question"]
            )
            updated["author"] = input("Author initials: ").strip()
            updated["reviewer"] = ""
            updated["difficulty"] = input("Difficulty (easy/medium/hard): ").strip()
            updated["action"] = input(
                "Action (execute/refused/unsupported/clarify): "
            ).strip()
            updated["reference_sql"] = ""
            if updated["action"] == "execute":
                print("Type reference SQL. End with a blank line.")
                updated["reference_sql"] = "\n".join(iter(input, "")).strip()
        elif review == "r":
            if not row["author"]:
                continue
            updated["reviewer"] = input("Reviewer initials: ").strip()
            if updated["reviewer"] == updated["author"]:
                continue
        else:
            continue
        if updated["action"] == "execute":
            try:
                result = run(updated["reference_sql"])
                print(result["columns"], len(result["rows"]), "rows")
                print(result["rows"][:6], result["rows"][-2:])
                if not result["rows"]:
                    continue
            except Exception as error:
                print(error)
                continue
        print(updated)
        if input("Confirm the meaning and save? [y/N] ").lower() == "y":
            row.update(updated)
            temp = file.with_suffix(".tmp")
            with temp.open("w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=list(rows[0]))
                w.writeheader()
                w.writerows(rows)
            temp.replace(file)


if __name__ == "__main__":
    if sys.argv[1:] not in (["gold"], ["challenge"]):
        sys.exit("python annotate.py gold | challenge")
    annotate(sys.argv[1])
