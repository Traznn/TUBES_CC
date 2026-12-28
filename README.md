# Perpustakaan Microservices (Tugas Besar 2)

## Menjalankan
    cp .env.example .env      # lalu ganti nilainya
    docker compose up --build -d
Buka http://localhost:8080. Admin dibuat otomatis dari .env; register selalu menjadi role user.

## Hak akses
- admin: semua CRUD.
- user: lihat buku, lihat/ubah profil sendiri, lihat peminjaman sendiri.

## API auth
POST /api/auth/register, /api/auth/login (dapat token), /api/auth/logout.
Endpoint lain wajib header `Authorization: Bearer <token>`.

## Uji load balancing
Sebelum:  python loadtest.py http://localhost:8080 admin PASSWORD
Sesudah:
    docker compose up -d --scale book-service=3 --scale member-service=2 --scale loan-service=2
    docker compose restart gateway
    python loadtest.py http://localhost:8080 admin PASSWORD
