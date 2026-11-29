"""Generate multiple-choice questions for a topic from its material pages using Gemini."""

from fastapi import HTTPException, status
from supabase import Client

from app.schemas.questions import GeminiQuestionSet, GeneratedQuestionSet
from app.services.gemini import generate_structured

# Keep prompts within a safe size for free-tier limits.
MAX_MATERIAL_CHARS = 60_000

SYSTEM_INSTRUCTION = (
    "Kamu adalah tutor yang membuat soal pilihan ganda untuk mahasiswa yang belajar "
    "menghadapi ujian. Buat soal HANYA dari teks materi yang diberikan, jangan menambah "
    "fakta dari luar. Tulis soal dalam bahasa yang sama dengan materi."
)


def _fetch_topic_context(sb: Client, topic_id: str) -> tuple[dict, list[dict], list[dict]]:
    topic_rows = (
        sb.table("topics")
        .select("id, material_id, name, page_start, page_end")
        .eq("id", topic_id)
        .limit(1)
        .execute()
        .data
    )
    if not topic_rows:
        # RLS hides other users' topics, so "not yours" also lands here.
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Topik tidak ditemukan.")
    topic = topic_rows[0]

    subtopics = (
        sb.table("subtopics")
        .select("id, name, page_start, page_end")
        .eq("topic_id", topic_id)
        .order("sort_order")
        .execute()
        .data
    )
    pages = (
        sb.table("material_pages")
        .select("page_number, label, content")
        .eq("material_id", topic["material_id"])
        .gte("page_number", topic["page_start"])
        .lte("page_number", topic["page_end"])
        .order("page_number")
        .execute()
        .data
    )
    if not pages:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Halaman materi untuk topik ini belum tersedia (belum diekstrak).",
        )
    return topic, subtopics, pages


def _build_prompt(topic: dict, subtopics: list[dict], pages: list[dict], count: int) -> str:
    material = ""
    for p in pages:
        block = f"\n--- Halaman {p['page_number']} ({p['label']}) ---\n{p['content']}\n"
        if len(material) + len(block) > MAX_MATERIAL_CHARS:
            break
        material += block

    subtopic_lines = "\n".join(
        f"- id={s['id']} | {s['name']} (hal. {s['page_start']}-{s['page_end']})" for s in subtopics
    ) or "- (tidak ada subtopik)"

    return f"""Topik: {topic['name']} (halaman {topic['page_start']}-{topic['page_end']})

Subtopik:
{subtopic_lines}

Materi:
{material}

Buat tepat {count} soal pilihan ganda tentang topik di atas. Aturan:
- Setiap soal punya tepat 4 opsi; answer_index adalah indeks (0-3) opsi yang benar.
- Variasikan posisi jawaban benar.
- explanation: 1-3 kalimat mengapa jawaban itu benar.
- source_page: nomor halaman materi yang menjadi dasar soal.
- subtopic_id: id subtopik yang paling relevan dari daftar di atas, atau null.
"""


def generate_questions_for_topic(sb: Client, topic_id: str, count: int) -> list[dict]:
    topic, subtopics, pages = _fetch_topic_context(sb, topic_id)

    result, model_used = generate_structured(
        _build_prompt(topic, subtopics, pages, count),
        response_schema=GeminiQuestionSet,
        validate_as=GeneratedQuestionSet,
        system_instruction=SYSTEM_INSTRUCTION,
    )

    valid_subtopics = {s["id"] for s in subtopics}
    page_numbers = [p["page_number"] for p in pages]
    rows = []
    for q in result.questions[:count]:
        source_page = q.source_page
        if source_page not in page_numbers:
            # Clamp hallucinated page numbers into the topic's range.
            source_page = min(page_numbers, key=lambda n: abs(n - source_page))
        rows.append(
            {
                "topic_id": topic_id,
                "subtopic_id": q.subtopic_id if q.subtopic_id in valid_subtopics else None,
                "question": q.question,
                "options": q.options,
                "answer_index": q.answer_index,
                "explanation": q.explanation or None,
                "source_page": source_page,
                "ai_model": model_used,
            }
        )

    # user_id defaults to auth.uid() in the database.
    return sb.table("questions").insert(rows).execute().data
