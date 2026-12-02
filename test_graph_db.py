"""
Unit Test Kebenaran Algoritma & Operasi Graph Database
------------------------------------------------------
Memverifikasi ketepatan implementasi BFS, DFS, Dijkstra, CRUD, Query,
rekomendasi 2-hop, penanganan siklus, node tak terjangkau, dan error handling.
"""

import tempfile
from pathlib import Path
import unittest

from api_core import handle_api_get, handle_api_post
from graph_db import GraphDatabase
from sample_data import load_preset


class TestGraphDatabase(unittest.TestCase):
    def setUp(self) -> None:
        self.city_db = load_preset("kota_transportasi")
        self.social_db = load_preset("jejaring_sosial")

    def test_crud_node_and_cascading_delete(self) -> None:
        db = GraphDatabase("Test CRUD")
        db.add_node("a", "Kota", {"nama": "Kota A"})
        db.add_node("b", "Kota", {"nama": "Kota B"})
        db.add_edge("a", "b", "JALAN", weight=5, bidirectional=True)

        self.assertEqual(len(db.nodes), 2)
        self.assertEqual(len(db.all_edges()), 2)

        db.update_node("a", properties={"populasi": 1000})
        self.assertEqual(db.nodes["a"].properties["populasi"], 1000)

        db.delete_node("b")
        self.assertEqual(len(db.nodes), 1)
        self.assertEqual(len(db.all_edges()), 0)

    def test_duplicate_node_and_edge_rejected(self) -> None:
        db = GraphDatabase()
        db.add_node("x", "Node")
        with self.assertRaises(ValueError):
            db.add_node("x", "Node")

        db.add_node("y", "Node")
        db.add_edge("x", "y", "REL", weight=2)
        with self.assertRaises(ValueError):
            db.add_edge("x", "y", "REL", weight=3)

    def test_bfs_finds_fewest_hops_over_lowest_weight(self) -> None:
        # Dari gambir ke kampus_ui:
        # BFS harus memilih rute 2 hop (gambir -> senen -> kampus_ui) = 32 km
        result = self.city_db.bfs("gambir", "kampus_ui")
        self.assertTrue(result["found"])
        self.assertEqual(result["path"], ["gambir", "senen", "kampus_ui"])
        self.assertEqual(result["hops"], 2)
        self.assertEqual(result["total_weight"], 32.0)

    def test_dijkstra_finds_lowest_weight_over_fewest_hops(self) -> None:
        # Dari gambir ke kampus_ui:
        # Dijkstra harus memilih rute 3 hop (gambir -> manggarai -> depok -> kampus_ui) = 19 km
        result = self.city_db.dijkstra("gambir", "kampus_ui")
        self.assertTrue(result["found"])
        self.assertEqual(
            result["path"], ["gambir", "manggarai", "depok", "kampus_ui"]
        )
        self.assertEqual(result["hops"], 3)
        self.assertEqual(result["total_weight"], 19.0)

    def test_dfs_handles_cycles_and_finds_valid_path(self) -> None:
        result = self.city_db.dfs("gambir", "kampus_ui")
        self.assertTrue(result["found"])
        self.assertEqual(result["path"][0], "gambir")
        self.assertEqual(result["path"][-1], "kampus_ui")
        # Pastikan tidak ada node dikunjungi dua kali (bebas infinite loop siklus)
        self.assertEqual(len(result["order"]), len(set(result["order"])))

        # Verifikasi setiap langkah pada path benar-benar ada di graf
        for u, v in zip(result["path"], result["path"][1:]):
            neighbors = [e.target for e in self.city_db.get_neighbors(u)]
            self.assertIn(v, neighbors)

    def test_start_equals_target(self) -> None:
        for algo in (self.city_db.bfs, self.city_db.dfs, self.city_db.dijkstra):
            res = algo("gambir", "gambir")
            self.assertTrue(res["found"])
            self.assertEqual(res["path"], ["gambir"])
            self.assertEqual(res["hops"], 0)
            self.assertEqual(res["total_weight"], 0.0)

    def test_disconnected_target_returns_not_found(self) -> None:
        db = GraphDatabase()
        db.add_node("a", "Lokasi")
        db.add_node("b", "Lokasi")
        db.add_node("terisolasi", "Lokasi")
        db.add_edge("a", "b", "JALAN", weight=4)

        for algo in (db.bfs, db.dfs, db.dijkstra):
            res = algo("a", "terisolasi")
            self.assertFalse(res["found"])
            self.assertEqual(res["path"], [])
            self.assertIsNone(res["total_weight"])

    def test_dijkstra_rejects_negative_weight(self) -> None:
        db = GraphDatabase()
        db.add_node("a", "Titik")
        db.add_node("b", "Titik")
        db.add_edge("a", "b", "JALAN", weight=-3)

        with self.assertRaises(ValueError):
            db.dijkstra("a", "b")

    def test_query_and_2hop_recommendation(self) -> None:
        stasiun = self.city_db.find_nodes(label="Stasiun")
        self.assertEqual(len(stasiun), 4)

        komunitas = self.social_db.match_pattern(
            source_label="Mahasiswa",
            relation="MENGIKUTI",
            target_label="Komunitas",
        )
        self.assertEqual(len(komunitas), 5)

        recs = self.social_db.recommend_connections("andi", relation="BERTEMAN")
        self.assertTrue(len(recs) >= 1)
        # Dewi memiliki 2 teman bersama dengan Andi (budi & citra)
        self.assertEqual(recs[0]["node"].id, "dewi")
        self.assertEqual(recs[0]["mutual_count"], 2)
        self.assertEqual(set(recs[0]["via"]), {"budi", "citra"})

    def test_json_save_and_load_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "graph.json"
            self.city_db.save_to_file(path)
            loaded = GraphDatabase.load_from_file(path)

            self.assertEqual(loaded.name, self.city_db.name)
            self.assertEqual(set(loaded.nodes.keys()), set(self.city_db.nodes.keys()))
            self.assertEqual(len(loaded.all_edges()), len(self.city_db.all_edges()))

    def test_stateless_vercel_api_roundtrip(self) -> None:
        status, snap = handle_api_get("/api/state", state=None)
        self.assertEqual(status, 200)
        graph_dict = snap["graph"]

        # Tambah node & edge baru secara stateless (seperti di Vercel)
        status, snap2 = handle_api_post(
            "/api/node",
            {"id": "cawang", "label": "Stasiun", "nama": "Stasiun Cawang", "graph": graph_dict},
            state=None,
        )
        self.assertEqual(status, 200)
        self.assertTrue(any(n["id"] == "cawang" for n in snap2["graph"]["nodes"]))

        status, snap3 = handle_api_post(
            "/api/edge",
            {
                "source": "manggarai",
                "target": "cawang",
                "relation": "JALUR_KERETA",
                "weight": 2,
                "graph": snap2["graph"],
            },
            state=None,
        )
        self.assertEqual(status, 200)

        # Jalankan Dijkstra pada graph yang telah dimodifikasi secara stateless
        status, algo_res = handle_api_post(
            "/api/algorithm",
            {
                "algorithm": "dijkstra",
                "start": "gambir",
                "target": "cawang",
                "graph": snap3["graph"],
            },
            state=None,
        )
        self.assertEqual(status, 200)
        self.assertTrue(algo_res["found"])
        self.assertEqual(algo_res["path"], ["gambir", "manggarai", "cawang"])
        self.assertEqual(algo_res["total_weight"], 8.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
