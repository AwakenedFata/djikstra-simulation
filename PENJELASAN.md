# Penjelasan Lengkap Program Mini Graph Database & Algoritma Graf (Python)

Dokumen ini disusun sebagai panduan lengkap dengan bahasa yang sederhana agar mudah dipahami saat mempelajari kode, mengecek hasil program, maupun saat melakukan **presentasi kelompok**.

---

## 1. Tujuan & Gambaran Umum Program

Program ini adalah implementasi **Mini Graph Database** menggunakan **Python murni** (hanya memakai library bawaan Python, tanpa perlu instalasi tambahan). Program menggabungkan dua hal utama:

1. **Konsep Graph Database (Property Graph)**:
   - Menyimpan data dalam bentuk **Simpul (Node)** yang memiliki `label` dan `properties`.
   - Menyimpan hubungan antar data sebagai **Sisi (Edge)** yang memiliki tipe relasi (`relation`) dan bobot (`weight`).
   - Mendukung operasi **CRUD** (Tambah, Lihat, Ubah, Hapus), **Query Pola Relasi** ala Cypher, **Rekomendasi Koneksi 2-Hop**, serta simpan/muat ke **JSON**.
2. **Algoritma Penelusuran & Pencarian Jalur Graf**:
   - **BFS (Breadth-First Search)** — mencari jalur dengan jumlah transit/langkah paling sedikit.
   - **DFS (Depth-First Search)** — menelusuri satu cabang sampai ke ujung terdalam sebelum mundur.
   - **Dijkstra** — mencari jalur paling optimal berdasarkan total bobot (jarak/waktu/biaya) terkecil.

Program tersedia dalam **dua versi antarmuka** yang menggunakan mesin logika yang sama (`graph_db.py`):
- **Versi Terminal (CLI)** melalui `main.py` — ringkas, cepat, dan mudah dibaca hasilnya.
- **Versi UI Web Interaktif** melalui `ui_app.py` — menampilkan graf secara visual, bisa digeser-geser, menjalankan animasi simulasi algoritma langkah demi langkah, membandingkan ketiga algoritma secara langsung, serta menjalankan query graf secara interaktif.

---

## 2. Apa Itu Graph dan Graph Database? (Analogi Sederhana)

Bayangkan sebuah **peta transportasi** atau **jejaring pertemanan**:
- **Node (Simpul)** adalah **objek atau entitasnya**. Contoh: *Stasiun Gambir*, *Kampus UI*, atau mahasiswa bernama *Andi*.
- **Edge (Sisi / Relasi)** adalah **garis penghubung antar objek**. Contoh: *JALUR_KERETA (bobot 6 km)* atau *BERTEMAN*.
- **Label** adalah **kategori node**. Contoh: `Stasiun`, `Kampus`, `Mahasiswa`, `Komunitas`.
- **Properties** adalah **informasi tambahan** pada node/edge dalam bentuk pasangan kunci-nilai. Contoh: `{"nama": "Stasiun Gambir", "kota": "Jakarta Pusat"}`.

### Mengapa Memakai Graph Database?
Pada database relasional biasa (SQL), jika kita ingin mencari *"teman dari teman yang belum berteman dengan Andi"* atau *"rute tercepat dari Gambir ke UI"*, kita harus melakukan operasi `JOIN` tabel berulang kali. Semakin banyak lompatan (*hop*), query SQL semakin lambat dan rumit.

Di **Graph Database**, setiap simpul menyimpan langsung daftar relasi keluarnya menggunakan struktur data **Adjacency List**:

```python
self.adjacency["gambir"] = [
    Edge(source="gambir", target="tanah_abang", relation="JALUR_KERETA", weight=5),
    Edge(source="gambir", target="manggarai",   relation="JALUR_KERETA", weight=6),
    Edge(source="gambir", target="senen",       relation="JALUR_BUS",    weight=16),
]
```

Artinya, untuk tahu dari Gambir bisa pergi ke mana saja, program cukup melihat daftar milik `"gambir"` tanpa memindai seluruh isi database. Kebutuhan memori struktur ini adalah $O(V + E)$, dengan $V$ adalah jumlah simpul dan $E$ adalah jumlah sisi.

---

## 3. Struktur File Proyek

| File | Fungsi |
| :--- | :--- |
| `graph_db.py` | Inti program: kelas `Node`, `Edge`, dan `GraphDatabase` (CRUD, Query, Rekomendasi 2-Hop, BFS, DFS, Dijkstra, simpan/muat JSON). |
| `sample_data.py` | Menyediakan 2 dataset siap pakai: **Jaringan Transportasi Kota** dan **Jejaring Sosial Mahasiswa**. |
| `main.py` | Program versi Terminal (CLI) dengan mode demo otomatis (`--demo`) dan menu interaktif. |
| `api_core.py` | Pengolah request JSON `/api/*` yang dipakai bersama oleh server lokal maupun serverless Vercel. |
| `ui_app.py` | Server web lokal Python (`http.server`) untuk menjalankan UI interaktif di komputer sendiri. |
| `api/index.py` | Entrypoint serverless Python untuk deploy gratis di **Vercel** (`BaseHTTPRequestHandler`). |
| `vercel.json` | Konfigurasi routing `/api/*` ke `api/index.py` dan optimasi file fungsi serverless di Vercel. |
| `public/` | Berisi `index.html`, `styles.css`, dan `app.js` untuk tampilan visualisasi & simulasi interaktif. |
| `test_graph_db.py` | Pengujian otomatis (11 unit test) untuk memastikan seluruh algoritma, query, dan API berjalan benar. |
| `PENJELASAN.md` | Dokumen panduan dan penjelasan lengkap (file ini). |

---

## 4. Penjelasan Sederhana Algoritma & Tracing Nyata

Pada dataset **Jaringan Transportasi Kota**, kita menguji pencarian rute dari **`gambir` (Stasiun Gambir)** menuju **`kampus_ui` (Kampus UI)**. Menariknya, ketiga algoritma memilih jalur yang **berbeda** sesuai sifat matematisnya masing-masing.

### A. BFS (Breadth-First Search) — Transit Paling Sedikit
- **Analogi**: Seperti **riak air** saat batu dijatuhkan ke kolam. Air menyebar merata ke semua titik berjarak 1 langkah terlebih dahulu, baru ke titik berjarak 2 langkah, dan seterusnya.
- **Struktur Data**: **Queue (Antrean / FIFO — First In, First Out)** menggunakan `collections.deque`. Simpul yang pertama masuk antrean akan diperiksa lebih dulu.
- **Cara Kerja Singkat**:
  1. Masukkan simpul awal (`gambir`) ke dalam Queue dan tandai `visited`.
  2. Selama Queue belum kosong, ambil simpul paling depan.
  3. Jika itu adalah tujuan, hentikan pencarian dan susun ulang jalur dari `parent`.
  4. Jika belum, masukkan semua tetangganya yang **belum pernah dikunjungi** ke belakang Queue.
- **Tracing dari `gambir` ke `kampus_ui`**:
  - **Langkah 0 (Asal)**: `gambir`
  - **Lapisan 1 (1 lompatan dari Gambir)**: `tanah_abang`, `manggarai`, `senen`
  - **Lapisan 2 (2 lompatan)**:
    - Dari `tanah_abang` masuk `blok_m`
    - Dari `manggarai` masuk `halim`, `depok`
    - Dari `senen` ditemukan `kampus_ui`!
- **Hasil Akhir BFS**:
  - **Jalur**: `gambir -> senen -> kampus_ui`
  - **Jumlah langkah**: **2 lompatan** (paling sedikit transit)
  - **Total bobot jarak**: `16 + 16 = 32 km`
- **Catatan Penting**: BFS **mengabaikan bobot** pada sisi. Karena itu, meskipun jalur lewat Senen lebih jauh (32 km), BFS tetap memilihnya karena hanya butuh 2 kali pindah jalur.

---

### B. DFS (Depth-First Search) — Menelusuri Sampai Ujung Cabang
- **Analogi**: Seperti menyusuri **labirin**. Setiap menemukan persimpangan, kita langsung masuk ke lorong pertama dan terus berjalan maju sampai ujung. Jika mentok dan belum ketemu pintu keluar, barulah kita mundur (*backtrack*) ke persimpangan terakhir untuk mencoba cabang lain.
- **Struktur Data**: **Stack / Rekursi (LIFO — Last In, First Out)** dan himpunan `visited` agar tidak berputar-putar di jalur yang membentuk siklus (*cycle*).
- **Cara Kerja Singkat**:
  1. Kunjungi simpul saat ini dan tandai `visited`.
  2. Jika sudah sampai tujuan, hentikan penelusuran.
  3. Ambil tetangga pertama yang belum dikunjungi, lalu langsung masuk ke tetangga tersebut secara rekursif.
  4. Jika semua tetangga sudah dikunjungi, mundur (*backtrack*) ke simpul sebelumnya.
- **Tracing dari `gambir` ke `kampus_ui`**:
  - `gambir` melihat tetangga pertamanya yaitu `tanah_abang` -> masuk ke `tanah_abang`.
  - `tanah_abang` melewati `gambir` (sudah dikunjungi), lalu masuk ke `manggarai`.
  - `manggarai` masuk ke `blok_m`.
  - `blok_m` melewati `tanah_abang` & `manggarai`, lalu masuk ke `depok`.
  - `depok` melihat `kampus_ui` -> **Tujuan ditemukan!**
- **Hasil Akhir DFS**:
  - **Jalur**: `gambir -> tanah_abang -> manggarai -> blok_m -> depok -> kampus_ui`
  - **Jumlah langkah**: **5 lompatan**
  - **Total bobot jarak**: `5 + 7 + 8 + 13 + 5 = 38 km`
- **Catatan Penting**: DFS **tidak menjamin** jalur terpendek maupun jumlah langkah terdikit. Keunggulannya adalah sangat hemat memori untuk mengecek keterhubungan (*reachability*) dan menjelajahi seluruh cabang graf.

---

### C. Algoritma Dijkstra — Total Bobot (Jarak) Paling Kecil
- **Analogi**: Seperti **aplikasi navigasi GPS** yang mencari rute dengan total kilometer paling pendek atau waktu tempuh paling cepat, meskipun harus melewati lebih banyak persimpangan.
- **Struktur Data**: **Min-Priority Queue (`heapq`)** dan tabel `distances` (menyimpan jarak terbaik sementara ke setiap simpul).
- **Syarat Wajib**: Semua bobot sisi harus bernilai **non-negatif ($\ge 0$)**. Di dalam `graph_db.py`, program langsung mengecek dan menolak bobot negatif dengan error yang jelas.
- **Konsep Inti — Relaksasi (*Relaxation*)**:
  Jika jarak baru melalui simpul saat ini lebih kecil daripada jarak yang tercatat sebelumnya (`jarak_sekarang + bobot_sisi < jarak_lama`), maka perbarui jaraknya.
- **Tracing dari `gambir` ke `kampus_ui`**:
  1. **Awal**: `gambir = 0`, semua simpul lain = `∞`.
  2. **Kunci `gambir (0)`**:
     - `tanah_abang` diperbarui jadi `0 + 5 = 5`
     - `manggarai` diperbarui jadi `0 + 6 = 6`
     - `senen` diperbarui jadi `0 + 16 = 16`
  3. **Kunci yang terkecil berikutnya: `tanah_abang (5)`**:
     - Cek `manggarai`: `5 + 7 = 12` (tidak lebih kecil dari `6`, abaikan)
     - `blok_m` diperbarui jadi `5 + 9 = 14`
  4. **Kunci yang terkecil berikutnya: `manggarai (6)`**:
     - Cek `blok_m`: `6 + 8 = 14` (sama dengan `14`, tidak berubah)
     - `depok` diperbarui jadi `6 + 8 = 14`
     - `halim` diperbarui jadi `6 + 12 = 18`
  5. **Kunci `blok_m (14)`**:
     - Cek `depok`: `14 + 13 = 27` (lebih besar dari `14`, abaikan)
  6. **Kunci `depok (14)`**:
     - `kampus_ui` diperbarui jadi `14 + 5 = 19`!
  7. **Kunci `senen (16)` dan `halim (18)`**:
     - Lewat `senen`: `16 + 16 = 32` (> `19`, abaikan)
     - Lewat `halim`: `18 + 14 = 32` (> `19`, abaikan)
  8. **Kunci `kampus_ui (19)`**: Tujuan terkunci dengan bobot minimum, proses selesai!
- **Hasil Akhir Dijkstra**:
  - **Jalur**: `gambir -> manggarai -> depok -> kampus_ui`
  - **Jumlah langkah**: **3 lompatan**
  - **Total bobot jarak**: **`19 km`** (paling pendek!)

---

### Perbandingan Singkat Ketiga Algoritma

| Aspek | BFS | DFS | Dijkstra |
| :--- | :--- | :--- | :--- |
| **Struktur Data** | Queue (FIFO) | Stack / Rekursi (LIFO) | Priority Queue (`heapq`) |
| **Memperhitungkan Bobot?** | Tidak | Tidak | Ya (wajib bobot $\ge 0$) |
| **Jaminan Optimalitas** | Jumlah langkah/transit paling sedikit | Tidak menjamin jalur terpendek | Total bobot paling kecil |
| **Hasil Kasus `gambir -> kampus_ui`** | 2 langkah (32 km) | 5 langkah (38 km) | 3 langkah (**19 km**) |

---

## 5. Fitur Query Graph Database & Rekomendasi 2-Hop

Selain penelusuran jalur, `GraphDatabase` di `graph_db.py` menyediakan tiga jenis query khas Graph Database:

1. **`find_nodes(label, **prop_filters)`**
   Mencari seluruh simpul berdasarkan label dan/atau isi propertinya.
   Contoh: `db.find_nodes(label="Stasiun")` akan mengembalikan Gambir, Tanah Abang, Manggarai, dan Depok.

2. **`match_pattern(source_label, relation, target_label)`**
   Mencari pasangan simpul yang cocok dengan pola relasi tertentu (mirip perintah `MATCH (a)-[r]->(b)` pada bahasa query Neo4j Cypher).
   Contoh pada dataset *Jejaring Mahasiswa*: `db.match_pattern(source_label="Mahasiswa", relation="MENGIKUTI", target_label="Komunitas")` menampilkan siapa saja mahasiswa yang mengikuti suatu komunitas.

3. **`recommend_connections(node_id, relation)` — Rekomendasi 2-Hop**
   Cara kerja sistem rekomendasi teman pada media sosial:
   - Langkah 1: Cari siapa saja teman langsung dari `andi` (hasil: `budi` dan `citra`).
   - Langkah 2: Cari teman dari `budi` dan `citra` yang **bukan** `andi` dan **belum** berteman langsung dengan `andi`.
   - Hasil pada dataset *Jejaring Mahasiswa*: **`dewi`** mendapat skor tertinggi (**2 teman bersama**, lewat `budi` dan `citra`), diikuti `eka` (lewat `citra`) dan `fajar` (lewat `budi`).

---

## 6. Cara Menjalankan Program

Buka terminal (PowerShell / CMD) di dalam folder `D:\Semester 5\graph-database`.

> **Catatan**: Gunakan perintah `python` (atau path interpreter Python di komputer Anda, misalnya `D:\python.exe` jika `python` default mengarah ke virtual environment lain).

### 1. Menjalankan Demo Cepat (Terminal)
Langsung menampilkan seluruh isi graf, hasil query, perbandingan BFS/DFS/Dijkstra, dan rekomendasi 2-hop:
```powershell
python main.py --demo
```

### 2. Menjalankan Mode Menu Interaktif (Terminal)
Untuk mencoba satu per satu menu secara interaktif di terminal:
```powershell
python main.py
```

### 3. Menjalankan UI Simulasi Web Interaktif (Direkomendasikan untuk Presentasi)
Menjalankan server lokal Python dan membuka tampilan visual di browser secara otomatis:
```powershell
python ui_app.py
```
Jika port default `8765` sedang dipakai, Anda bisa menentukan port lain, misalnya:
```powershell
python ui_app.py --port 8800
```

### 4. Menjalankan Pengujian Kebenaran Algoritma (Unit Test)
Memverifikasi seluruh 11 skenario pengujian (BFS, DFS, Dijkstra, penanganan siklus, bobot negatif, simpul terputus, CRUD, Query, simpan/muat JSON, serta API stateless Vercel):
```powershell
python -m unittest test_graph_db.py -v
```

---

## 7. Panduan Singkat Presentasi Kelompok (3–5 Menit)

Agar presentasi berjalan lancar dan langsung menjawab dua aspek penilaian (*kebenaran algoritma* dan *kreativitas*):

1. **Mulai dari Konsep (30 detik)**: Jelaskan singkat bahwa program membangun **Mini Graph Database** dari nol dengan Python (menggunakan struktur *Property Graph* dan *Adjacency List*), bukan sekadar memanggil library jadi.
2. **Demo UI Web Interaktif (2 menit)**:
   - Jalankan `python ui_app.py`.
   - Pada dataset **Rute Kota & Kampus**, klik **Bandingkan 3 Algoritma** dari `Stasiun Gambir` ke `Kampus UI`. Tunjukkan bahwa **BFS** memilih 2 transit (32 km), **DFS** menelusuri cabang terdalam (5 langkah, 38 km), dan **Dijkstra** menemukan rute optimal **19 km**.
   - Putar simulasi **Dijkstra** langkah demi langkah menggunakan tombol **▶** / **Next Step** sambil menunjuk bagaimana **Tabel Jarak Minimum** melakukan *relaksasi* bobot secara nyata.
3. **Demo Query Graph Database (1 menit)**:
   - Beralih ke dataset **Jejaring Mahasiswa** lewat tombol di header atas.
   - Buka tab **Query DB** -> pilih **Rekomendasi 2-Hop** untuk `Andi` dengan relasi `BERTEMAN` -> tunjukkan bagaimana graf menyorot `Dewi` sebagai rekomendasi utama karena terhubung lewat `Budi` dan `Citra`.
4. **Bukti Kebenaran Kode & Test (30 detik)**:
   - Jalankan `python -m unittest test_graph_db.py -v` di terminal untuk membuktikan seluruh algoritma lolos uji termasuk kasus batas (*edge cases*) seperti siklus, node tak terjangkau, dan penolakan bobot negatif.
