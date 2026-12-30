import io
import os
from pathlib import Path
from typing import Any

from PIL import Image

from app.knowledge_base import (
    build_local_care_recommendation,
    build_local_fertilizer_recommendation,
)
from app.models import GrowthStage, LeafQuality, QualityGrade, TomatoAnalysis

BASE_DIR = Path(__file__).resolve().parent.parent
_MODEL_CACHE: dict[str, Any] = {"path": None, "model": None}

STAGE_PROGRESS_MAP: dict[GrowthStage, int] = {
    "bibit": 15,
    "vegetatif": 35,
    "berbunga": 55,
    "berbuah_muda": 75,
    "berbuah_matang": 95,
    "tidak_terdeteksi": 0,
}


def resolve_model_path(model_path: str | None = None) -> Path:
    raw = model_path or os.getenv("YOLO_MODEL_PATH", "models/best.pt")
    candidate = Path(raw)
    if not candidate.is_absolute():
        candidate = BASE_DIR / candidate
    return candidate


def _get_yolo_model(model_path: Path) -> Any:
    try:
        from ultralytics import YOLO
    except ImportError as exc:
        raise RuntimeError(
            "Paket 'ultralytics' belum terpasang. Jalankan: pip install ultralytics"
        ) from exc

    if not model_path.is_file():
        raise FileNotFoundError(
            f"File model lokal (.pt) tidak ditemukan di: {model_path}. "
            "Letakkan file best.pt di folder models/ atau atur YOLO_MODEL_PATH di .env."
        )

    resolved = str(model_path.resolve())
    if _MODEL_CACHE["path"] != resolved or _MODEL_CACHE["model"] is None:
        _MODEL_CACHE["model"] = YOLO(resolved)
        _MODEL_CACHE["path"] = resolved
    return _MODEL_CACHE["model"]


def _infer_stage_from_labels(labels: list[str]) -> GrowthStage:
    joined = " ".join(label.lower() for label in labels)
    if any(k in joined for k in ("matang", "ripe", "red", "maturation", "full grown", "full_grown")):
        if "unripe" not in joined and "semi-ripe" not in joined and "not_ripe" not in joined:
            return "berbuah_matang"
    if any(k in joined for k in ("unripe", "semi-ripe", "semi_ripe", "not_ripe", "fruit bud", "fruit_bud", "buah_muda", "green")):
        return "berbuah_muda"
    if any(k in joined for k in ("flower", "anthesis", "flowering", "bunga", "berbunga")):
        return "berbunga"
    if any(k in joined for k in ("vegetative", "vegetatif", "stage1", "early_vegetative")):
        return "vegetatif"
    if any(k in joined for k in ("seedling", "bibit", "sprout", "kecambah")):
        return "bibit"
    return "tidak_terdeteksi"


def _classify_leaf_labels(labels_with_conf: list[tuple[str, float]]) -> tuple[LeafQuality, QualityGrade, int, list[str]]:
    if not labels_with_conf:
        return "tidak_terdeteksi", "Grade C", 50, []

    issues: list[str] = []
    healthy_confs: list[float] = []
    disease_confs: list[float] = []

    for label, conf in labels_with_conf:
        lower = label.lower()
        is_stage_only = any(
            k in lower
            for k in ("ripe", "unripe", "flower", "anthesis", "stage1", "stage2", "vegetative", "seedling", "fruit bud", "full grown")
        )
        if is_stage_only:
            continue
        if "healthy" in lower or "sehat" in lower:
            healthy_confs.append(conf)
        else:
            issues.append(label.replace("_", " "))
            disease_confs.append(conf)

    if not healthy_confs and not disease_confs:
        # Model only predicts growth/ripeness stages, no disease classes
        return "sehat", "Grade A", 85, []

    if disease_confs:
        max_dis = max(disease_confs)
        unique_issues = list(dict.fromkeys(issues))
        if max_dis >= 0.65 or len(unique_issues) >= 2:
            score = max(15, int(round((1.0 - max_dis) * 60)))
            return "sakit", "Grade BS/D", score, unique_issues
        score = max(45, int(round((1.0 - max_dis) * 80)))
        return "peringatan_ringan", "Grade C", score, unique_issues

    avg_healthy = sum(healthy_confs) / len(healthy_confs)
    score = min(98, max(75, int(round(avg_healthy * 100))))
    grade: QualityGrade = "Grade A" if score >= 85 else "Grade B"
    return "sehat", grade, score, []


def analyze_with_local_yolo(
    image_bytes: bytes,
    plant_type: str = "Tomat",
    model_path: str | None = None,
) -> tuple[TomatoAnalysis, str]:
    """Run local YOLOv8/YOLO11 (.pt) inference (detection or classification) on image bytes."""
    resolved_path = resolve_model_path(model_path)
    model = _get_yolo_model(resolved_path)
    conf_threshold = float(os.getenv("YOLO_CONFIDENCE", "0.25"))

    image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    results = model.predict(source=image, conf=conf_threshold, verbose=False)
    res = results[0]

    labels_with_conf: list[tuple[str, float]] = []
    if res.boxes is not None and len(res.boxes) > 0:
        for cls_idx, conf in zip(res.boxes.cls.tolist(), res.boxes.conf.tolist()):
            name = str(res.names[int(cls_idx)])
            labels_with_conf.append((name, float(conf)))
    elif res.probs is not None:
        top1_idx = int(res.probs.top1)
        top1_conf = float(res.probs.top1conf)
        labels_with_conf.append((str(res.names[top1_idx]), top1_conf))

    leaf_quality, quality_grade, health_score, issues = _classify_leaf_labels(labels_with_conf)
    growth_stage = _infer_stage_from_labels([lbl for lbl, _ in labels_with_conf])
    growth_progress = STAGE_PROGRESS_MAP[growth_stage]

    top_conf = max((c for _, c in labels_with_conf), default=0.0)
    detected_names = ", ".join(f"{n} ({c:.0%})" for n, c in labels_with_conf[:5])

    if not labels_with_conf:
        summary = f"Model lokal YOLO ({resolved_path.name}) tidak mendeteksi objek atau kelas yang cocok pada gambar."
    else:
        summary = f"Prediksi model lokal YOLO ({resolved_path.name}) untuk {plant_type}: {detected_names}."

    analysis = TomatoAnalysis(
        is_target_plant=bool(labels_with_conf),
        leaf_quality=leaf_quality,
        quality_grade=quality_grade,
        leaf_health_score=health_score,
        detected_leaf_issues=issues,
        growth_stage=growth_stage,
        growth_progress_percent=growth_progress,
        confidence=round(top_conf, 3),
        summary_id=summary,
        care_recommendation_id=build_local_care_recommendation(leaf_quality, issues),
        fertilizer_recommendation_id=build_local_fertilizer_recommendation(plant_type, growth_stage),
    )
    return analysis, f"yolo:{resolved_path.name}"
