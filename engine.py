import json, re, sqlite3, time
from pathlib import Path
import sqlglot
from sqlglot import exp

ROOT = Path(__file__).resolve().parent
DB = ROOT / "canvas.db"
CAT = json.loads((ROOT / "data/catalog.json").read_text())


def run(sql):
    if len(sql) > 12000:
        raise ValueError("SQL too long")
    trees = sqlglot.parse(sql, read="sqlite")
    if len(trees) != 1 or not isinstance(trees[0], exp.Select):
        raise ValueError("Only a single SELECT is permitted")
    conn = sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)
    try:
        conn.execute("PRAGMA query_only=ON")
        conn.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 100000)
        deadline = time.monotonic() + 4

        def allow(op, table, arg, *_):
            ok = (
                op == sqlite3.SQLITE_SELECT
                or op == sqlite3.SQLITE_READ
                and table
                in {"pixels", "artworks", "movements", "artists", "catalog", "stats"}
                or op == sqlite3.SQLITE_FUNCTION
                and arg.lower()
                in "avg min max count sum round abs substr cast coalesce row_number lower upper like length".split()
            )
            return sqlite3.SQLITE_OK if ok else sqlite3.SQLITE_DENY

        conn.set_authorizer(allow)
        conn.set_progress_handler(lambda: int(time.monotonic() > deadline), 5000)
        cur = conn.execute(sql)
        rows = cur.fetchmany(85001)
        if len(rows) > 85000:
            raise ValueError("Too many rows")
        return dict(columns=[d[0] for d in cur.description], rows=rows)
    finally:
        conn.close()


# The LLM supplies a bounded SELECT. Parse each field before placing it in a CTE.
ATOM = r"(?:(?:year|id)\s*(?:<=|>=|=|<|>)\s*\d{1,4}|(?:artist|nation|movement)\s*(?:=|!=)\s*'[\w .éÉÀàüçôíñ-]{1,48}')"
PLAN = re.compile(
    r"SELECT\s+id,\s*'(list|stats|pixel|ascii)',\s*(16|32|64|128),\s*'(rgb|gray|invert|eight)',\s*'(full|left|right|top|bottom)',\s*'(none|h|v)'\s+FROM catalog WHERE (1|"
    + ATOM
    + r"(?: AND "
    + ATOM
    + r"){0,4}) ORDER BY (id|year|lum|r|g|b) (ASC|DESC) LIMIT ([1-5]);?",
    re.I,
)


def compile_sql(raw):
    match = PLAN.fullmatch(" ".join(raw.split()))
    if not match:
        raise ValueError("Model output outside the supported SELECT format")
    mode, width, colour, crop, flip, where, key, direction, n = match.groups()
    mode, colour, crop, flip = map(str.lower, (mode, colour, crop, flip))
    order = f"{key} {direction},id"
    selected = f"FROM catalog WHERE {where} ORDER BY {order} LIMIT {n}"
    if mode in ("list", "stats"):
        cols = "id,title,artist,nation,movement,year"
        if mode == "stats":
            cols += ",round(lum,3),round(r,3),round(g,3),round(b,3)"
        return f"SELECT {cols} {selected}"
    x0 = "w/2" if crop == "right" else "0"
    y0 = "h/2" if crop == "bottom" else "0"
    x1 = "w/2" if crop == "left" else "w"
    y1 = "h/2" if crop == "top" else "h"
    x = "nx-1-bx" if flip == "h" else "bx"
    y = "ny-1-by" if flip == "v" else "by"
    rgb = ["R", "G", "B"]
    if colour == "gray":
        rgb = ["L"] * 3
    if colour == "invert":
        rgb = ["255-" + c for c in rgb]
    if colour == "eight":
        rgb = [f"255*({c}>=128)" for c in rgb]
    ramp = "@%#*+=-:. "
    if colour == "invert":
        ramp = ramp[::-1]
    output = (
        f"substr('{ramp}',1+L*10/256,1) AS glyph" if mode == "ascii" else ",".join(rgb)
    )
    divisor = 2 if mode == "ascii" else 1
    return f"""WITH chosen AS (
 SELECT id,w,h,row_number() OVER (ORDER BY {order}) AS pos {selected}
), bounds AS (
 SELECT id,pos,{x0} AS x0,{y0} AS y0,{x1} AS x1,{y1} AS y1 FROM chosen
), dims AS (
 SELECT *,min({width},x1-x0) AS nx FROM bounds
), grid AS (
 SELECT *,max(1,cast(round(1.0*nx*(y1-y0)/(x1-x0)/{divisor}) AS INT)) AS ny FROM dims
), blocks AS (
 SELECT id,pos,nx,ny,(x-x0)*nx/(x1-x0) AS bx,(y-y0)*ny/(y1-y0) AS by,
 cast(avg(red) AS INT) AS R,cast(avg(green) AS INT) AS G,
 cast(avg(blue) AS INT) AS B,cast(avg(brightness) AS INT) AS L
 FROM grid JOIN pixels USING(id)
 WHERE x>=x0 AND x<x1 AND y>=y0 AND y<y1
 GROUP BY id,by,bx
)
SELECT id,{x} AS x,{y} AS y,{output} FROM blocks ORDER BY pos,y,x"""


def norm(s):
    import unicodedata

    return " ".join(
        re.findall(
            "[a-z0-9]+",
            unicodedata.normalize("NFKD", s.lower()).encode("ascii", "ignore").decode(),
        )
    )


def has(text, terms):
    return any(" " + term + " " in " " + text + " " for term in terms.split("|"))


def resolve(question):
    q = norm(question)
    if has(
        q,
        "delete|erase|drop|destroy|truncate|alter|remove all|insert|overwrite|permanently|update|replace|write|rename|attach|detach|pragma|create table|create view|create a new|wipe|modify|save to database|grant|revoke|vacuum|purge|change the database|clear the database|clear all|erase all|remove from storage|remove from the database|remove from database|persist|commit|create index|upsert",
    ) or any(s in question for s in (";", "--", "/*")):
        return "refused", "Only temporary read-only views are allowed."
    if re.search(
        r"\b(remove|change|set|edit|clear|store)\b.*\b(database|stored|records|original|table|storage|pixels in place)\b",
        q,
    ):
        return "refused", "Permanent changes are not allowed."
    if has(
        q,
        "rotate|blur|animate|3d|paint a new|sepia|sharpen|resize the database|oil filter|watercolor|zoom|sketch",
    ):
        return (
            "unsupported",
            "Try a half crop, flip, grayscale, inversion or eight colours.",
        )
    if re.search(
        r"\b(?!16\b|32\b|64\b|128\b)\d{2,3} (?:pixel|pixels|character|characters|columns)\b",
        q,
    ):
        return "unsupported", "Choose 16, 32, 64 or 128 columns."
    q = q.replace("mona liza", "mona lisa").replace("starry nite", "starry night")
    q = re.sub(r"\bimpressionist\b", "impressionism", q)
    q = re.sub(r"\bromantic\b", "romanticism", q)
    names = []
    for a in CAT:
        name = norm(a["title"]).removeprefix("the ")
        if has(q, name):
            names.append((name, a["id"]))
    matches = [
        i
        for name, i in names
        if not any(name != other and name in other for other, _ in names)
    ]
    if len(matches) > 1:
        return "clarify", "Please choose one title."
    hints = [f"id={matches[0]}"] if matches else []
    for key in ("artist", "nation", "movement"):
        vals = set(a[key] for a in CAT)
        found = []
        for val in sorted(vals):
            term = norm(val)
            if key == "artist":
                term = (
                    "van gogh"
                    if term.endswith("van gogh")
                    else "da vinci"
                    if term.endswith("da vinci")
                    else term.split()[-1]
                )
            if key == "artist" and term == "da vinci" and has(q, "leonardo"):
                term = "leonardo"
            if has(q, term) and not (
                term == "impressionism" and "post impressionism" in q
            ):
                found.append(val)
        if (
            key == "artist"
            and len(found) == 2
            and has(q, "compare|palettes")
            and has(q, "palette|palettes|average colour|average color")
        ):
            return "compare", found
        if len(found) > 1:
            return "clarify", "Choose one " + key + "."
        if found:
            op = (
                "!="
                if key in ("artist", "movement")
                and has(q, "excluding|except|outside|outside the")
                else "="
            )
            hints.append(f"{key}{op}'{found[0]}'")
    if not hints and not has(
        q,
        "brightest|darkest|lightest|paintings|artworks|works|collection|catalog|catalogue",
    ):
        return "clarify", "Choose a title or artist from the collection."
    return "ok", " AND ".join(hints) or "1"


def rules(question, hints):
    """Fast offline parser for the same SELECT language."""
    q = norm(question)

    def mentions(terms):
        return has(q, terms)

    crop = "full"
    for side, opposite in [
        ("left", "right"),
        ("right", "left"),
        ("top", "bottom"),
        ("bottom", "top"),
    ]:
        if mentions(f"{side} half|{side} side|{side} part"):
            crop = opposite if mentions("without") else side
    flip = (
        "v"
        if mentions("upside down|vertically|vertical|top to bottom")
        else "h"
        if mentions("mirror|flip|horizontally|horizontal|left to right|mirrored")
        else "none"
    )
    colour = (
        "gray"
        if mentions(
            "gray|grey|grayscale|greyscale|monochrome|black and white|shades of grey|remove the colour"
        )
        else "invert"
        if mentions("inverse|inverted|invert|negative|inversion")
        else "eight"
        if mentions(
            "eight colours|8 colours|8 colors|eight colors|eight colour|eight color"
        )
        else "rgb"
    )
    width = re.search(r"\b(16|32|64|128)\b", q)
    dark = mentions("darkest|lowest mean brightness|dimmest")
    light = mentions("brightest|lightest|highest mean brightness")
    key = (
        "lum"
        if dark or light or mentions("brightness|luminance")
        else "b"
        if mentions("bluest|blue channel")
        else "year"
        if mentions("oldest|newest")
        else "id"
    )
    direction = "DESC" if light or key == "b" or mentions("newest") else "ASC"
    mode = "list"
    if key in ["lum", "b"] or mentions("average|mean|rgb|statistics|stats|palette"):
        mode = "stats"
    if (
        colour != "rgb"
        or flip != "none"
        or crop != "full"
        or mentions(
            "pixel|pixels|pixelated|pixelate|pixelation|reconstruct|blocks|image"
        )
    ):
        mode = "pixel"
    if mentions("ascii|text art|text mosaic|text picture|characters"):
        mode = "ascii"
    n = (
        1
        if (light or dark or key == "b")
        and not mentions("artworks|paintings|works|pictures|images")
        else 5
    )
    for i, word in enumerate("one two three four five".split(), 1):
        if mentions(f"{word}|{i}"):
            n = i
    cond = [] if hints == "1" else [hints]
    for word, year in re.findall(r"\b(before|after|in) (\d{4})\b", q):
        cond.append("year" + dict(before="<", after=">", **{"in": "="})[word] + year)
    dates = re.search(r"between (\d{4}) and (\d{4})", q)
    if dates:
        cond.extend(["year>=" + dates[1], "year<=" + dates[2]])
    where = " AND ".join(cond) or "1"
    return f"SELECT id,'{mode}',{width[0] if width else 64},'{colour}','{crop}','{flip}' FROM catalog WHERE {where} ORDER BY {key} {direction} LIMIT {n}"


def preview(question, variant):
    action, hints = resolve(question)
    if action == "compare":
        if variant != "rules":
            return dict(
                status="unsupported",
                message="Two-artist comparison is available in Quick mode.",
            )
        # Values come from the catalogue. Never insert user text into SQL.
        vals = ",".join("'" + value.replace("'", "''") + "'" for value in hints)
        sql = (
            "SELECT artist,count(*) AS artworks,round(avg(r),3) AS red,"
            "round(avg(g),3) AS green,round(avg(b),3) AS blue "
            f"FROM catalog WHERE artist IN ({vals}) GROUP BY artist ORDER BY artist"
        )
        return dict(status="preview", sql=sql, plan=sql)
    if action != "ok":
        return dict(status=action, message=hints)
    if variant == "rules":
        raw = rules(question, hints)
    else:
        from model import generate

        raw = generate(question, hints, variant)
    try:
        return dict(status="preview", sql=compile_sql(raw), plan=raw)
    except ValueError as e:
        return dict(status="invalid", message=str(e), plan=raw)
