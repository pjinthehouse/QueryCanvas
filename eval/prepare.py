"""Create blank human annotation sheets without overwriting existing labels."""

import csv
from pathlib import Path

categories = dict(
    retrieval=5,
    filter=5,
    ascii=6,
    pixel=6,
    colour=6,
    spatial=6,
    analytics=6,
    joins=4,
    composition=6,
)
if __name__ == "__main__":
    for name, groups in [
        ("gold", categories),
        ("challenge", dict(destructive=15, unsupported=5, ambiguous=5, paraphrase=10)),
    ]:
        with Path(__file__).with_name(name + ".csv").open("x") as f:
            w = csv.writer(f)
            w.writerow(
                "id category difficulty question action reference_sql author reviewer".split()
            )
            for cat, n in groups.items():
                for i in range(n):
                    w.writerow([cat + str(i + 1), cat] + [""] * 6)
