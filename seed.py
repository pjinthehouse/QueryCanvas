import json
import sqlite3
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent
DB = ROOT / "canvas.db"


def build():
    tmp = DB.with_suffix(".tmp")
    tmp.unlink(missing_ok=True)
    conn = sqlite3.connect(tmp)
    conn.executescript((ROOT / "schema.sql").read_text())
    for item in json.loads((ROOT / "data/catalog.json").read_text()):
        i = item["id"]
        img = Image.open(ROOT / f"data/images/{i}.png").convert("RGB")
        conn.execute(
            "INSERT OR IGNORE INTO artists(artist,nation) VALUES(:artist,:nation)", item
        )
        conn.execute(
            "INSERT OR IGNORE INTO movements(movement) VALUES(:movement)", item
        )
        conn.execute(
            """INSERT INTO artworks SELECT :id,:title,:year,artist_id,movement_id,
        :w,:h,:source,:wikidata FROM artists,movements WHERE artist=:artist AND movement=:movement""",
            dict(item, w=img.width, h=img.height),
        )
        conn.executemany(
            "INSERT INTO pixels VALUES(?,?,?,?,?,?,?)",
            (
                (
                    i,
                    j % img.width,
                    j // img.width,
                    r,
                    g,
                    b,
                    (299 * r + 587 * g + 114 * b + 500) // 1000,
                )
                for j, (r, g, b) in enumerate(
                    img.get_flattened_data()
                    if hasattr(img, "get_flattened_data")
                    else img.getdata()
                )
            ),
        )
    conn.execute("""INSERT INTO stats SELECT id,avg(brightness),avg(red),avg(green),avg(blue)
                    FROM pixels GROUP BY id""")
    print(conn.execute("SELECT count(*),sum(w*h) FROM catalog").fetchone())
    conn.commit()
    conn.close()
    tmp.replace(DB)


if __name__ == "__main__":
    build()
