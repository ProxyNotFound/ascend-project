# ASCEND

**Academic & Personal Development System**  
*Build Your Progress. Shape Your Future.*

ASCEND adalah aplikasi Django untuk mengelola akademik dan pengembangan diri. Seluruh data fitur disimpan melalui Django ORM di MariaDB; tidak ada fallback SQLite.

## Modul

1. Dashboard berbasis data akun yang sedang masuk.
2. Akademik: semester, mata kuliah, nilai, IPS, IPK, dan simulator nilai.
3. Tugas, kalender jadwal, dan timer fokus.
4. Kebiasaan, check-in, streak, riwayat, dan kalender bulanan.
5. Tujuan dan milestone.
6. XP, level, dan quest harian/mingguan.

Autentikasi memakai model `User` bawaan Django. Model inti tetap memakai nama `Semester`, `Course`, `Task`, `Schedule`, `Habit`, `HabitLog`, `Goal`, `Milestone`, `UserProgress`, dan `Quest`. Model tambahan `FocusSession` menyimpan riwayat timer fokus yang sebelumnya belum tersedia.

## Kebutuhan

- Python 3.13
- Django 5.2 LTS
- MariaDB 10.5 atau lebih baru (lingkungan ASCEND saat ini: MariaDB 12.3.4)
- Node.js dan npm untuk membangun Tailwind CSS 4 serta bundle JavaScript
- Database `ascend_db` dengan encoding `utf8mb4`

Django 5.2 tidak mendukung MariaDB 10.4.32 dari instalasi XAMPP lama. Pastikan server MariaDB yang aktif memenuhi versi minimum Django.

## Menyiapkan proyek di Windows

Jalankan perintah dari folder root proyek. Bila virtual environment belum dibuat:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
```

Salin `.env.example` menjadi `.env`, lalu isi `DJANGO_SECRET_KEY` dengan secret acak. Jangan mengunggah `.env` ke GitHub. Buat database melalui phpMyAdmin atau MariaDB:

```sql
CREATE DATABASE ascend_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

Contoh variabel untuk XAMPP lokal:

```dotenv
DB_NAME=ascend_db
DB_USER=root
DB_PASSWORD=
DB_HOST=127.0.0.1
DB_PORT=3306
DEBUG=True
```

Pasang dependency frontend dan bangun aset CSS/JavaScript:

```powershell
Push-Location frontend
npm ci
npm run build
Pop-Location
```

Migrasi dan jalankan server (perintah Django dijalankan dari `backend`):

```powershell
Push-Location backend
python manage.py check
python manage.py migrate
python manage.py runserver
Pop-Location
```

Buka `http://127.0.0.1:8000/`, lalu buat akun dari halaman registrasi. Untuk rebuild CSS otomatis saat mengubah template, jalankan `npm run watch` dari `frontend`.

## Perhitungan

- IPS semester dan IPK kumulatif menggunakan rata-rata berbobot SKS: `sum(bobot_nilai × SKS) / sum(SKS)` untuk mata kuliah yang nilainya telah diisi.
- Pemetaan default: A=4.0, AB=3.5, B=3.0, BC=2.5, C=2.0, D=1.0, E=0.0. Sesuaikan `GRADE_POINTS` di `backend/ascend/settings.py` dengan kebijakan kampus.
- Simulator IPK mengganti nilai mata kuliah terpilih hanya untuk perhitungan; hasil simulasi tidak disimpan. Target rata-rata bobot nilai dihitung dari SKS mata kuliah yang dipilih, memakai konfigurasi `GRADE_POINTS` yang sama.
- Progress tujuan adalah persentase milestone selesai. Tujuan tanpa milestone memiliki progress 0%.
- Satu level memerlukan 100 XP; level dihitung sebagai `floor(total_xp / 100) + 1`.
- Streak harian memakai tanggal berturut-turut; streak mingguan memakai minggu kalender Senin–Minggu. Persentase habit menggunakan 30 hari terakhir atau empat minggu terakhir.
- Kalender jadwal memuat jadwal dan tenggat tugas milik akun aktif; jadwal yang tumpang tindih ditolak saat validasi.
- Timer fokus menyimpan status sesi di MariaDB dan menggunakan token idempotensi agar refresh tidak membuat sesi ganda. Waktu tersisa dikalkulasi server saat jeda/lanjut/selesai.
- Weekly review menghitung penyelesaian tugas berdasarkan `Task.completed_at`; tugas lama yang tidak memiliki timestamp historis tidak diberi tanggal perkiraan.
- Quest berbasis tugas dan check-in otomatis memberi XP satu kali setelah targetnya terpenuhi; quest manual tetap perlu diselesaikan pengguna.

## Pengujian

Database user perlu memiliki hak membuat database tes (`test_ascend_db`). Jalankan dari folder `backend`:

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate
python manage.py test
```

Tes mencakup autentikasi, isolasi data, perhitungan GPA dan simulasi, konflik kalender, timer fokus, check-in/kalender habit, agregasi mingguan, progress milestone, serta XP quest yang idempoten.

## Struktur penting

```text
backend/       Django project dan app
frontend/      Django templates, Tailwind CSS, dan JavaScript
docs/          Dokumentasi ERD/UML dan deployment
.env           Konfigurasi lokal (tidak masuk Git)
```

Panduan deployment Linux/Nginx/Gunicorn tersedia di [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md). GitHub Actions menjalankan pemeriksaan, migrasi, build Tailwind, dan tes Django pada MariaDB.

## Docker Compose (opsional)

Salin `.env.example` menjadi `.env`, lalu isi secret Django dan dua password Docker khusus. Perintah ini memakai container MariaDB terpisah dari MariaDB XAMPP:

```powershell
docker compose up --build
```

Server development tersedia di `http://127.0.0.1:8000/`. Jangan gunakan konfigurasi Compose development sebagai deployment produksi.
