"""Research-backed reference rules extracted from the user's agricultural compendium."""

from typing import Any

# Lestari, Nuzuliyah, & Malika (2024), AgroSainTa Vol. 8 No. 1 (DOI: 10.51589/ags.v8i01.3738)
# K-Smart Greenhouse beef tomato empirical pricing tiers (IDR per kg)
TOMATO_GRADE_PRICES_IDR: dict[str, dict[str, Any]] = {
    "Grade A": {
        "price_per_kg": 35000,
        "criteria": "Mutu prima (SNI/Codex Extra Class): daun & buah sehat, ukuran seragam, bebas cacat/bercak.",
    },
    "Grade B": {
        "price_per_kg": 25000,
        "criteria": "Mutu baik (Class I): sedikit ketidaksempurnaan ringan, layak pasar ritel modern.",
    },
    "Grade C": {
        "price_per_kg": 15000,
        "criteria": "Mutu sedang (Class II): gejala stres/bercak ringan-sedang atau ukuran tidak seragam.",
    },
    "Grade BS/D": {
        "price_per_kg": 10000,
        "criteria": "Mutu rendah / afkir (BS): daun/buah sakit berat, cacat fisiologis, atau rusak.",
    },
}

QUALITY_TO_DEFAULT_GRADE: dict[str, str] = {
    "sehat": "Grade A",
    "peringatan_ringan": "Grade C",
    "sakit": "Grade BS/D",
    "tidak_terdeteksi": "Grade C",
}

AI_DISCLAIMER_ID = (
    "PERINGATAN: Ini adalah hasil prediksi AI (gemini-3.5-flash-lite) dan estimasi berbasis "
    "referensi riset, sehingga BISA SALAH atau berbeda dengan kondisi lapangan. "
    "Acuan harga menggunakan studi tomat beef greenhouse (Lestari dkk., 2024) yang dapat "
    "berbeda menurut varietas, musim, dan saluran pasar. Dosis pupuk sebaiknya dikonfirmasi "
    "dengan uji tanah (PUTS/lab)."
)

REFERENCE_CITATIONS: list[str] = [
    "Lestari, Nuzuliyah, & Malika (2024) - AgroSainTa Vol. 8 No. 1 (Harga per grade tomat beef)",
    "SNI 01-3162-1992 & Codex Stan 293-2008 (Standar mutu tomat segar) + SNI 7313:2024 (BMR)",
    "Permentan No. 22/2021 & Indo-GAP (Budidaya Hortikultura yang Baik & PHT)",
    "Widowati (2024) / BSIP & Balitsa (Pemupukan berimbang N, P, K & bahan organik)",
]

FERTILIZER_GUIDES: dict[str, str] = {
    "tomat": (
        "Acuan Tomat & Hortikultura (Widowati 2024; Balitsa): gunakan pemupukan berimbang "
        "organik + anorganik (NPK 15-10-12 atau Urea/ZA + SP-36/TSP + KCl/ZK sesuai uji tanah). "
        "Tambahkan dolomit 1-2 ton/ha jika pH < 6 dan jaga kecukupan Kalsium (Ca) serta kelembapan "
        "tanah stabil di fase berbunga-berbuah untuk mencegah busuk ujung buah (Blossom End Rot). "
        "Konsentrasi kocor referensi: 4-10 kg NPK per 200 L air (20-50 g/L)."
    ),
    "cabai": (
        "Acuan Cabai Merah (SOP Cabai Merah 2014; Widyastuti dkk.): kompos matang 15-20 ton/ha "
        "(atau 0,5-1 kg/polybag) + dolomit 1-2 ton/ha jika pH < 6. Pupuk dasar lahan: Urea 300 kg/ha + "
        "ZA 150 kg/ha + SP-36 600 kg/ha + KCl 300 kg/ha sebelum mulsa. Untuk polybag latosol 10 kg: "
        "0,5 kg pupuk kandang + 2 g NPK 13-13-13/tanaman."
    ),
    "terong": (
        "Acuan Terong (Fatmawati & Al Afgani, AgroSainTa): pupuk organik dasar + mulsa organik + "
        "Pupuk Organik Cair (POC) 300 L/ha diberikan bertahap (40% pra-tanam, 30% 14 HST, "
        "20% saat berbunga, 10% fase akhir) dipadukan NPK berimbang."
    ),
    "bawang merah": (
        "Acuan Bawang Merah (Balitsa M-46; Susila 2006; AgroSainTa): pupuk kandang ayam 10-20 ton/ha "
        "atau kambing 30 ton/ha + dolomit 1-1,5 ton/ha jika pH < 5,6. Dasar: TSP 90 kg P2O5/ha. "
        "Susulan (10-15 & 30-35 HST): 180 kg N/ha (1/2 Urea + 1/2 ZA) + 50-100 kg K2O/ha, "
        "atau opsi PGPR + organik yang dapat menghemat NPK kimia hingga 75% (125 kg/ha)."
    ),
    "sayuran daun": (
        "Acuan Sawi/Bayam/Kangkung (Tim Prima Tani Balitsa 2007): pupuk kandang matang 10-15 ton/ha + "
        "dolomit 1-2 ton/ha jika pH < 6,5. Sawi/Petsai: Urea 130-200 kg/ha (dibagi 2x) + "
        "SP-36 100 kg/ha + KCl 50-75 kg/ha. Kangkung air: susulan Urea 1 minggu pasca-panen."
    ),
    "kentang": (
        "Acuan Kentang/Umbi (Susila 2006; Future Journal 2025): pemupukan berimbang sesuai fase "
        "dengan manajemen pH ketat untuk mencegah keracunan Al/Mn serta kecukupan Kalium (K) "
        "dan mikronutrien (B, Zn, Fe, Mn, Cu, Mo)."
    ),
}


def get_fertilizer_reference(plant_type: str) -> str:
    key = plant_type.strip().lower()
    for candidate, guide in FERTILIZER_GUIDES.items():
        if candidate in key or key in candidate:
            return guide
    return FERTILIZER_GUIDES["tomat"]


def calculate_price_estimate(quality_grade: str, weight_kg: float) -> dict[str, Any]:
    tier = TOMATO_GRADE_PRICES_IDR.get(quality_grade, TOMATO_GRADE_PRICES_IDR["Grade C"])
    price_per_kg = int(tier["price_per_kg"])
    safe_weight = max(0.0, float(weight_kg))
    total_price = int(round(price_per_kg * safe_weight))
    return {
        "quality_grade": quality_grade if quality_grade in TOMATO_GRADE_PRICES_IDR else "Grade C",
        "estimated_price_per_kg_idr": price_per_kg,
        "estimated_total_price_idr": total_price,
        "grade_criteria_id": tier["criteria"],
    }


def build_local_care_recommendation(leaf_quality: str, issues: list[str]) -> str:
    issue_text = ", ".join(issues) if issues else "tidak ada gejala spesifik"
    if leaf_quality == "sehat":
        return (
            "Pertahankan praktik GAP (Permentan No. 22/2021): jaga sanitasi kebun, drainase, "
            "dan kelembapan tanah stabil. Lakukan pemantauan rutin tanpa penyemprotan kimia terjadwal."
        )
    if leaf_quality == "peringatan_ringan":
        return (
            f"Terdeteksi indikasi ringan ({issue_text}). Terapkan PHT: pangkas daun tergejala ringan, "
            "periksa kecukupan hara (N/K/Mg pada daun tua vs Ca pada pucuk/buah), dan gunakan agen "
            "hayati (Trichoderma/PGPR) atau perangkap kuning bila ada vektor hama."
        )
    if leaf_quality == "sakit":
        return (
            f"Terdeteksi gejala penyakit/stres ({issue_text}). Segera isolasi/buang bagian daun sakit "
            "berat, perbaiki sirkulasi udara & drainase, hindari penyiraman membasahi daun di sore hari, "
            "dan terapkan pengendalian PHT (agen hayati Trichoderma/Beauveria; pestisida sesuai SNI 7313:2024 hanya jika melewati ambang ekonomi)."
        )
    return "Pastikan objek daun/tanaman terlihat jelas dan cukup cahaya untuk evaluasi perawatan GAP/PHT."


def build_local_fertilizer_recommendation(plant_type: str, growth_stage: str) -> str:
    base_guide = get_fertilizer_reference(plant_type)
    stage_note = {
        "bibit": "Fokus fase bibit: media tanam steril + kompos matang dan pupuk starter dosis ringan.",
        "vegetatif": "Fokus fase vegetatif: prioritaskan N berimbang + bahan organik untuk pertumbuhan daun dan batang.",
        "berbunga": "Fokus fase berbunga: kurangi kelebihan N, tingkatkan P, K, dan Kalsium (Ca) untuk mencegah rontok bunga & Blossom End Rot.",
        "berbuah_muda": "Fokus fase buah muda: jaga suplai Kalium (K), Kalsium (Ca), dan kelembapan tanah stabil agar ukuran buah optimal.",
        "berbuah_matang": "Fokus fase matang: hentikan pemupukan N berlebih, jaga K dan kebersihan panen sesuai GAP.",
    }.get(growth_stage, "Sesuaikan dosis pupuk dengan fase tumbuh aktual dan hasil uji tanah (PUTS/lab).")
    return f"{stage_note} {base_guide}"
