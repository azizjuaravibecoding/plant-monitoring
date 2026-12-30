import base64
import os
from google import genai

from app.knowledge_base import get_fertilizer_reference
from app.models import TomatoAnalysis


def build_plant_prompt(plant_type: str, weight_kg: float) -> str:
    fertilizer_ref = get_fertilizer_reference(plant_type)
    return f"""Anda adalah ahli agronomi hortikultura yang mengacu pada standar Permentan No. 22/2021 (GAP), Indo-GAP, SNI 01-3162-1992, Codex Stan 293-2008, dan Widowati (2024).

Target analisis:
- Jenis tanaman: {plant_type}
- Estimasi berat tanaman/panen yang diinput pengguna: {weight_kg:.2f} kg

Analisis gambar ini secara teliti untuk 4 hal berikut:
1. Kualitas tanaman melalui kondisi daun:
   - Perhatikan gejala hara mobil (N, P, K, Mg muncul di daun tua bawah lebih dulu) vs imobil (Ca muncul di pucuk/daun muda & ujung buah/Blossom End Rot), bercak cokelat/hitam, keriting, atau layu.
   - Tentukan `leaf_quality`: "sehat", "peringatan_ringan", "sakit", atau "tidak_terdeteksi".
   - Tentukan `quality_grade` komersial berdasarkan kondisi visual:
     * "Grade A": mutu prima / sehat optimal, bebas bercak dan cacat berarti.
     * "Grade B": mutu baik, hanya ada ketidaksempurnaan sangat ringan.
     * "Grade C": mutu sedang, tampak stres/kekuningan/bercak ringan-sedang.
     * "Grade BS/D": mutu rendah/afkir, daun atau buah sakit berat/rusak.
2. Fase pertumbuhan (dari kecil sampai berbuah):
   - "bibit", "vegetatif", "berbunga", "berbuah_muda", "berbuah_matang", atau "tidak_terdeteksi".
3. Rekomendasi perawatan (`care_recommendation_id`) berdasarkan kualitas daun & gejala yang terlihat:
   - Terapkan prinsip Pengendalian Hama Terpadu (PHT) & GAP (hindari penyemprotan kimia terjadwal tanpa ambang ekonomi, utamakan sanitasi, drainase, mulsa, agen hayati seperti Trichoderma/Beauveria/PGPR bila ada gejala penyakit/hama, serta pascapanen/sorting).
4. Rekomendasi pupuk (`fertilizer_recommendation_id`) berdasarkan jenis tanaman ({plant_type}) dan fase pertumbuhannya:
   - Gunakan patokan riset berikut: {fertilizer_ref}

Berikan seluruh output teks dalam Bahasa Indonesia yang ringkas, jelas, dan praktis."""


def analyze_plant_image(
    image_bytes: bytes,
    mime_type: str,
    plant_type: str = "Tomat",
    weight_kg: float = 1.0,
) -> tuple[TomatoAnalysis, str]:
    """Send an image to Gemini API and return structured TomatoAnalysis + model name."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY belum diset di environment atau file .env")

    model_name = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    client = genai.Client(api_key=api_key)

    b64_image = base64.b64encode(image_bytes).decode("utf-8")
    prompt = build_plant_prompt(plant_type=plant_type, weight_kg=weight_kg)

    interaction = client.interactions.create(
        model=model_name,
        input=[
            {"type": "text", "text": prompt},
            {"type": "image", "data": b64_image, "mime_type": mime_type},
        ],
        response_format={
            "type": "text",
            "mime_type": "application/json",
            "schema": TomatoAnalysis.model_json_schema(),
        },
        store=False,
    )

    if not interaction.output_text:
        raise RuntimeError("Model tidak mengembalikan output teks.")

    result = TomatoAnalysis.model_validate_json(interaction.output_text)
    return result, model_name
