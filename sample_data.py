"""
Dataset Contoh untuk Mini Graph Database
----------------------------------------
Menyediakan dua dataset siap pakai dengan tata letak koordinat (x, y) yang rapi:
1. kota_transportasi: Jaringan rute lokasi & transportasi kota (cocok untuk
   membandingkan BFS, DFS, dan Dijkstra karena ada jalur sedikit transit vs
   jalur bobot terpendek).
2. jejaring_sosial: Jejaring sosial & minat mahasiswa (cocok untuk demo
   Query Graph DB dan Rekomendasi Teman 2-Hop).
"""

from graph_db import GraphDatabase


def build_city_transport_graph() -> GraphDatabase:
    """
    Dataset 1: Jaringan Rute & Transportasi Kota.
    Catatan desain rute dari 'gambir' ke 'kampus_ui':
    - Jalur BFS (paling sedikit transit = 2 langkah):
      gambir -> senen (16 km) -> kampus_ui (16 km) = Total 32 km
    - Jalur Dijkstra (jarak paling pendek = 3 langkah):
      gambir -> manggarai (6 km) -> depok (8 km) -> kampus_ui (5 km) = Total 19 km
    """
    db = GraphDatabase(name="Jaringan Transportasi & Lokasi Kota")

    nodes = [
        ("gambir", "Stasiun", {"nama": "Stasiun Gambir", "kota": "Jakarta Pusat"}, 120, 170),
        ("senen", "Terminal", {"nama": "Terminal Senen", "kota": "Jakarta Pusat"}, 350, 85),
        ("tanah_abang", "Stasiun", {"nama": "Stasiun Tanah Abang", "kota": "Jakarta Pusat"}, 130, 355),
        ("manggarai", "Stasiun", {"nama": "Stasiun Manggarai", "kota": "Jakarta Selatan"}, 340, 260),
        ("blok_m", "PusatBelanja", {"nama": "Hub Blok M", "kota": "Jakarta Selatan"}, 330, 445),
        ("halim", "Bandara", {"nama": "Stasiun Halim", "kota": "Jakarta Timur"}, 580, 175),
        ("depok", "Stasiun", {"nama": "Stasiun Depok", "kota": "Depok"}, 580, 355),
        ("kampus_ui", "Kampus", {"nama": "Kampus UI", "kota": "Depok"}, 790, 255),
    ]
    for nid, label, props, x, y in nodes:
        db.add_node(nid, label, props, x=x, y=y)

    edges = [
        # (source, target, relation, weight_km, bidirectional)
        ("gambir", "tanah_abang", "JALUR_KERETA", 5, True),
        ("gambir", "manggarai", "JALUR_KERETA", 6, True),
        ("gambir", "senen", "JALUR_BUS", 16, True),
        ("senen", "kampus_ui", "JALUR_BUS", 16, True),
        ("tanah_abang", "manggarai", "JALUR_KERETA", 7, True),
        ("tanah_abang", "blok_m", "JALUR_BUS", 9, True),
        ("manggarai", "blok_m", "JALUR_BUS", 8, True),
        ("manggarai", "halim", "JALAN_TOL", 12, True),
        ("manggarai", "depok", "JALUR_KERETA", 8, True),
        ("senen", "halim", "JALAN_TOL", 10, True),
        ("blok_m", "depok", "JALUR_BUS", 13, True),
        ("halim", "kampus_ui", "JALAN_TOL", 14, True),
        ("depok", "kampus_ui", "JALUR_KERETA", 5, True),
    ]
    for src, dst, rel, w, bidir in edges:
        db.add_edge(src, dst, rel, weight=w, properties={"satuan": "km"}, bidirectional=bidir)

    return db


def build_social_network_graph() -> GraphDatabase:
    """
    Dataset 2: Jejaring Sosial & Minat Mahasiswa.
    Cocok untuk demonstrasi:
    - Query pola (Mahasiswa)-[:MENGIKUTI]->(Komunitas)
    - Rekomendasi teman 2-hop (misal untuk 'andi': 'dewi' direkomendasikan
      karena sama-sama berteman dengan 'budi' dan 'citra').
    """
    db = GraphDatabase(name="Jejaring Sosial & Minat Mahasiswa")

    nodes = [
        ("andi", "Mahasiswa", {"nama": "Andi", "semester": 5, "minat": "AI"}, 130, 215),
        ("budi", "Mahasiswa", {"nama": "Budi", "semester": 5, "minat": "Backend"}, 340, 105),
        ("citra", "Mahasiswa", {"nama": "Citra", "semester": 5, "minat": "Data"}, 340, 320),
        ("dewi", "Mahasiswa", {"nama": "Dewi", "semester": 5, "minat": "AI"}, 560, 215),
        ("eka", "Mahasiswa", {"nama": "Eka", "semester": 3, "minat": "UI/UX"}, 560, 410),
        ("fajar", "Mahasiswa", {"nama": "Fajar", "semester": 7, "minat": "GraphDB"}, 770, 215),
        ("club_ai", "Komunitas", {"nama": "Komunitas AI", "aktif": True}, 340, 455),
        ("club_data", "Komunitas", {"nama": "Data Engineering", "aktif": True}, 760, 385),
    ]
    for nid, label, props, x, y in nodes:
        db.add_node(nid, label, props, x=x, y=y)

    edges = [
        ("andi", "budi", "BERTEMAN", 1, True),
        ("andi", "citra", "BERTEMAN", 2, True),
        ("budi", "dewi", "BERTEMAN", 1, True),
        ("citra", "dewi", "BERTEMAN", 1, True),
        ("citra", "eka", "BERTEMAN", 2, True),
        ("dewi", "fajar", "BERTEMAN", 2, True),
        ("budi", "fajar", "BERTEMAN", 5, True),
        ("andi", "club_ai", "MENGIKUTI", 1, False),
        ("citra", "club_ai", "MENGIKUTI", 1, False),
        ("dewi", "club_ai", "MENGIKUTI", 1, False),
        ("dewi", "club_data", "MENGIKUTI", 1, False),
        ("fajar", "club_data", "MENGIKUTI", 1, False),
        ("fajar", "dewi", "MENTOR", 1, False),
    ]
    for src, dst, rel, w, bidir in edges:
        db.add_edge(src, dst, rel, weight=w, bidirectional=bidir)

    return db


PRESETS = {
    "kota_transportasi": {
        "title": "Rute Kota & Kampus",
        "description": "Jaringan stasiun, terminal, dan kampus dengan jarak (km) untuk simulasi BFS, DFS, dan Dijkstra.",
        "default_start": "gambir",
        "default_target": "kampus_ui",
        "builder": build_city_transport_graph,
    },
    "jejaring_sosial": {
        "title": "Jejaring Mahasiswa",
        "description": "Graf pertemanan dan komunitas mahasiswa untuk simulasi Query Graph DB & Rekomendasi 2-Hop.",
        "default_start": "andi",
        "default_target": "fajar",
        "builder": build_social_network_graph,
    },
}


def load_preset(preset_key: str) -> GraphDatabase:
    if preset_key not in PRESETS:
        raise KeyError(f"Preset '{preset_key}' tidak dikenal.")
    return PRESETS[preset_key]["builder"]()
