from typing import Literal
from pydantic import BaseModel, Field


LeafQuality = Literal["sehat", "peringatan_ringan", "sakit", "tidak_terdeteksi"]
QualityGrade = Literal["Grade A", "Grade B", "Grade C", "Grade BS/D"]
GrowthStage = Literal[
    "bibit",
    "vegetatif",
    "berbunga",
    "berbuah_muda",
    "berbuah_matang",
    "tidak_terdeteksi",
]


class TomatoAnalysis(BaseModel):
    """Structured analysis result for a plant image."""

    is_target_plant: bool = Field(
        description="True if the image clearly shows the specified plant, leaf, or fruit."
    )
    leaf_quality: LeafQuality = Field(
        description="Overall leaf health category: sehat, peringatan_ringan, sakit, or tidak_terdeteksi."
    )
    quality_grade: QualityGrade = Field(
        description="Commercial quality grade estimate: Grade A, Grade B, Grade C, or Grade BS/D."
    )
    leaf_health_score: int = Field(
        ge=0,
        le=100,
        description="Leaf health score from 0 (severely diseased/dead) to 100 (very healthy).",
    )
    detected_leaf_issues: list[str] = Field(
        default_factory=list,
        description="List of observed leaf symptoms in Indonesian, e.g. 'daun menguning', 'bercak daun', 'layu', 'keriting'. Empty if healthy.",
    )
    growth_stage: GrowthStage = Field(
        description="Current growth stage: bibit, vegetatif, berbunga, berbuah_muda, berbuah_matang, or tidak_terdeteksi."
    )
    growth_progress_percent: int = Field(
        ge=0,
        le=100,
        description="Estimated growth progress from seedling (0-20), vegetative (21-45), flowering (46-65), young fruit (66-85), to ripe fruit (86-100).",
    )
    confidence: float = Field(
        ge=0.0,
        le=1.0,
        description="Model confidence between 0.0 and 1.0.",
    )
    summary_id: str = Field(
        description="Concise 1-2 sentence summary of plant condition in Indonesian."
    )
    care_recommendation_id: str = Field(
        description="Plant care & GAP/PHT recommendation based on leaf quality and symptoms in Indonesian."
    )
    fertilizer_recommendation_id: str = Field(
        description="Fertilizer recommendation tailored to the plant type, growth stage, and leaf condition in Indonesian."
    )
