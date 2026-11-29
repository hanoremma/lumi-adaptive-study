"""End-to-end smoke test for POST /api/v1/topics/{topic_id}/questions/generate.

Requires in BE/.env:
    TEST_USER_EMAIL=...      (a user created in Supabase Dashboard > Authentication)
    TEST_USER_PASSWORD=...

Run from the BE folder:
    python scripts/smoke_test_questions.py          # creates sample data, generates, cleans up
    python scripts/smoke_test_questions.py --keep   # keep the sample data afterwards
"""

import sys
from pathlib import Path

BE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BE_ROOT))

from dotenv import dotenv_values  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from supabase import create_client  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.main import app  # noqa: E402

PAGES = [
    ("Hal. 1", "Fotosintesis adalah proses tumbuhan hijau mengubah energi cahaya menjadi energi "
               "kimia. Proses ini terjadi di kloroplas dan menggunakan karbon dioksida serta air."),
    ("Hal. 2", "Hasil fotosintesis adalah glukosa dan oksigen. Klorofil menyerap cahaya merah dan "
               "biru, sedangkan cahaya hijau dipantulkan sehingga daun tampak hijau."),
]


def main() -> None:
    keep = "--keep" in sys.argv
    env = dotenv_values(BE_ROOT / ".env")
    email, password = env.get("TEST_USER_EMAIL"), env.get("TEST_USER_PASSWORD")
    if not email or not password:
        sys.exit("Isi TEST_USER_EMAIL dan TEST_USER_PASSWORD di BE/.env terlebih dulu.")

    sb = create_client(settings.supabase_url, settings.supabase_anon_key)
    session = sb.auth.sign_in_with_password({"email": email, "password": password}).session
    token = session.access_token
    print("1. Login OK")

    material = sb.table("materials").insert(
        {"file_name": "smoke-test.pdf", "file_type": "pdf", "status": "ready"}
    ).execute().data[0]
    sb.table("material_pages").insert(
        [{"material_id": material["id"], "page_number": i, "label": label, "content": text}
         for i, (label, text) in enumerate(PAGES, 1)]
    ).execute()
    topic = sb.table("topics").insert(
        {"material_id": material["id"], "name": "Fotosintesis", "page_start": 1, "page_end": len(PAGES)}
    ).execute().data[0]
    print(f"2. Data contoh dibuat (topic_id={topic['id']})")

    try:
        res = TestClient(app).post(
            f"/api/v1/topics/{topic['id']}/questions/generate",
            json={"count": 3},
            headers={"Authorization": f"Bearer {token}"},
        )
        print(f"3. Endpoint -> HTTP {res.status_code}")
        if res.status_code != 201:
            print(res.json())
            return
        for i, q in enumerate(res.json(), 1):
            print(f"\n   {i}. {q['question']}  (hal. {q['source_page']}, model {q['ai_model']})")
            for j, opt in enumerate(q["options"]):
                print(f"      {'*' if j == q['answer_index'] else ' '} {chr(65 + j)}. {opt}")
    finally:
        if keep:
            print(f"\nData contoh disimpan (material_id={material['id']}).")
        else:
            sb.table("questions").delete().eq("topic_id", topic["id"]).execute()
            sb.table("topics").delete().eq("id", topic["id"]).execute()
            sb.table("material_pages").delete().eq("material_id", material["id"]).execute()
            sb.table("materials").delete().eq("id", material["id"]).execute()
            print("\n4. Data contoh dihapus.")


if __name__ == "__main__":
    main()
