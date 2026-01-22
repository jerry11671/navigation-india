from __future__ import annotations

import hashlib
import time
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel

from app.api.god_mode import AdminContext, require_admin4
from app.core.config import AppConfig

router = APIRouter(prefix="/v1/multimodal", tags=["multimodal"])


class MultimodalUploadResponse(BaseModel):
    ok: bool
    admin_id: str
    file_id: str
    file_type: str
    file_size: int
    storage_path: str
    message: str


@router.post("/upload")
async def upload_multimodal(
    file: UploadFile = File(...),
    context: str = Form("ui_feedback"),
    description: str = Form(""),
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Upload multimodal input (screenshot, video, audio) for Architect analysis.
    
    Supported formats:
    - Images: jpg, jpeg, png, gif, webp
    - Videos: mp4, mov, avi, webm
    - Audio: mp3, wav, m4a, ogg
    
    Usage:
    - Upload screenshot of UI issue
    - Upload video of user flow problem
    - Upload audio recording of feedback
    """
    config = AppConfig.from_env()
    
    # Validate file type
    file_extension = Path(file.filename or "").suffix.lower()
    
    supported_images = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"}
    supported_videos = {".mp4", ".mov", ".avi", ".webm", ".mkv"}
    supported_audio = {".mp3", ".wav", ".m4a", ".ogg", ".flac"}
    
    all_supported = supported_images | supported_videos | supported_audio
    
    if file_extension not in all_supported:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {file_extension}. Supported: {', '.join(all_supported)}"
        )
    
    # Determine file type
    if file_extension in supported_images:
        file_type = "image"
    elif file_extension in supported_videos:
        file_type = "video"
    else:
        file_type = "audio"
    
    # Read file content
    content = await file.read()
    file_size = len(content)
    
    # Generate file ID
    file_hash = hashlib.sha256(content).hexdigest()[:16]
    file_id = f"{file_type}_{int(time.time())}_{file_hash}"
    
    # Storage path
    base_dir = Path(__file__).resolve().parents[2]
    storage_dir = base_dir / "multimodal_uploads" / ctx.admin_id
    storage_dir.mkdir(parents=True, exist_ok=True)
    
    storage_path = storage_dir / f"{file_id}{file_extension}"
    
    # Save file
    storage_path.write_bytes(content)
    
    # Log upload
    print(f"📎 Multimodal Upload: {file_type} from {ctx.admin_id}")
    print(f"   File: {file.filename} ({file_size} bytes)")
    print(f"   Context: {context}")
    print(f"   Description: {description}")
    
    # TODO: In production, integrate with:
    # - Vision API (OpenAI GPT-4V, Google Vision) for image analysis
    # - Transcription API (Whisper, Google Speech-to-Text) for audio
    # - Video processing for frame extraction and analysis
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "file_id": file_id,
        "file_type": file_type,
        "file_size": file_size,
        "storage_path": str(storage_path),
        "message": f"Uploaded {file_type}. I'll analyze it and get back to you with findings.",
        "next_steps": {
            "image": "I'll analyze the screenshot and identify UI issues or improvements.",
            "video": "I'll extract key frames and analyze the user flow.",
            "audio": "I'll transcribe the audio and extract actionable feedback.",
        }.get(file_type, "Processing..."),
    }


@router.get("/uploads")
async def list_uploads(
    file_type: Optional[str] = None,
    limit: int = 10,
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    List multimodal uploads for the admin.
    """
    base_dir = Path(__file__).resolve().parents[2]
    storage_dir = base_dir / "multimodal_uploads" / ctx.admin_id
    
    if not storage_dir.exists():
        return {
            "ok": True,
            "admin_id": ctx.admin_id,
            "uploads": [],
            "total": 0,
        }
    
    # List files
    files = list(storage_dir.glob("*"))
    
    # Filter by type if specified
    if file_type:
        files = [f for f in files if f.name.startswith(file_type)]
    
    # Sort by modification time (newest first)
    files.sort(key=lambda f: f.stat().st_mtime, reverse=True)
    
    # Limit results
    files = files[:limit]
    
    uploads = [
        {
            "file_id": f.stem,
            "file_name": f.name,
            "file_type": f.name.split("_")[0],
            "file_size": f.stat().st_size,
            "uploaded_at": f.stat().st_mtime,
        }
        for f in files
    ]
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "uploads": uploads,
        "total": len(uploads),
    }


@router.delete("/uploads/{file_id}")
async def delete_upload(
    file_id: str,
    ctx: AdminContext = Depends(require_admin4),
) -> Dict[str, Any]:
    """
    Delete a multimodal upload.
    """
    base_dir = Path(__file__).resolve().parents[2]
    storage_dir = base_dir / "multimodal_uploads" / ctx.admin_id
    
    # Find file
    files = list(storage_dir.glob(f"{file_id}.*"))
    
    if not files:
        raise HTTPException(status_code=404, detail="File not found")
    
    # Delete file
    files[0].unlink()
    
    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "file_id": file_id,
        "message": "File deleted successfully",
    }
