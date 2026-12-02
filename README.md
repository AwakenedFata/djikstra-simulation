# PyGraphDB — Mini Graph Database & Simulasi Algoritma Graf (Python)

Implementasi **Mini Graph Database** berbasis Python murni (hanya library standar bawaan Python, tanpa library eksternal) dilengkapi operasi CRUD, Query pola relasi, rekomendasi 2-hop, algoritma **BFS**, **DFS**, **Dijkstra**, program CLI sederhana, unit test, serta **UI Web Interaktif** yang siap dijalankan lokal maupun di-deploy ke **Vercel**.

## Cara Cepat Menjalankan Secara Lokal

- **UI Web Interaktif (Browser)**:
  ```powershell
  python ui_app.py
  ```
- **Program Terminal (Demo Otomatis)**:
  ```powershell
  python main.py --demo
  ```
- **Program Terminal (Menu Interaktif)**:
  ```powershell
  python main.py
  ```
- **Uji Kebenaran Algoritma (Unit Test)**:
  ```powershell
  python -m unittest test_graph_db.py -v
  ```

## Deploy ke Vercel

Project ini sudah disiapkan untuk deploy langsung di Vercel (tanpa perlu konfigurasi framework tambahan):
- `public/` otomatis disajikan oleh Edge CDN Vercel sebagai halaman web statis (`/`).
- `api/index.py` menangani seluruh endpoint `/api/*` sebagai Python Serverless Function (`BaseHTTPRequestHandler`) melalui routing di `vercel.json`.
- Setiap perubahan graf (tambah/hapus node, edit edge, pindah preset) dikirim bersama state graf sehingga simulasi tetap konsisten di lingkungan serverless.

Langkah deploy di Vercel:
1. Import repository GitHub ini di dashboard Vercel.
2. Biarkan **Framework Preset** pada `Other`, **Root Directory** pada `./`, lalu klik **Deploy**.

Baca [PENJELASAN.md](PENJELASAN.md) untuk penjelasan lengkap konsep, alur algoritma, tracing contoh, dan panduan presentasi.
