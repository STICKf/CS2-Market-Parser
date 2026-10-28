from fastapi import FastAPI

app = FastAPI(title="CS2 Market Parser")


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}