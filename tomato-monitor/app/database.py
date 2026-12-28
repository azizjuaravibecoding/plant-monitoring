import json
import sqlite3
from pathlib import Path
from typing import Any

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "tomato_monitor.db"

MIGRATION_COLUMNS: dict[str, str] = {
    "plant_type": "TEXT NOT NULL DEFAULT 'Tomat'",
    "weight_kg": "REAL NOT NULL DEFAULT 1.0",
    "quality_grade": "TEXT NOT NULL DEFAULT 'Grade C'",
    "estimated_price_per_kg_idr": "INTEGER NOT NULL DEFAULT 15000",
    "estimated_total_price_idr": "INTEGER NOT NULL DEFAULT 15000",
    "care_recommendation_id": "TEXT NOT NULL DEFAULT ''",
    "fertilizer_recommendation_id": "TEXT NOT NULL DEFAULT ''",
}


def get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                source TEXT NOT NULL,
                image_filename TEXT NOT NULL,
                model_used TEXT NOT NULL,
                plant_type TEXT NOT NULL DEFAULT 'Tomat',
                weight_kg REAL NOT NULL DEFAULT 1.0,
                is_tomato_plant INTEGER NOT NULL,
                leaf_quality TEXT NOT NULL,
                quality_grade TEXT NOT NULL DEFAULT 'Grade C',
                leaf_health_score INTEGER NOT NULL,
                detected_leaf_issues TEXT NOT NULL,
                growth_stage TEXT NOT NULL,
                growth_progress_percent INTEGER NOT NULL,
                estimated_price_per_kg_idr INTEGER NOT NULL DEFAULT 15000,
                estimated_total_price_idr INTEGER NOT NULL DEFAULT 15000,
                confidence REAL NOT NULL,
                summary_id TEXT NOT NULL,
                recommendation_id TEXT NOT NULL,
                care_recommendation_id TEXT NOT NULL DEFAULT '',
                fertilizer_recommendation_id TEXT NOT NULL DEFAULT ''
            )
            """
        )
        existing_cols = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(predictions)").fetchall()
        }
        for col_name, col_def in MIGRATION_COLUMNS.items():
            if col_name not in existing_cols:
                conn.execute(
                    f"ALTER TABLE predictions ADD COLUMN {col_name} {col_def}"
                )
        conn.commit()


def save_prediction(record: dict[str, Any]) -> int:
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO predictions (
                created_at, source, image_filename, model_used,
                plant_type, weight_kg,
                is_tomato_plant, leaf_quality, quality_grade, leaf_health_score,
                detected_leaf_issues, growth_stage, growth_progress_percent,
                estimated_price_per_kg_idr, estimated_total_price_idr,
                confidence, summary_id, recommendation_id,
                care_recommendation_id, fertilizer_recommendation_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record["created_at"],
                record["source"],
                record["image_filename"],
                record["model_used"],
                record["plant_type"],
                record["weight_kg"],
                1 if record["is_target_plant"] else 0,
                record["leaf_quality"],
                record["quality_grade"],
                record["leaf_health_score"],
                json.dumps(record["detected_leaf_issues"], ensure_ascii=False),
                record["growth_stage"],
                record["growth_progress_percent"],
                record["estimated_price_per_kg_idr"],
                record["estimated_total_price_idr"],
                record["confidence"],
                record["summary_id"],
                record["care_recommendation_id"],
                record["care_recommendation_id"],
                record["fertilizer_recommendation_id"],
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)


def list_predictions(limit: int = 50) -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM predictions ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()

    results: list[dict[str, Any]] = []
    for row in rows:
        item = dict(row)
        item["is_target_plant"] = bool(item.get("is_tomato_plant", 0))
        item["detected_leaf_issues"] = json.loads(item["detected_leaf_issues"])
        if not item.get("care_recommendation_id") and item.get("recommendation_id"):
            item["care_recommendation_id"] = item["recommendation_id"]
        results.append(item)
    return results
