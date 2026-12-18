
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from app.routers.github import router as github_router
from app.routers.health import router as health_router
from app.routers.jd import router as jd_router
from app.routers.match import router as match_router
from app.routers.resume import router as resume_router

load_dotenv()

app = FastAPI(title="GitCV API", version="0.1.0")

origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:3001",
    "http://127.0.0.1:3001",
]

frontend_url = os.getenv("FRONTEND_URL")

if frontend_url:
    origins.append(frontend_url.rstrip("/"))

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(github_router)
app.include_router(jd_router)
app.include_router(match_router)
app.include_router(resume_router)
