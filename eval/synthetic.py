"""Synthetic development fixtures only. Independent SQL references, never gold."""

from pathlib import Path
import csv

META = "id,title,artist,nation,movement,year"
STATS = META + ",round(lum,3),round(r,3),round(g,3),round(b,3)"


def listing(cond, order="id", n=5, stats=False):
    return f"SELECT {STATS if stats else META} FROM catalog WHERE {cond} ORDER BY {order},id LIMIT {n}"


def ranking(cond="1", n=1, desc=False):
    return listing(cond, "lum DESC" if desc else "lum", n, True)


def picture(i, w=64, effect="rgb", crop="full", flip="", text=False):
    # Independent reference: use integer sums and explicit per-image dimensions.
    from PIL import Image

    with Image.open(f"data/images/{i}.png") as im:
        a, b = im.size
    x0 = a // 2 if crop == "right" else 0
    y0 = b // 2 if crop == "bottom" else 0
    dx = (a // 2 if crop == "left" else a) - x0
    dy = (b // 2 if crop == "top" else b) - y0
    w = min(w, dx)
    h = max(1, int(w * dy / dx / (2 if text else 1) + 0.5))
    x = f"(x-{x0})*{w}/{dx}"
    y = f"(y-{y0})*{h}/{dy}"
    if flip == "h":
        x = f"{w - 1}-({x})"
    if flip == "v":
        y = f"{h - 1}-({y})"
    l = "sum(brightness)/count(*)"
    channels = [f"sum({c})/count(*)" for c in ("red", "green", "blue")]
    if effect == "gray":
        channels = [l] * 3
    if effect == "invert":
        channels = ["255-" + c for c in channels]
    if effect == "eight":
        channels = [f"CASE WHEN {c}>127 THEN 255 ELSE 0 END" for c in channels]
    out = ",".join(channels)
    if text:
        ramp = " .:-=+*#%@" if effect == "invert" else "@%#*+=-:. "
        out = f"substr('{ramp}',1+({l})*10/256,1)"
    return f"""SELECT id,{x},{y},{out} FROM pixels WHERE id={i}
    AND x BETWEEN {x0} AND {x0 + dx - 1} AND y BETWEEN {y0} AND {y0 + dy - 1}
    GROUP BY 2,3 ORDER BY 3,2"""


def make():
    p = picture

    def a(i, w=64):
        return p(i, w, text=True)

    def m(i):
        return listing(f"id={i}")

    r = ranking
    refs = [
        m(24),
        listing("nation='Japanese'"),
        a(58, 32),
        p(39, 16),
        p(20, 64, "gray"),
        p(2, flip="h"),
        r("1", 2, True),
        r("artist='Vincent van Gogh'", 3),
        p(15, 32, "invert", "right", text=True),
        p(46, crop="top"),
        listing("nation='French' AND year<1850"),
        listing("id=21", stats=True),
        m(105),
        m(88),
        m(22),
        m(61),
        listing("nation='Spanish'"),
        listing("artist='Hokusai'"),
        listing("year>1890"),
        a(22),
        a(24, 32),
        a(61, 128),
        a(33),
        a(115),
        p(29),
        p(55, 32),
        p(88, 128),
        p(92, 16),
        p(19, 32),
        p(43, effect="invert"),
        p(33, effect="gray"),
        p(115, effect="eight"),
        p(123, effect="invert"),
        p(88, effect="gray"),
        p(42, crop="right"),
        p(75, crop="left"),
        p(61, flip="v"),
        p(19, crop="bottom"),
        r(),
        r("1", 4, True),
        listing("id=22", stats=True),
        r("1", 3),
        r("nation='Japanese'", 2, True),
        r("artist='Johannes Vermeer'"),
        r("nation='Spanish'", 2, True),
        p(115, 32, crop="left", text=True),
        p(61, 16, "invert"),
        p(123, 32, flip="v"),
        p(22, effect="gray", crop="bottom"),
        p(88, 32, crop="right", flip="h"),
    ]
    groups = {
        "retrieval": [1, 13, 14, 15, 16],
        "filter": [2, 11, 17, 18, 19],
        "ascii": [3, 20, 21, 22, 23, 24],
        "pixel": [4, 25, 26, 27, 28, 29],
        "colour": [5, 30, 31, 32, 33, 34],
        "spatial": [6, 10, 35, 36, 37, 38],
        "analytics": [7, 12, 39, 40, 41, 42],
        "joins": [8, 43, 44, 45],
        "composition": [9, 46, 47, 48, 49, 50],
    }
    with open("eval/synthetic.csv", "w") as f:
        writer = csv.writer(f)
        writer.writerow(
            "id category difficulty question action reference_sql author reviewer".split()
        )
        for i, (q, sql) in enumerate(
            zip(Path("eval/pilot.txt").read_text().splitlines(), refs, strict=True), 1
        ):
            cat = next(k for k, v in groups.items() if i in v)
            level = (
                "easy"
                if cat in ("retrieval", "filter")
                else "hard"
                if cat in ("analytics", "joins", "composition")
                else "medium"
            )
            writer.writerow([i, cat, level, q, "execute", sql, "synthetic", "none"])


if __name__ == "__main__":
    make()
