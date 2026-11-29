# LUMI Backend

Backend awal berbasis FastAPI, disiapkan agar bisa dihubungkan ke Supabase. Fokus awal schema mengikuti fitur prototipe: materi dan halaman, topik/subtopik, soal, preferensi belajar, jadwal ujian/kegiatan, sesi belajar, dan riwayat kuis.

## Struktur

- `app/main.py` — inisialisasi FastAPI, CORS, dan router versi API.
- `app/core/config.py` — konfigurasi aplikasi dan environment.
- `app/core/supabase.py` — dependency untuk client Supabase per request, meneruskan Bearer JWT agar RLS berlaku.
- `app/routers/` — lapisan endpoint HTTP; endpoint health awal tersedia.
- `app/schemas/` — model request/response Pydantic.
- `app/services/` — business logic dan query Supabase.
- `supabase/supabase_schema.sql` — tabel, index, trigger, dan kebijakan RLS awal.

## Menjalankan lokal

Dari folder `BE`, buat virtual environment, install dependency, lalu jalankan:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Buka dokumentasi interaktif di `http://127.0.0.1:8000/docs`; health check ada di `http://127.0.0.1:8000/api/v1/health`.

## Menghubungkan Supabase

1. Isi `SUPABASE_URL` dan `SUPABASE_ANON_KEY` di `.env` (atau salin `.env.example`). Gunakan anon/publishable key, bukan service-role key.
2. Jalankan `supabase/supabase_schema.sql` lewat Supabase SQL Editor.
3. Integrasikan Supabase Auth pada frontend. Kirim access token sebagai `Authorization: Bearer <access-token>` pada request ke endpoint yang memakai dependency `require_supabase`.
4. Implementasikan fitur pada service dan router sesuai kebutuhan. Karena RLS diaktifkan, query dengan client user-scoped hanya bisa melihat/mengubah data milik pengguna tersebut.

## Gemini (LLM)

1. Buat API key di https://aistudio.google.com/apikey, lalu isi `GEMINI_API_KEY` di `.env`. Key hanya disimpan di backend; jangan taruh di frontend.
2. `GEMINI_MODEL` opsional (default `gemini-2.5-flash`).
3. Wrapper ada di `app/services/gemini.py` (`generate_structured`): meminta output JSON sesuai skema Pydantic lalu memvalidasinya.
4. Endpoint contoh: `POST /api/v1/topics/{topic_id}/questions/generate` dengan body `{"count": 5}` dan header Bearer token user. Endpoint membaca `topics`, `subtopics`, dan `material_pages`, meminta Gemini membuat soal, lalu menyimpannya ke `questions`.

Saat ini fitur yang tersedia baru health check, fondasi koneksi, dan generate soal; fitur data dan autentikasi belum diimplementasikan penuh. `.env` lokal sengaja diabaikan Git.
