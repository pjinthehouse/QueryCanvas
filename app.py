import os, secrets, time, threading, sqlite3
from typing import Literal
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from engine import CAT, ROOT, DB, preview, run

app = FastAPI(title="QueryCanvas", version="1.0")
tickets = {}
lock = threading.Lock()


class Request(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str | None = Field(default=None, min_length=1, max_length=400)
    variant: Literal["rules", "A", "B", "C", "D"] = "rules"
    approval: str | None = None


@app.get("/")
def home():
    return FileResponse(ROOT / "web/index.html")


@app.get("/health")
def health():
    return dict(
        database=DB.exists(),
        count=len(CAT),
        model=os.path.isfile(os.getenv("MODEL", "model.gguf")),
    )


@app.get("/catalog")
def catalog():
    return CAT


@app.post("/query")
def query(req: Request):
    t = time.monotonic()
    if req.approval is not None:
        if req.question is not None:
            raise HTTPException(422, "Send approval alone")
        with lock:
            entry = tickets.pop(req.approval, None)
        if not entry or entry[0] < t:
            raise HTTPException(409, "Preview expired or already used")
        sql = entry[1]
        try:
            result = run(sql)
        except (ValueError, sqlite3.Error) as e:
            raise HTTPException(422, str(e))
        return dict(
            status="executed",
            sql=sql,
            result=result,
            execution_ms=round((time.monotonic() - t) * 1000, 2),
        )
    if not req.question or not req.question.strip():
        raise HTTPException(422, "Enter a question")
    if req.variant != "rules" and not health()["model"]:
        raise HTTPException(503, "Install the local model first")
    data = preview(req.question, req.variant)
    if data["status"] == "preview":
        ticket = secrets.token_urlsafe(24)
        with lock:
            now = time.monotonic()
            for k in list(tickets):
                if tickets[k][0] < now:
                    del tickets[k]
            if len(tickets) >= 256:
                tickets.pop(next(iter(tickets)))
            tickets[ticket] = (now + 300, data["sql"])
        data["approval"] = ticket
    return dict(data, generation_ms=round((time.monotonic() - t) * 1000, 2))


app.mount("/images", StaticFiles(directory=ROOT / "data/images"))
app.mount("/web", StaticFiles(directory=ROOT / "web"))
