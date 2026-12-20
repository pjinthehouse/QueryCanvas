from seed import DB, build
import uvicorn

if __name__ == "__main__":
    if not DB.exists():
        build()
    uvicorn.run("app:app", host="127.0.0.1", port=8000)
