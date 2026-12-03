# Simulasi Algoritma Dijkstra (Python + Web Interaktif)

Program pembelajaran interaktif untuk memahami cara kerja **Algoritma Dijkstra** dalam mencari jalur terpendek pada peta graf, tersedia dalam versi **Terminal (CLI)** dan **Antarmuka Web Interaktif** yang siap dijalankan di komputer lokal maupun di-deploy ke **Vercel**.

## Fitur Utama

- **Fokus Penuh pada Algoritma Dijkstra**: Menampilkan proses perhitungan jarak terpendek langkah demi langkah beserta penjelasan berbahasa Indonesia yang mudah dipahami.
- **Visualisasi Peta Interaktif**:
  - Menampilkan perubahan jarak sementara langsung pada setiap titik (`∞` → nilai terbaru).
  - Tabel catatan jarak otomatis (*Titik*, *Jarak*, *Lewat*, *Status*).
  - Daftar **Kandidat Terdekat Berikutnya** yang selalu dipilih Dijkstra.
  - Dua contoh siap pakai: **Latihan Dasar (5 Titik)** dan **Peta Rute Kota**.
  - Tab **Ubah Peta** untuk menggeser titik, menambah titik/jalur baru, serta mengubah jarak jalur secara langsung.

## Cara Menjalankan Secara Lokal

> Program ini hanya memakai library standar bawaan Python, sehingga tidak memerlukan `pip install` tambahan.

- **Antarmuka Web Interaktif**:
  ```powershell
  python ui_app.py
  ```
  *(Jika perintah `python` di Windows mengarah ke path environment yang tidak aktif, jalankan dengan path Python utama, misalnya `D:\python.exe ui_app.py`.)*
- **Demo Otomatis di Terminal**:
  ```powershell
  python main.py --demo
  ```
- **Menu Interaktif di Terminal**:
  ```powershell
  python main.py
  ```
- **Uji Kebenaran Algoritma**:
  ```powershell
  python -m unittest test_graph_db.py -v
  ```

## Deploy di Vercel

1. Import repository GitHub ini di dashboard Vercel.
2. Biarkan **Framework Preset** pada `Other` dan **Root Directory** pada `./`, lalu klik **Deploy**.
3. Folder `public/` otomatis disajikan sebagai tampilan web dan `api/index.py` menangani perhitungan Python melalui `vercel.json`.

Baca [PENJELASAN.md](PENJELASAN.md) untuk memahami konsep Dijkstra, contoh hitungan lengkap, serta panduan demonstrasi presentasi.
