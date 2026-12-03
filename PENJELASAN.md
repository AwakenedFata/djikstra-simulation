# Penjelasan Sederhana Program Simulasi Algoritma Dijkstra

Dokumen ini menjelaskan cara kerja **Algoritma Dijkstra** dan cara menggunakan program ini dengan bahasa yang ringkas, jelas, dan mudah disampaikan saat presentasi kelompok.

---

## 1. Apa Itu Algoritma Dijkstra?

Bayangkan Anda ingin pergi dari **Stasiun Gambir** ke **Kampus UI**, atau mencari jalan tercepat pada peta navigasi seperti Google Maps. Di peta ada banyak persimpangan (**titik**) dan banyak pilihan jalan beserta jaraknya (**jalur**).

**Algoritma Dijkstra** adalah cara sistematis yang digunakan komputer untuk menemukan **rute dengan total jarak (atau biaya) paling kecil** dari satu titik awal ke titik tujuan.

Keunggulan utama algoritma ini:
- Tidak asal memilih jalan dengan jumlah belokan paling sedikit.
- Selalu menghitung **total akumulasi jarak** dan berani mengubah pilihan rute apabila menemukan jalan memutar yang ternyata totalnya lebih dekat.

---

## 2. Tiga Aturan Utama Cara Kerja Dijkstra

Cara berpikir Algoritma Dijkstra sebenarnya sangat sederhana dan hanya mengulang tiga langkah berikut:

1. **Persiapan Awal**
   - Tetapkan jarak ke **Titik Awal = 0** (karena kita sudah berada di sana).
   - Semua titik lain dianggap belum terjangkau, sehingga jaraknya ditulis **Tak Terhingga ($\infty$)**.

2. **Pilih Titik Terdekat yang Belum Selesai, lalu Kunci**
   - Dari semua titik yang belum selesai diperiksa, pilih satu titik dengan **catatan jarak terkecil**.
   - Tandai titik tersebut **Selesai (Final)**, karena tidak mungkin ada rute lain yang bisa memperpendek jarak ke titik itu lagi (selama semua jarak bernilai positif).

3. **Periksa Semua Jalan Keluarnya dan Perbarui Catatan**
   - Hitung total jarak ke setiap titik tetangga lewat jalur tersebut:
     `Jarak Baru = Jarak Titik Saat Ini + Panjang Jalur`.
   - Jika **Jarak Baru lebih kecil** daripada catatan jarak lama milik tetangga tersebut, **perbarui jarak terbaiknya** dan catat rute perantaranya.
   - Jika tidak lebih kecil, **abaikan** dan pertahankan catatan yang sudah ada.

Ulangi langkah ke-2 dan ke-3 hingga **Titik Tujuan** berstatus **Selesai**, lalu telusuri mundur kolom **Lewat** untuk mendapatkan urutan rutenya.

---

## 3. Contoh Penelusuran Nyata: Latihan Dasar (Titik A ke E)

Pada program ini terdapat contoh **Latihan Dasar (5 Titik)** dengan jarak antar titik sebagai berikut:
- `A ↔ B = 4`
- `A ↔ C = 2`
- `C ↔ B = 1`
- `B ↔ D = 5`
- `C ↔ D = 8`
- `C ↔ E = 10`
- `D ↔ E = 2`

Jika dilihat sekilas, jalur `A → C → E` terlihat cepat karena hanya melewati 2 jalan (`2 + 10 = 12`). Mari kita lihat bagaimana Dijkstra menghitung langkah demi langkah:

| Langkah | Titik yang Dikunci | Perubahan Catatan Jarak | Alasan Sederhana |
| :--- | :--- | :--- | :--- |
| **1. Awal** | — | `A = 0`, lainnya `∞` | Mulai berdiri di Titik A. |
| **2. Cek dari A** | **Titik A (0)** | `B = 4` (lewat A), `C = 2` (lewat A) | Jalan langsung dari A ke B jaraknya 4, ke C jaraknya 2. |
| **3. Cek dari C** | **Titik C (2)** | **`B` berubah `4 → 3` (lewat C)**, `D = 10` (lewat C), `E = 12` (lewat C) | C dipilih karena `2 < 4`. Lewat C ke B cuma `2 + 1 = 3`, lebih dekat dari jalur langsung `4`! |
| **4. Cek dari B** | **Titik B (3)** | **`D` berubah `10 → 8` (lewat B)** | B dipilih karena `3` paling kecil di antara `{B:3, D:10, E:12}`. Lewat B ke D cuma `3 + 5 = 8`. |
| **5. Cek dari D** | **Titik D (8)** | **`E` berubah `12 → 10` (lewat D)** | D dipilih (`8 < 12`). Lewat D ke E cuma `8 + 2 = 10`, mengalahkan jalur `12` lewat C! |
| **6. Selesai** | **Titik E (10)** | Semua jalur optimal ditemukan | Titik E terkunci dengan total jarak **10**. |

### Cara Menyusun Rute Akhirnya
Dari tabel kolom **Lewat**, kita tinggal membaca mundur dari tujuan:
`E` (lewat `D`) → `D` (lewat `B`) → `B` (lewat `C`) → `C` (lewat `A`).
Jadi rute terpendeknya adalah **`A → C → B → D → E`** dengan total jarak **`10`**.

---

## 4. Contoh Studi Kasus Nyata: Peta Rute Kota

Program juga menyediakan contoh **Peta Rute Kota** dari **Stasiun Gambir** menuju **Kampus UI** (8 lokasi):
- Jalur lewat **Terminal Senen** hanya melewati 2 jalan (`Gambir → Senen → Kampus UI`), tetapi total jaraknya **`32 km`** (`16 + 16`).
- Dengan Algoritma Dijkstra, program memilih jalur lewat **Stasiun Manggarai** dan **Stasiun Depok** (`Gambir → Manggarai → Depok → Kampus UI`) yang melewati 3 jalan, tetapi total jaraknya hanya **`19 km`** (`6 + 8 + 5`).

Contoh ini memperlihatkan inti kekuatan Dijkstra: **jumlah persimpangan yang lebih sedikit belum tentu menghasilkan total jarak paling pendek.**

---

## 5. Mengapa Jarak Tidak Boleh Negatif?

Saat suatu titik dikunci sebagai **Selesai**, Dijkstra berasumsi jaraknya tidak mungkin mengecil lagi karena setiap jalur baru yang ditambahkan pasti bernilai nol atau positif (`+`). Jika ada jalur bernilai negatif (misalnya `-5`), titik yang sudah dikunci bisa saja ternyata masih punya jalur lebih murah di belakang, sehingga hasilnya menjadi tidak akurat. Karena itu, program ini langsung menolak input jarak negatif dengan peringatan yang jelas.

---

## 6. Susunan File Program

| File | Kegunaan |
| :--- | :--- |
| `graph_db.py` | Logika inti penyimpanan titik/jalur dan perhitungan Algoritma Dijkstra langkah demi langkah. |
| `sample_data.py` | Dua contoh peta siap pakai (*Latihan Dasar 5 Titik* dan *Peta Rute Kota*). |
| `main.py` | Program versi terminal (demo otomatis dan menu interaktif). |
| `ui_app.py` | Menjalankan antarmuka web interaktif secara lokal di browser. |
| `public/` | Tampilan web interaktif (`index.html`, `styles.css`, `app.js`). |
| `api_core.py` & `api/index.py` | Penghubung logika Python agar tampilan web juga dapat di-deploy online di Vercel. |
| `test_graph_db.py` | Pengujian otomatis (9 skenario) untuk memastikan perhitungan algoritma benar. |

---

## 7. Cara Menjalankan Program

Buka terminal di folder proyek (`D:\Semester 5\graph-database`):

- **Membuka Simulasi Web Interaktif di Browser (Paling Cocok untuk Presentasi)**:
  ```powershell
  python ui_app.py
  ```
  *(Pada komputer dengan path interpreter khusus seperti mesin ini, gunakan `D:\python.exe ui_app.py`.)*
- **Menjalankan Demo Ringkas di Terminal**:
  ```powershell
  python main.py --demo
  ```
- **Menjalankan Menu Interaktif di Terminal**:
  ```powershell
  python main.py
  ```
- **Menjalankan Pengujian Kebenaran Algoritma**:
  ```powershell
  python -m unittest test_graph_db.py -v
  ```

---

## 8. Panduan Singkat Saat Demonstrasi Kelompok (3 Menit)

1. **Buka Simulasi Web (`Latihan Dasar 5 Titik`)**: Klik **Mulai Simulasi** dari `Titik A` ke `Titik E`, lalu gunakan tombol **Lanjut ▶** pelan-pelan sambil menunjuk bagaimana jarak `Titik B` berubah dari `4` menjadi `3` lewat `Titik C`, lalu `D` berubah jadi `8`, dan `E` jadi `10`.
2. **Tunjukkan Kolom `Lewat` pada Tabel**: Jelaskan bahwa dari kolom ini komputer menyusun rute balik `E ← D ← B ← C ← A`.
3. **Beralih ke `Peta Rute Kota`**: Klik **Langsung ke Hasil** untuk menunjukkan bahwa jalur 3 ruas (`Gambir → Manggarai → Depok → Kampus UI = 19 km`) mengalahkan jalur 2 ruas lewat Senen (`32 km`).
4. **Demo Interaktif**: Buka tab **Ubah Peta**, klik garis jalur lalu ubah jaraknya (atau tambah titik baru), lalu jalankan simulasi lagi untuk menunjukkan rute terpendek otomatis menyesuaikan perubahan peta.
