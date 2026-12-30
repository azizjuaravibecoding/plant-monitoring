import importlib.util
import os
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.analyzer import analyze_plant_image
from app.database import init_db, list_predictions, save_prediction
from app.knowledge_base import (
    AI_DISCLAIMER_ID,
    REFERENCE_CITATIONS,
    calculate_price_estimate,
)
from app.local_yolo import analyze_with_local_yolo, resolve_model_path

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

UPLOAD_DIR = BASE_DIR / "data" / "uploads"
STATIC_DIR = BASE_DIR / "static"
MODELS_DIR = BASE_DIR / "models"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
STATIC_DIR.mkdir(parents=True, exist_ok=True)
MODELS_DIR.mkdir(parents=True, exist_ok=True)

init_db()

app = FastAPI(title="Tomato Monitor AI", version="1.2.0")
app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

ALLOWED_MIME_TYPES = {
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}

EngineType = Literal["gemini", "yolo"]


def _get_default_engine() -> EngineType:
    env_engine = os.getenv("PREDICTION_ENGINE", "gemini").strip().lower()
    return "yolo" if env_engine == "yolo" else "gemini"


def _process_image_bytes(
    image_bytes: bytes,
    mime_type: str,
    source: str,
    plant_type: str,
    weight_kg: float,
    engine: EngineType,
) -> dict[str, Any]:
    if not image_bytes:
        raise HTTPException(status_code=400, detail="File gambar kosong.")

    normalized_mime = mime_type.split(";")[0].strip().lower()
    if normalized_mime not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Format gambar tidak didukung: {normalized_mime}. Gunakan JPEG, PNG, atau WebP.",
        )

    clean_plant_type = plant_type.strip() or "Tomat"
    safe_weight = max(0.01, float(weight_kg))

    ext = ALLOWED_MIME_TYPES[normalized_mime]
    filename = f"{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}{ext}"
    image_path = UPLOAD_DIR / filename
    image_path.write_bytes(image_bytes)

    try:
        if engine == "yolo":
            analysis, model_used = analyze_with_local_yolo(
                image_bytes=image_bytes,
                plant_type=clean_plant_type,
            )
        else:
            analysis, model_used = analyze_plant_image(
                image_bytes=image_bytes,
                mime_type=normalized_mime,
                plant_type=clean_plant_type,
                weight_kg=safe_weight,
            )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=502, detail=f"Gagal menganalisis gambar ({engine}): {exc}"
        ) from exc

    price_info = calculate_price_estimate(analysis.quality_grade, safe_weight)

    record = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "source": source,
        "image_filename": filename,
        "model_used": model_used,
        "plant_type": clean_plant_type,
        "weight_kg": safe_weight,
        **analysis.model_dump(),
        **price_info,
        "ai_disclaimer": AI_DISCLAIMER_ID,
        "reference_sources": REFERENCE_CITATIONS,
    }
    record_id = save_prediction(record)
    record["id"] = record_id
    record["image_url"] = f"/uploads/{filename}"
    return record


@app.get("/")
def serve_dashboard() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
def health_check() -> dict[str, Any]:
    yolo_path = resolve_model_path()
    return {
        "status": "ok",
        "default_engine": _get_default_engine(),
        "model": os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        "api_key_configured": bool(os.getenv("GEMINI_API_KEY")),
        "yolo_available": importlib.util.find_spec("ultralytics") is not None,
        "yolo_model_path": str(yolo_path),
        "yolo_model_exists": yolo_path.is_file(),
        "ai_disclaimer": AI_DISCLAIMER_ID,
    }


@app.get("/api/models")
def list_local_models() -> dict[str, Any]:
    pt_files = sorted(p.name for p in MODELS_DIR.glob("*.pt"))
    yolo_path = resolve_model_path()
    return {
        "configured_path": str(yolo_path),
        "configured_exists": yolo_path.is_file(),
        "available_pt_files": pt_files,
    }


@app.post("/api/predict")
async def predict_upload(
    file: UploadFile = File(...),
    source: str = Query(default="dashboard_upload"),
    plant_type: str = Query(default="Tomat"),
    weight_kg: float = Query(default=1.0, gt=0),
    engine: EngineType | None = Query(default=None),
) -> dict[str, Any]:
    image_bytes = await file.read()
    mime_type = file.content_type or "image/jpeg"
    selected_engine = engine or _get_default_engine()
    return _process_image_bytes(
        image_bytes=image_bytes,
        mime_type=mime_type,
        source=source,
        plant_type=plant_type,
        weight_kg=weight_kg,
        engine=selected_engine,
    )


@app.post("/api/predict/realtime")
async def predict_realtime(
    file: UploadFile = File(...),
    plant_type: str = Query(default="Tomat"),
    weight_kg: float = Query(default=1.0, gt=0),
    engine: EngineType = Query(default="yolo"),
) -> dict[str, Any]:
    """Fast in-memory prediction for live webcam stream without saving every frame to disk/DB."""
    image_bytes = await file.read()
    if not image_bytes:
        raise HTTPException(status_code=400, detail="Frame gambar kosong.")

    mime_type = (file.content_type or "image/jpeg").split(";")[0].strip().lower()
    clean_plant_type = plant_type.strip() or "Tomat"
    safe_weight = max(0.01, float(weight_kg))

    t0 = time.perf_counter()
    try:
        if engine == "yolo":
            analysis, model_used = analyze_with_local_yolo(
                image_bytes=image_bytes,
                plant_type=clean_plant_type,
            )
        else:
            analysis, model_used = analyze_plant_image(
                image_bytes=image_bytes,
                mime_type=mime_type,
                plant_type=clean_plant_type,
                weight_kg=safe_weight,
            )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=502, detail=f"Gagal menganalisis frame ({engine}): {exc}"
        ) from exc

    inference_ms = round((time.perf_counter() - t0) * 1000, 1)
    price_info = calculate_price_estimate(analysis.quality_grade, safe_weight)
    return {
        "model_used": model_used,
        "plant_type": clean_plant_type,
        "weight_kg": safe_weight,
        "inference_ms": inference_ms,
        **analysis.model_dump(),
        **price_info,
        "ai_disclaimer": AI_DISCLAIMER_ID,
    }


@app.post("/api/esp32/upload")
async def predict_esp32_raw(
    request: Request,
    source: str = Query(default="esp32-cam"),
    plant_type: str = Query(default="Tomat"),
    weight_kg: float = Query(default=1.0, gt=0),
    engine: EngineType | None = Query(default=None),
) -> dict[str, Any]:
    """Accept raw JPEG bytes directly from ESP32-CAM HTTP POST."""
    image_bytes = await request.body()
    content_type = request.headers.get("content-type", "image/jpeg")
    if content_type == "application/octet-stream":
        content_type = "image/jpeg"
    selected_engine = engine or _get_default_engine()
    return _process_image_bytes(
        image_bytes=image_bytes,
        mime_type=content_type,
        source=source,
        plant_type=plant_type,
        weight_kg=weight_kg,
        engine=selected_engine,
    )


@app.get("/api/history")
def get_history(limit: int = 30) -> dict[str, Any]:
    items = list_predictions(limit=limit)
    for item in items:
        item["image_url"] = f"/uploads/{item['image_filename']}"
        item["ai_disclaimer"] = AI_DISCLAIMER_ID
        item["reference_sources"] = REFERENCE_CITATIONS
    return {"items": items}
