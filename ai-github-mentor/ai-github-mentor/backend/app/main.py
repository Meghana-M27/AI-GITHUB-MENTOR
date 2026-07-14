"""
Application entrypoint. Wires up CORS, routers, and DB table creation.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.db.database import Base, engine
from app.db import models  # noqa: F401 - ensures models are registered before create_all
from app.api.routes import auth, repos, chat, docs


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    description="AI-powered repository understanding and developer mentoring platform.",
    version="1.0.0-phase1",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(repos.router)
app.include_router(chat.router)
app.include_router(docs.router)


@app.get("/api/health", tags=["system"])
def health_check():
    return {"status": "ok", "app": settings.APP_NAME}


@app.get("/", tags=["system"])
def root():
    return {"message": f"{settings.APP_NAME} API is running. See /docs for the interactive API reference."}
