from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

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


@app.get("/health")
def health():
    return {"status": "ok"}
