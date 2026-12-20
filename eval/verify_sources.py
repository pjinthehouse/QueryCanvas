"""Independent pixel checks on the fixed AI-authored practice fixtures."""

import numpy as np, csv, json, gzip
from PIL import Image


def grid(i, w=64, effect="rgb", crop="", flip="", ascii=False):
    arr = np.array(Image.open(f"data/images/{i}.png"), dtype=int)
    h0, w0, _ = arr.shape
    if crop == "left":
        arr = arr[:, : w0 // 2]
    if crop == "right":
        arr = arr[:, w0 // 2 :]
    if crop == "top":
        arr = arr[: h0 // 2]
    if crop == "bottom":
        arr = arr[h0 // 2 :]
    h0, w0, _ = arr.shape
    w = min(w0, w)
    h = max(1, int(h0 * w / w0 / (2 if ascii else 1) + 0.5))
    if ascii or effect == "gray":
        arr = ((arr @ np.array([299, 587, 114]) + 500) // 1000)[:, :, None]
    y, x = np.indices((h0, w0))
    indices = (y * h // h0) * w + x * w // w0
    count = np.bincount(indices.ravel())
    val = np.stack(
        [
            np.bincount(indices.ravel(), a.ravel()).astype(int) // count
            for a in arr.transpose(2, 0, 1)
        ],
        axis=1,
    ).reshape(h, w, -1)
    if ascii:
        ramp = "@%#*+=-:. "
        if effect == "invert":
            ramp = ramp[::-1]
        val = np.array(list(ramp))[val * 10 // 256]
    elif effect == "invert":
        val = 255 - val
    elif effect == "gray":
        val = val.repeat(3, axis=2)
    elif effect == "eight":
        val = (val >= 128) * 255
    if flip == "h":
        val = val[:, ::-1]
    if flip == "v":
        val = val[::-1]
    return [[i, x, y, *val[y, x].tolist()] for y in range(h) for x in range(w)]


def check_sources():
    qs = list(csv.DictReader(open("eval/silver.csv", encoding="utf-8-sig")))
    imgs = [
        grid(i, w, ascii=True)
        for i, w in [(46, 64), (1, 32), (58, 64), (53, 128), (19, 64), (38, 64)]
    ]
    imgs += [
        grid(i, w)
        for i, w in [(15, 16), (10, 32), (6, 64), (1, 128), (2, 16), (46, 64)]
    ]
    imgs += [
        grid(i, effect=e)
        for i, e in [
            (19, "gray"),
            (53, "invert"),
            (1, "eight"),
            (38, "gray"),
            (39, "invert"),
            (10, "eight"),
        ]
    ]
    imgs += [
        grid(6, crop="left"),
        grid(2, crop="right"),
        grid(53, flip="h"),
        grid(1, flip="v"),
        grid(19, crop="top"),
        grid(46, crop="bottom"),
    ]
    imgs += [
        grid(1, 32, crop="left", flip="h"),
        grid(53, effect="invert", crop="bottom", ascii=True),
        grid(40, effect="gray") + grid(44, effect="gray"),
        grid(19, 16, "eight", "right"),
        grid(6, crop="top", flip="v", ascii=True),
        grid(73, 32, "invert", ascii=True),
    ]
    require_rows = [r for r in qs if r["output_type"] in ("ascii", "rgb")]
    for r, img in zip(require_rows, imgs, strict=True):
        with gzip.open(r["expected_file"]) as f:
            if json.load(f)["rows"] != img:
                raise ValueError(
                    "Visual output differs from the original PNG for " + r["id"]
                )
    print(
        "Verified",
        sum(map(len, imgs)),
        "visual cells in",
        len(imgs),
        "practice cases against source thumbnails.",
    )


if __name__ == "__main__":
    check_sources()
