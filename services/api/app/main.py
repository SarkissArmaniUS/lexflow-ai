import psycopg
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.main_db_hint import main_db_hint
from app.config import DATABASE_URL
from app.routers import audit, documents, requests, reviews

app = FastAPI(title="LexFlow AI API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in (documents.router, requests.router, reviews.router, audit.router):
    app.include_router(router)


@app.exception_handler(psycopg.OperationalError)
async def database_unreachable(request: Request, exc: psycopg.OperationalError):
    return JSONResponse(status_code=503, content={"detail": main_db_hint()})


@app.get("/health")
def health():
    try:
        with psycopg.connect(DATABASE_URL, connect_timeout=2) as conn:
            conn.execute("SELECT 1")
    except psycopg.OperationalError:
        raise HTTPException(status_code=503, detail=main_db_hint())
    return {"status": "ok"}
