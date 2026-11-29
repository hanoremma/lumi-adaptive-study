# Supabase

Jalankan `supabase_schema.sql` melalui Supabase SQL Editor untuk membuat tabel awal LUMI. Semua tabel aplikasi mengaktifkan Row Level Security (RLS); integrasikan Supabase Auth dan kirim access token pengguna dari backend sebelum membaca/menulis data.

Jangan pernah menaruh `service_role` key di frontend. Untuk operasi per-user, gunakan anon/publishable key bersama access token pengguna. RLS tetap menjadi lapisan otorisasi utama.
