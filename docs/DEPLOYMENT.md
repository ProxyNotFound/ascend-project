# Deployment ASCEND di Linux

Panduan ini menyiapkan aplikasi di satu server Linux dengan MariaDB, Gunicorn, dan Nginx. Deployment produksi belum dilakukan oleh panduan ini.

## 1. Paket dan aplikasi

Pasang Python 3.13, Node.js 24, Nginx, MariaDB client, compiler, dan header library MySQL/MariaDB sesuai distribusi:

```bash
sudo apt update
sudo apt install -y python3.13 python3.13-venv python3.13-dev \
  build-essential pkg-config default-libmysqlclient-dev nginx mariadb-client
```

Clone repository ke `/srv/ascend`, lalu siapkan environment:

```bash
cd /srv/ascend
python3.13 -m venv .venv
. .venv/bin/activate
pip install -r backend/requirements.txt
cd frontend
npm ci
npm run build
cd ..
```

## 2. Database dan environment

Buat database dan akun khusus aplikasi; jangan gunakan akun root untuk deployment:

```sql
CREATE DATABASE ascend_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'ascend_app'@'localhost' IDENTIFIED BY 'GANTI_DENGAN_PASSWORD_KUAT';
GRANT ALL PRIVILEGES ON ascend_db.* TO 'ascend_app'@'localhost';
FLUSH PRIVILEGES;
```

Buat `/srv/ascend/.env` dengan izin baca terbatas (`chmod 600`). Isi secret hasil generator aman, bukan placeholder:

```dotenv
DJANGO_SECRET_KEY=secret-acak-panjang
DEBUG=False
DJANGO_ALLOWED_HOSTS=ascend.example.com
DJANGO_CSRF_TRUSTED_ORIGINS=https://ascend.example.com
DJANGO_SECURE_SSL_REDIRECT=True
DJANGO_HSTS_SECONDS=0

DB_NAME=ascend_db
DB_USER=ascend_app
DB_PASSWORD=password-database-kuat
DB_HOST=127.0.0.1
DB_PORT=3306
```

Aktifkan HSTS hanya sesudah HTTPS benar-benar berfungsi, mulai dari nilai rendah, lalu naikkan sesuai kebijakan operasional. Jangan commit `.env` atau kredensial.

Migrasikan database dan kumpulkan aset statis:

```bash
cd /srv/ascend/backend
/srv/ascend/.venv/bin/python manage.py check --deploy
/srv/ascend/.venv/bin/python manage.py migrate --noinput
/srv/ascend/.venv/bin/python manage.py collectstatic --noinput
```

Sesuaikan path Python di atas jika lokasi virtual environment berbeda.

## 3. Gunicorn dengan systemd

Buat `/etc/systemd/system/ascend.service`:

```ini
[Unit]
Description=ASCEND Django application
After=network.target mariadb.service

[Service]
User=www-data
Group=www-data
WorkingDirectory=/srv/ascend/backend
EnvironmentFile=/srv/ascend/.env
ExecStart=/srv/ascend/.venv/bin/gunicorn ascend.wsgi:application --bind 127.0.0.1:8000 --workers 3
Restart=on-failure
PrivateTmp=true

[Install]
WantedBy=multi-user.target
```

Pastikan akun service dapat membaca kode dan secret environment. Aktifkan service:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now ascend
sudo systemctl status ascend
```

## 4. Nginx dan HTTPS

Contoh server block (ubah domain dan path sesuai instalasi):

```nginx
server {
    listen 80;
    server_name ascend.example.com;

    location /static/ {
        alias /srv/ascend/backend/staticfiles/;
        expires 30d;
        add_header Cache-Control "public";
    }

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Uji konfigurasi dengan `sudo nginx -t`, reload Nginx, lalu pasang sertifikat TLS. Setelah HTTPS tervalidasi, aktifkan redirect dan pertimbangkan HSTS.

## Operasional

- Buat backup database berkala dan uji proses pemulihan.
- Terapkan `migrate` sebagai langkah rilis terencana, bukan bersamaan pada beberapa worker.
- Jalankan `manage.py check --deploy` dengan environment produksi dan tindak lanjuti peringatannya.
- Simpan secret di secret manager atau file environment dengan izin terbatas.
- Pantau log systemd, Nginx, dan MariaDB; deployment harus diuji di lingkungan staging terlebih dahulu.
