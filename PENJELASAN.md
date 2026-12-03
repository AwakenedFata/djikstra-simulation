# Penjelasan Lengkap Program Simulasi Algoritma Dijkstra

Dokumen ini disusun sebagai panduan lengkap untuk memahami **konsep Algoritma Dijkstra**, **cara membaca tampilan simulasi web**, **alur kerja kode Python**, hingga **naskah demonstrasi presentasi kelompok** dengan bahasa yang baku, sederhana, dan mudah diikuti.

---

## 1. Gambaran Singkat Program

Program ini dibuat menggunakan **Python murni** (hanya memakai bawaan standar Python, tanpa perlu memasang library tambahan) untuk menggambarkan cara kerja **Algoritma Dijkstra** dalam mencari rute terpendek antar lokasi.

Tersedia dua cara penggunaan yang memakai mesin perhitungan yang sama:
1. **Tampilan Web Interaktif** (`ui_app.py` untuk lokal & `api/index.py` + `public/` untuk Vercel): menampilkan peta graf secara visual lengkap dengan animasi langkah demi langkah, angka jarak sementara di tiap titik, tabel perubahan rute, serta editor peta langsung.
2. **Tampilan Terminal / CLI** (`main.py`): menampilkan daftar titik, daftar jalur, proses langkah demi langkah, dan hasil rute terbaik secara ringkas di terminal.

---

## 2. Apa Itu Peta Graf dan Algoritma Dijkstra?

Bayangkan sebuah peta perjalanan seperti Google Maps:
- **Titik** adalah persimpangan atau lokasi (misalnya *Titik A*, *Stasiun Gambir*, *Kampus UI*).
- **Jalur** adalah jalan yang menghubungkan dua titik beserta panjang **jaraknya** (misalnya `6 km` atau bobot `4`).

**Algoritma Dijkstra** adalah metode langkah demi langkah yang digunakan komputer untuk menemukan **jalur dengan total jarak (atau biaya) paling kecil** dari satu **Titik Awal** menuju **Titik Tujuan**.

Mengapa tidak langsung memilih jalan yang jumlah persimpangannya paling sedikit? Karena jalan yang melewati lebih sedikit titik belum tentu memiliki total jarak paling pendek. Dijkstra memastikan hasil akhir benar-benar **paling hemat secara total jarak**.

---

## 3. Tiga Aturan Utama Cara Kerja Dijkstra

Seluruh cara kerja Algoritma Dijkstra berputar pada tiga aturan sederhana yang diulang terus-menerus:

1. **Persiapan Awal**
   - Jarak ke **Titik Awal** ditetapkan **`0`** (karena perjalanan dimulai dari sana).
   - Semua titik lainnya masih belum diketahui rutenya, sehingga jaraknya ditulis **Tak Terhingga (`∞`)**.

2. **Pilih Titik Terdekat dari Daftar Kandidat, lalu Kunci**
   - Dari seluruh titik yang belum dikunci, ambil satu titik dengan **total jarak sementara paling kecil**.
   - Tandai titik tersebut **Selesai (Final)**. Artinya, jarak terpendek ke titik ini sudah pasti optimal dan tidak akan diubah lagi (selama semua jarak jalur bernilai nol atau positif).

3. **Periksa Semua Jalan Keluarnya dan Perbarui Catatan**
   - Untuk setiap tetangga yang belum selesai, hitung:
     `Jarak Baru = Jarak Titik Saat Ini + Panjang Jalur`.
   - Jika **Jarak Baru lebih kecil** daripada jarak yang tercatat sebelumnya, **perbarui jarak terbaiknya** dan catat bahwa rute tersebut datang **lewat** titik saat ini.
   - Jika tidak lebih kecil, **abaikan** dan pertahankan catatan yang sudah ada.

Ulangi langkah ke-2 dan ke-3 sampai **Titik Tujuan** berstatus **Selesai**, lalu susun rutenya dari kolom **Lewat**.

---

## 4. Contoh Penelusuran Nyata: Latihan Dasar (Titik A ke E)

Pada peta **Latihan Dasar (5 Titik)**, jalur dua arah antar titik memiliki jarak berikut:
- `A ↔ B = 4`
- `A ↔ C = 2`
- `C ↔ B = 1`
- `B ↔ D = 5`
- `C ↔ D = 8`
- `C ↔ E = 10`
- `D ↔ E = 2`

Sekilas, jalur `A → C → E` tampak praktis karena hanya melewati 2 jalan (`2 + 10 = 12`). Berikut cara Dijkstra menemukan jalur yang jauh lebih pendek:

| Langkah | Titik yang Dikunci | Perubahan Catatan Jarak | Penjelasan Sederhana |
| :--- | :--- | :--- | :--- |
| **1. Awal** | — | `A = 0`, lainnya `∞` | Berdiri di Titik A dengan jarak `0`. |
| **2. Dari A** | **Titik A (0)** | `B = 4` (lewat A), `C = 2` (lewat A) | Dari A ada jalur langsung ke B (`4`) dan ke C (`2`). |
| **3. Dari C** | **Titik C (2)** | **`B` berubah `4 → 3` (lewat C)**, `D = 10` (lewat C), `E = 12` (lewat C) | C dipilih karena `2 < 4`. Lewat C ke B hanya `2 + 1 = 3`, mengalahkan jalur langsung `4`! |
| **4. Dari B** | **Titik B (3)** | **`D` berubah `10 → 8` (lewat B)** | B dipilih karena `3` terkecil di antara `{B:3, D:10, E:12}`. Lewat B ke D hanya `3 + 5 = 8`. |
| **5. Dari D** | **Titik D (8)** | **`E` berubah `12 → 10` (lewat D)** | D dipilih (`8 < 12`). Lewat D ke E hanya `8 + 2 = 10`, lebih pendek dari `12` lewat C! |
| **6. Selesai** | **Titik E (10)** | Tujuan tercapai | Titik E dikunci dengan total jarak optimal **`10`**. |

### Cara Menyusun Rute dari Tabel
Baca mundur kolom **Lewat** mulai dari titik tujuan:
`Titik E` (lewat `D`) → `Titik D` (lewat `B`) → `Titik B` (lewat `C`) → `Titik C` (lewat `A`).
Hasil akhir rute terbaik: **`Titik A → Titik C → Titik B → Titik D → Titik E`** dengan total jarak **`10`**.

---

## 5. Contoh Peta Rute Kota (Stasiun Gambir ke Kampus UI)

Pada contoh kedua (**Peta Rute Kota**, 8 lokasi dengan satuan `km`):
- Jalur lewat **Terminal Senen** hanya melewati 2 ruas jalan (`Stasiun Gambir → Terminal Senen → Kampus UI`), tetapi jaraknya **`32 km`** (`16 + 16`).
- Dijkstra memilih jalur lewat **Stasiun Manggarai** dan **Stasiun Depok** (`Stasiun Gambir → Stasiun Manggarai → Stasiun Depok → Kampus UI`). Meski melewati 3 ruas jalan, total jaraknya hanya **`19 km`** (`6 + 8 + 5`).

Kasus ini menegaskan prinsip utama Dijkstra: **rute dengan langkah paling sedikit belum tentu rute dengan total jarak paling pendek.**

---

## 6. Cara Membaca Tampilan Web Interaktif

Antarmuka web dibagi menjadi dua bagian utama agar nyaman dijelaskan dari proyektor maupun layar laptop:

### A. Peta Visual & Pemutar Langkah (Sebelah Kiri)
- **Badge Angka di Pojok Kanan Atas Titik**: menunjukkan jarak terpendek sementara saat itu (`∞`, `4`, `3`, dan seterusnya). Badge berubah hijau terang saat baru diperbarui dan berubah biru toska saat titik sudah terkunci **Selesai**.
- **Label `ASAL` & `TUJUAN`**: menandai titik keberangkatan (hijau) dan titik tujuan (merah).
- **Arti Warna Garis saat Simulasi Berjalan**:
  - **Biru tegas dengan panah**: jalur ini menghasilkan jarak baru yang lebih pendek, sehingga catatan jarak diperbarui.
  - **Kuning putus-putus**: jalur diperiksa, tetapi dilewati karena total jaraknya tidak lebih pendek dari catatan yang sudah ada.
  - **Hijau menyala**: rangkaian jalur terpendek final setelah simulasi selesai.
- **Pemutar Langkah di Bawah Peta**: gunakan **`|◀`**, **`◀ Mundur`**, **`▶ Putar / ⏸ Jeda`**, **`Lanjut ▶`**, dan **`Hasil ▶|`** untuk mengendalikan jalannya simulasi sesuai ritme penjelasan Anda.

### B. Panel Penjelasan & Pengelolaan Peta (Sebelah Kanan)
- **Tab `Simulasi & Tabel`**:
  - **Pilih Perjalanan**: tentukan titik asal dan tujuan, lalu klik **Mulai Simulasi** (jalan otomatis langkah demi langkah) atau **Langsung ke Hasil**.
  - **Kandidat Terdekat Berikutnya**: daftar titik yang sudah ditemukan dan sedang menunggu giliran diperiksa. Titik paling kiri bertanda **`· terdekat`** adalah yang pasti dipilih Dijkstra berikutnya.
  - **Catatan Jarak Sementara**: tabel berisi 4 kolom (**Titik**, **Jarak**, **Lewat**, **Status**) yang ikut berubah pada setiap langkah.
  - **Hasil Rute Terpendek**: merangkum total jarak, jumlah jalur dilewati, jumlah titik yang diperiksa, dan urutan rute terbaik.
- **Tab `Ubah Peta`**:
  - Klik titik mana saja pada peta untuk menjadikannya **Asal**, **Tujuan**, atau **Hapus Titik**.
  - Klik garis jalur mana saja untuk **mengubah jaraknya** secara langsung atau **menghapus jalur**.
  - Tersedia form ringkas untuk menambah titik baru (cukup ketik namanya) dan menambah jalur baru (satu arah atau dua arah).

---

## 7. Alur Kerja Program Python (Penjelasan Singkat untuk Presentasi)

Jika dosen menanyakan bagaimana kode Python di `graph_db.py` bekerja, alurnya terbagi menjadi tiga bagian sederhana:

1. **Penyimpanan Peta (`Node`, `Edge`, `GraphDatabase`)**:
   - Setiap lokasi disimpan sebagai `Node` (punya `id`, nama di `properties`, dan koordinat gambar `x, y`).
   - Setiap jalan disimpan sebagai `Edge` (punya titik awal `source`, titik tujuan `target`, dan jarak `weight`).
   - Di dalam `GraphDatabase`, daftar jalan keluar setiap titik disimpan dalam `self.adjacency[kode_titik]` agar komputer bisa langsung melihat semua tetangga sebuah titik tanpa memeriksa seluruh peta.

2. **Perhitungan Rute (`dijkstra()` di `graph_db.py`)**:
   - Menyiapkan `distances` (awal `0` untuk titik awal, tak terhingga untuk lainnya), `previous` (untuk melacak kolom **Lewat**), `settled` (himpunan titik yang sudah dikunci **Selesai**), dan antrean prioritas `pq` (`heapq`) yang selalu mengeluarkan titik berjarak terkecil lebih dulu.
   - Setiap kali terjadi pemilihan titik atau pembaruan jarak (`candidate_dist < distances[nxt]`), fungsi `_record(...)` mencatat keadaan `distances`, `parents`, `candidates`, `settled`, dan kalimat penjelasannya ke daftar `steps`.
   - Daftar `steps` inilah yang diputar ulang di tampilan web maupun dicetak di terminal.

3. **Penjagaan Keamanan Perhitungan**:
   - **Jalur berputar (siklus)**: tidak akan membuat program macet berputar terus karena setiap titik yang sudah masuk `settled` tidak pernah diperiksa ulang.
   - **Jarak negatif**: ditolak sejak awal di `add_edge()`, `update_edge_weight()`, dan `dijkstra()` karena asumsi Dijkstra (*titik yang dikunci sudah optimal*) hanya berlaku jika seluruh jarak `>= 0`.
   - **Titik terputus**: jika antrean kandidat habis sebelum titik tujuan tercapai, program mengembalikan status `found = False` dengan pesan bahwa tidak ada jalur yang menghubungkan keduanya.

---

## 8. Susunan File Proyek

| File | Kegunaan |
| :--- | :--- |
| `graph_db.py` | Logika inti penyimpanan titik/jalur dan perhitungan Algoritma Dijkstra langkah demi langkah. |
| `sample_data.py` | Dua contoh peta siap pakai (*Latihan Dasar 5 Titik* dan *Peta Rute Kota*). |
| `main.py` | Program versi terminal (demo otomatis dan menu interaktif). |
| `ui_app.py` | Menjalankan antarmuka web interaktif secara lokal di komputer. |
| `public/` | Berkas tampilan web (`index.html`, `styles.css`, `app.js`). |
| `api_core.py` & `api/index.py` | Penghubung logika Python untuk server lokal maupun hosting serverless di Vercel. |
| `vercel.json` | Pengaturan routing `/api/*` agar proyek dapat langsung di-deploy di Vercel. |
| `test_graph_db.py` | Pengujian otomatis (9 skenario) untuk membuktikan kebenaran perhitungan algoritma dan API. |

---

## 9. Cara Menjalankan Program

Buka terminal di folder proyek (`D:\Semester 5\graph-database`):

- **Membuka Simulasi Web Interaktif di Browser**:
  ```powershell
  python ui_app.py
  ```
  *(Pada komputer ini, jika perintah `python` mengarah ke environment lain yang bermasalah, gunakan `D:\python.exe ui_app.py`.)*
- **Menjalankan Demo Ringkas di Terminal**:
  ```powershell
  python main.py --demo
  ```
- **Menjalankan Menu Interaktif di Terminal**:
  ```powershell
  python main.py
  ```
- **Menjalankan Pengujian Kebenaran Algoritma (Unit Test)**:
  ```powershell
  python -m unittest test_graph_db.py -v
  ```

---

## 10. Panduan Demonstrasi & Tanya-Jawab Singkat (3 Menit)

### Urutan Demo yang Efektif
1. **Buka `Latihan Dasar (5 Titik)`**: Klik **Mulai Simulasi** (atau gunakan **Lanjut ▶** satu per satu). Arahkan perhatian ke **Langkah 6** saat `Titik C (2)` membuat jarak `Titik B` membaik dari `4` menjadi `3`.
2. **Tunjukkan Kolom `Lewat` pada Tabel**: Saat `Titik E (10)` selesai, tunjukkan cara komputer membaca mundur `E ← D ← B ← C ← A` menjadi rute `A → C → B → D → E`.
3. **Pindah ke `Peta Rute Kota`**: Klik **Langsung ke Hasil** untuk menunjukkan jalur 3 ruas (`Gambir → Manggarai → Depok → Kampus UI = 19 km`) mengalahkan jalur 2 ruas lewat Senen (`32 km`).
4. **Demo Ubah Jarak Langsung**: Masuk ke tab **Ubah Peta**, klik garis antara `Stasiun Gambir` dan `Terminal Senen`, ubah jaraknya menjadi lebih kecil (misalnya `1 km`), lalu jalankan ulang simulasi untuk menunjukkan rute otomatis berpindah lewat Senen.

### Pertanyaan yang Sering Muncul Saat Presentasi
- **Mengapa Dijkstra memilih `A → C → B` padahal `A` terhubung langsung ke `B`?**
  Karena jalur langsung `A → B` panjangnya `4`, sedangkan memutar lewat `C` (`A → C → B`) totalnya hanya `2 + 1 = 3`. Dijkstra selalu membandingkan total jarak dan memilih yang paling kecil.
- **Apakah titik yang sudah berstatus `Selesai` bisa diperbarui lagi jaraknya?**
  Tidak. Karena semua jarak bernilai nol atau positif, titik dengan jarak terkecil yang dipilih saat itu pasti tidak mungkin dilewati oleh jalur lain yang totalnya lebih pendek.
- **Bagaimana jika ada jarak bernilai negatif?**
  Program menolak input jarak negatif karena asumsi di atas menjadi tidak berlaku jika ada nilai pengurang di jalur berikutnya.
- **Bagaimana jika titik tujuan terpisah dan tidak memiliki jalan sama sekali?**
  Setelah seluruh titik yang dapat dijangkau selesai diperiksa, program berhenti dengan aman dan menampilkan pesan bahwa tidak ada rute menuju titik tujuan.
