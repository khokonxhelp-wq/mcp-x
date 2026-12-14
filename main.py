from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from uuid import uuid4
import os
from video import render_video
from mcp_server import mcp
from mcp.server.transport_security import TransportSecuritySettings

# Build the MCP ASGI application at import time. This initializes the
# Streamable HTTP session manager before the FastAPI lifespan starts.
mcp_http_app = mcp.streamable_http_app(
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=[
            "mcp-oppsvblog.onrender.com",
            "mcp-oppsvblog.onrender.com:*",
        ],
        allowed_origins=[
            "https://mcp-oppsvblog.onrender.com",
        ],
    )
)

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)
JOBS = {}

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with mcp.session_manager.run():
        yield

app = FastAPI(
    title="OppsVlog MCP Server",
    version="1.1.0",
    description="Remote MCP tools and video generation API for OppsVlog",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict to trusted app origins before production.
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Mcp-Session-Id"],
)

class VideoRequest(BaseModel):
    idea: str = Field(min_length=5, max_length=1000)
    duration_seconds: int = Field(default=30, ge=10, le=120)
    style: str = Field(default="cinematic", max_length=80)
    language: str = Field(default="Bengali", max_length=40)

def make_job(payload: VideoRequest):
    job_id = str(uuid4())
    JOBS[job_id] = {
        "id": job_id, "status": "queued", "progress": 0,
        "idea": payload.idea, "style": payload.style,
        "language": payload.language, "duration_seconds": payload.duration_seconds,
        "video_url": None, "error": None
    }
    return job_id

async def process_job(job_id: str):
    job = JOBS[job_id]
    try:
        job["status"] = "processing"
        job["progress"] = 10
        output = OUTPUT_DIR / f"{job_id}.mp4"
        render_video(
            idea=job["idea"],
            style=job["style"],
            language=job["language"],
            duration_seconds=job["duration_seconds"],
            output_path=output,
        )
        job["progress"] = 100
        job["status"] = "completed"
        job["video_url"] = f"/outputs/{job_id}.mp4"
    except Exception as exc:
        job["status"] = "failed"
        job["error"] = str(exc)

@app.get("/health")
async def health():
    return {"status": "ok", "service": "OppsVlog MCP Server"}

@app.get("/api/config")
async def config():
    base = os.environ.get("PUBLIC_BASE_URL", "").rstrip("/")
    return {
        "service": "OppsVlog",
        "mcp_endpoint": f"{base}/mcp" if base else "/mcp",
        "health_endpoint": f"{base}/health" if base else "/health",
        "note": "Set PUBLIC_BASE_URL to your deployed HTTPS URL."
    }

@app.post("/api/video/jobs", status_code=202)
async def create_video(payload: VideoRequest, background_tasks: BackgroundTasks):
    job_id = make_job(payload)
    background_tasks.add_task(process_job, job_id)
    return {"job_id": job_id, "status": "queued", "status_url": f"/api/video/jobs/{job_id}"}

@app.get("/api/video/jobs/{job_id}")
async def get_video_job(job_id: str):
    if job_id not in JOBS:
        raise HTTPException(status_code=404, detail="Job not found")
    return JOBS[job_id]

@app.get("/outputs/{filename}")
async def download_video(filename: str):
    # Prevent path traversal; only serve MP4 files directly inside outputs.
    if Path(filename).name != filename or not filename.endswith(".mp4"):
        raise HTTPException(status_code=404, detail="Video not found")
    path = OUTPUT_DIR / filename
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Video not found")
    return FileResponse(path, media_type="video/mp4", filename=filename)

@app.get("/")
async def dashboard():
    return FileResponse(BASE_DIR / "index.html")

@app.get("/static/style.css")
async def dashboard_css():
    return FileResponse(BASE_DIR / "style.css", media_type="text/css")

@app.get("/static/app.js")
async def dashboard_js():
    return FileResponse(BASE_DIR / "app.js", media_type="application/javascript")


# Keep this mount LAST: Mount("/") catches every path not handled above.
# The MCP endpoint is available at /mcp.
app.mount("/", mcp_http_app)
