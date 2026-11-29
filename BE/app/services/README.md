# Services

Letakkan business logic dan akses data Supabase di sini (contoh: `materials.py`, `study_plan.py`, `quiz.py`). Router menangani HTTP dan validasi request; service menangani aturan domain/data. Inject client melalui dependency FastAPI `require_supabase` dari `app.core.supabase`.

Sebelum endpoint data digunakan, tambahkan autentikasi Supabase dan teruskan access token pengguna ke client agar kebijakan RLS berjalan sebagai pengguna tersebut. Jangan gunakan service-role key untuk request pengguna biasa.
