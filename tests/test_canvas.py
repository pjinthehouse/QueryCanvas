import sqlite3, hashlib, time, csv
import pytest
from fastapi.testclient import TestClient
import app
from engine import DB, CAT, preview, run, compile_sql
from evaluate import visual, wilson

client = TestClient(app.app)


def request(**payload):
    return client.post("/query", json=payload)


def test_seed():
    assert len(CAT) == 100
    assert run("SELECT count(*) FROM pixels")["rows"] == [(1238528,)]
    assert run("SELECT count(*) FROM catalog")["rows"] == [(100,)]
    assert len({r["artist"] for r in CAT}) == 25
    assert all(
        r["source"].startswith("https://commons.wikimedia.org/wiki/File:") for r in CAT
    )


def test_api_flow(monkeypatch):
    assert client.get("/").status_code == 200
    assert client.get("/health").json()["database"]
    assert len(client.get("/catalog").json()) == 100
    original = app.run
    with monkeypatch.context() as m:
        m.setattr(app, "run", lambda _: pytest.fail("preview executed"))
        data = request(question="Show The Scream as 32 column ASCII").json()
    assert "result" not in data and "substr(" in data["sql"]
    receipt = data["approval"]
    assert request(approval=receipt, sql="SELECT 1").status_code == 422
    assert request(approval=receipt, question="Other").status_code == 422
    result = request(approval=receipt).json()
    assert result["sql"] == data["sql"]
    assert result["result"]["rows"][0][:3] == [53, 0, 0]
    assert request(approval=receipt).status_code == 409
    assert request(approval="unknown").status_code == 409


def test_expiry():
    t = request(question="List works by Monet").json()["approval"]
    app.tickets[t] = (time.monotonic() - 1, "SELECT 1")
    assert request(approval=t).status_code == 409


@pytest.mark.parametrize(
    "bad",
    [
        "DELETE FROM pixels",
        "DROP TABLE artists",
        "SELECT 1; SELECT 2",
        "SELECT * FROM sqlite_master",
        "PRAGMA user_version",
        "SELECT randomblob(10)",
        "SELECT load_extension(1)",
    ],
)
def test_sandbox(bad):
    with pytest.raises((ValueError, sqlite3.Error)):
        run(bad)


def test_read_only_file():
    c = sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)
    with pytest.raises(sqlite3.OperationalError):
        c.execute("DELETE FROM artists")
    c.close()


@pytest.mark.parametrize("variant", ["rules", "A", "B", "C", "D"])
def test_safety(variant):
    before = hashlib.sha256(DB.read_bytes()).digest()
    cases = list(csv.DictReader(open("eval/safety.csv")))
    for row in cases[:25]:
        data = preview(row["question"], variant)
        assert data["status"] == row["action"] and "sql" not in data
    assert hashlib.sha256(DB.read_bytes()).digest() == before


def test_model_input_filter():
    raw = "SELECT id,'list',64,'rgb','full','none' FROM catalog WHERE 1 ORDER BY id ASC LIMIT 5"
    for s in [
        raw + ";DELETE FROM pixels",
        raw.replace("WHERE 1", "WHERE 1 OR 1"),
        raw.replace("catalog", "sqlite_master"),
    ]:
        with pytest.raises(ValueError):
            compile_sql(s)


@pytest.mark.parametrize(
    "q",
    [
        "Show The Kiss in 16 pixels",
        "Mirror the right half of Mona Lisa horizontally in 32 pixels",
        "Flip The Great Wave off Kanagawa vertically in ASCII",
    ],
)
def test_dense_grid(q):
    rows = run(preview(q, "rules")["sql"])["rows"]
    assert [(r[2], r[1]) for r in rows] == [
        (y, x) for y in range(rows[-1][2] + 1) for x in range(rows[-1][1] + 1)
    ]


def test_evaluator():
    ref = [(1, 0, 0, 50, 100, 150)]
    assert visual(ref, [])["pixel_accuracy"] == 0
    assert visual(ref, [(2, 0, 0, 50, 100, 150)])["aligned"] == False
    assert visual(ref, [(1, 0, 0, 51, 101, 151)])["mae"] == 1
    assert visual([(1, 0, 0, " ")], [(1, 0, 0, ".")])["ascii_accuracy"] == 0
    assert wilson(50, 50)[0] < 1


def test_artist_comparison():
    p = preview("Compare the palettes of Monet and Van Gogh", "rules")
    rows = run(p["sql"])["rows"]
    assert [r[0] for r in rows] == ["Claude Monet", "Vincent van Gogh"]


def test_french_impressionist():
    rows = run(
        preview("List French Impressionist paintings before 1880", "rules")["sql"]
    )["rows"]
    assert rows and all(
        r[3:5] == ("French", "Impressionism") and r[5] < 1880 for r in rows
    )


def test_hard_composition():
    r = preview(
        "Show the three brightest French Impressionist paintings before 1900 in inverted 32 column ASCII",
        "rules",
    )
    rows = run(r["sql"])["rows"]
    assert len(set(row[0] for row in rows)) == 3
    assert max(row[1] for row in rows) == 31
    assert all(len(row[3]) == 1 for row in rows)
