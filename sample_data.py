"""
Dataset Contoh Khusus Simulasi Algoritma Dijkstra
-------------------------------------------------
Menyediakan dua peta siap pakai dengan tata letak visual yang bersih:
1. dasar_5_titik: Peta sederhana 5 titik (A sampai E) untuk memahami cara kerja
   pembaruan jarak (relaksasi) dalam hitungan detik saat demonstrasi.
2. kota_transportasi: Peta rute lokasi kota (Gambir ke Kampus UI) yang menunjukkan
   bahwa jalur dengan 3 ruas (19 km) lebih hemat daripada jalur langsung 2 ruas (32 km).
"""

from graph_db import GraphDatabase


def build_basic_5_node_graph() -> GraphDatabase:
    """
    Peta Latihan Dasar (5 Titik: A -> E).
    Sangat efektif untuk menjelaskan konsep inti Dijkstra:
    - Jalur A -> C -> E = 2 + 10 = 12 (hanya 2 langkah, tetapi lebih jauh)
    - Jalur A -> C -> B -> D -> E = 2 + 1 + 5 + 2 = 10 (rute paling hemat!)
    Terjadi 3 kali pembaruan jarak (pada titik B, D, dan E) secara berurutan.
    """
    db = GraphDatabase(name="Latihan Dasar (5 Titik)", unit="")

    nodes = [
        ("A", "Awal", {"nama": "Titik A"}, 130, 235),
        ("B", "Simpang", {"nama": "Titik B"}, 350, 110),
        ("C", "Simpang", {"nama": "Titik C"}, 350, 360),
        ("D", "Simpang", {"nama": "Titik D"}, 570, 235),
        ("E", "Tujuan", {"nama": "Titik E"}, 760, 235),
    ]
    for nid, label, props, x, y in nodes:
        db.add_node(nid, label, props, x=x, y=y)

    edges = [
        ("A", "B", "JALUR", 4, True),
        ("A", "C", "JALUR", 2, True),
        ("C", "B", "JALUR", 1, True),
        ("B", "D", "JALUR", 5, True),
        ("C", "D", "JALUR", 8, True),
        ("C", "E", "JALUR", 10, True),
        ("D", "E", "JALUR", 2, True),
    ]
    for src, dst, rel, w, bidir in edges:
        db.add_edge(src, dst, rel, weight=w, bidirectional=bidir)

    return db


def build_city_transport_graph() -> GraphDatabase:
    """
    Peta Rute Kota & Kampus (8 Lokasi).
    Memperlihatkan studi kasus nyata dari Stasiun Gambir ke Kampus UI:
    - Lewat Terminal Senen (2 ruas): 16 + 16 = 32 km
    - Lewat Manggarai & Depok (3 ruas): 6 + 8 + 5 = 19 km (paling pendek!)
    """
    db = GraphDatabase(name="Peta Rute Kota & Kampus", unit="km")

    nodes = [
        ("gambir", "Stasiun", {"nama": "Stasiun Gambir"}, 120, 165),
        ("senen", "Terminal", {"nama": "Terminal Senen"}, 350, 85),
        ("tanah_abang", "Stasiun", {"nama": "Stasiun Tanah Abang"}, 125, 345),
        ("manggarai", "Stasiun", {"nama": "Stasiun Manggarai"}, 345, 250),
        ("blok_m", "Hub", {"nama": "Hub Blok M"}, 340, 420),
        ("halim", "Stasiun", {"nama": "Stasiun Halim"}, 580, 165),
        ("depok", "Stasiun", {"nama": "Stasiun Depok"}, 580, 340),
        ("kampus_ui", "Kampus", {"nama": "Kampus UI"}, 790, 245),
    ]
    for nid, label, props, x, y in nodes:
        db.add_node(nid, label, props, x=x, y=y)

    edges = [
        ("gambir", "tanah_abang", "JALUR", 5, True),
        ("gambir", "manggarai", "JALUR", 6, True),
        ("gambir", "senen", "JALUR", 16, True),
        ("senen", "kampus_ui", "JALUR", 16, True),
        ("tanah_abang", "manggarai", "JALUR", 7, True),
        ("tanah_abang", "blok_m", "JALUR", 9, True),
        ("manggarai", "blok_m", "JALUR", 8, True),
        ("manggarai", "halim", "JALUR", 12, True),
        ("manggarai", "depok", "JALUR", 8, True),
        ("senen", "halim", "JALUR", 10, True),
        ("blok_m", "depok", "JALUR", 13, True),
        ("halim", "kampus_ui", "JALUR", 14, True),
        ("depok", "kampus_ui", "JALUR", 5, True),
    ]
    for src, dst, rel, w, bidir in edges:
        db.add_edge(src, dst, rel, weight=w, bidirectional=bidir)

    return db


PRESETS = {
    "dasar_5_titik": {
        "title": "Latihan Dasar (5 Titik)",
        "description": "Graf ringkas A sampai E untuk melihat cara Dijkstra memperbarui jarak terpendek.",
        "unit": "",
        "default_start": "A",
        "default_target": "E",
        "builder": build_basic_5_node_graph,
    },
    "kota_transportasi": {
        "title": "Peta Rute Kota",
        "description": "Peta rute Stasiun Gambir ke Kampus UI (jalur 3 ruas 19 km lebih hemat dari 2 ruas 32 km).",
        "unit": "km",
        "default_start": "gambir",
        "default_target": "kampus_ui",
        "builder": build_city_transport_graph,
    },
}


def load_preset(preset_key: str) -> GraphDatabase:
    if preset_key not in PRESETS:
        raise KeyError(f"Peta contoh '{preset_key}' tidak ditemukan.")
    return PRESETS[preset_key]["builder"]()
