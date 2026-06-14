import os
import subprocess
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, field_validator

from optimize import optimize_prompt
from scanner import generate_claude_md, count_files

app = FastAPI(title="claude-optimizer")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["POST"],
    allow_headers=["Content-Type"],
)


# ── Request models ────────────────────────────────────────────────────────────

class OptimizeRequest(BaseModel):
    prompt: str

    @field_validator("prompt")
    @classmethod
    def prompt_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("prompt cannot be empty")
        if len(v) > 10_000:
            raise ValueError("prompt too long (max 10 000 chars)")
        return v


ALLOWED_ROOTS = [
    os.path.expanduser("~/Desktop"),
    os.path.expanduser("~/Documents"),
    os.path.expanduser("~/Projects"),
    os.path.expanduser("~/Developer"),
]

def _validate_safe_path(v: str) -> str:
    expanded = os.path.realpath(os.path.expanduser(v))
    if not os.path.isdir(expanded):
        raise ValueError(f"Klasör bulunamadı: {v}")
    if not any(expanded.startswith(root) for root in ALLOWED_ROOTS):
        raise ValueError("Güvenlik: sadece Desktop, Documents, Projects veya Developer klasörlerine izin verilir")
    return expanded


class SaveClaudeMdRequest(BaseModel):
    claude_md: str
    project_path: str

    @field_validator("project_path")
    @classmethod
    def path_must_exist(cls, v: str) -> str:
        return _validate_safe_path(v)


# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.post("/optimize")
async def optimize(req: OptimizeRequest) -> dict:
    try:
        return optimize_prompt(req.prompt)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class ScanRequest(BaseModel):
    project_path: str

    @field_validator("project_path")
    @classmethod
    def path_must_exist(cls, v: str) -> str:
        return _validate_safe_path(v)


@app.get("/pick-folder")
async def pick_folder() -> dict:
    try:
        result = subprocess.run(
            ["osascript", "-e", 'set f to choose folder with prompt "Proje klasörünü seçin" default location (path to desktop)\nPOSIX path of f'],
            capture_output=True, text=True, timeout=60,
        )
        if result.returncode != 0:
            raise HTTPException(status_code=400, detail="Klasör seçilmedi")
        path = result.stdout.strip().rstrip("/")
        return {"path": path}
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=408, detail="Zaman aşımı")


@app.post("/count-files")
async def count_files_endpoint(req: ScanRequest) -> dict:
    try:
        n = count_files(req.project_path)
        return {"file_count": n, "estimated_seconds": n * 8}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/scan")
async def scan(req: ScanRequest) -> dict:
    """Scan directory with Ollama, return CLAUDE.md preview without saving."""
    try:
        claude_md, file_count, token_estimate = generate_claude_md(req.project_path)
        return {
            "claude_md": claude_md,
            "file_count": file_count,
            "token_estimate": token_estimate,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/save-claude-md")
async def save_claude_md(req: SaveClaudeMdRequest) -> dict:
    try:
        target = os.path.join(req.project_path, "CLAUDE.md")
        with open(target, "w", encoding="utf-8") as f:
            f.write(req.claude_md)
        return {"saved_to": target}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
