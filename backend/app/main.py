import os
import redis
from fastapi import FastAPI
from sqlalchemy import create_engine, text
from app.routers import auth, problems
from app.routers import auth, problems, submissions

app = FastAPI(title="Online Code Judge Platform", version="0.1.0")

app.include_router(auth.router)
app.include_router(problems.router)
app.include_router(submissions.router)

DATABASE_URL = os.getenv("DATABASE_URL", "")
REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")


@app.get("/")
def root():
    return {"message": "Online Code Judge Platform API is running"}


@app.get("/health")
def health_check():
    status = {"api": "ok", "database": "unknown", "queue": "unknown"}
    try:
        engine = create_engine(DATABASE_URL)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        status["database"] = "healthy"
    except Exception as e:
        status["database"] = f"error: {str(e)}"
    try:
        r = redis.from_url(REDIS_URL, socket_connect_timeout=2)
        r.ping()
        status["queue"] = "healthy"
    except Exception as e:
        status["queue"] = f"error: {str(e)}"

    is_healthy = status["database"] == "healthy" and status["queue"] == "healthy"
    return {"status": "healthy" if is_healthy else "degraded", "services": status}