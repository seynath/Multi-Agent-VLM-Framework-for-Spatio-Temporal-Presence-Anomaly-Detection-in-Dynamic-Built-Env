from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import router
from app.db import SessionLocal
from app.logging import configure_logging, log
from app.scenarios import seed_graph

configure_logging()

app = FastAPI(title="Presence Anomaly Operator API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)


@app.on_event("startup")
def startup():
    db = SessionLocal()
    try:
        seed_graph(db)
        log.info("api_startup")
    finally:
        db.close()
