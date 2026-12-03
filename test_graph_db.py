"""
Unit Test Kebenaran Algoritma Dijkstra & Pengelolaan Peta
--------------------------------------------------------
Memverifikasi ketepatan implementasi Algoritma Dijkstra, rekaman langkah
(distances & previous), penanganan siklus, titik tak terjangkau, penolakan
bobot negatif, pengelolaan titik/jalur, dan API stateless Vercel.
"""

import tempfile
from pathlib import Path
import unittest

from api_core import handle_api_get, handle_api_post
from graph_db import GraphDatabase
from sample_data import load_preset


class TestDijkstraSimulation(unittest.TestCase):
    def setUp(self) -> None:
        self.basic_db = load_preset("dasar_5_titik")
        self.city_db = load_preset("kota_transportasi")

    def test_basic_5_node_updates_distances_to_optimal_path(self) -> None:
        # Graf latihan A -> E harus menemukan A -> C -> B -> D -> E dengan total 10
        res = self.basic_db.dijkstra("A", "E")
        self.assertTrue(res["found"])
        self.assertEqual(res["path"], ["A", "C", "B", "D", "E"])
        self.assertEqual(res["hops"], 4)
        self.assertEqual(res["total_weight"], 10.0)

        # Pastikan terjadi langkah pembaruan jarak (relax) pada B, D, dan E
        updated_nodes = [
            s["updated_node"] for s in res["steps"] if s["action"] == "relax"
        ]
        self.assertIn("B", updated_nodes)
        self.assertIn("D", updated_nodes)
        self.assertIn("E", updated_nodes)

        # Pastikan catatan 'previous' pada langkah terakhir membentuk jalur optimal
        last_step = res["steps"][-1]
        self.assertEqual(last_step["previous"]["E"], "D")
        self.assertEqual(last_step["previous"]["D"], "B")
        self.assertEqual(last_step["previous"]["B"], "C")
        self.assertEqual(last_step["previous"]["C"], "A")

    def test_city_map_prefers_shorter_weight_over_fewer_edges(self) -> None:
        # Gambir -> Manggarai (6) -> Depok (8) -> Kampus UI (5) = 19 km
        # Mengalahkan jalur 2 ruas Gambir -> Senen (16) -> Kampus UI (16) = 32 km
        res = self.city_db.dijkstra("gambir", "kampus_ui")
        self.assertTrue(res["found"])
        self.assertEqual(
            res["path"], ["gambir", "manggarai", "depok", "kampus_ui"]
        )
        self.assertEqual(res["hops"], 3)
        self.assertEqual(res["total_weight"], 19.0)

    def test_dijkstra_all_targets_when_target_omitted(self) -> None:
        res = self.basic_db.dijkstra("A", None)
        self.assertTrue(res["found"])
        self.assertEqual(res["distances"], {"A": 0.0, "B": 3.0, "C": 2.0, "D": 8.0, "E": 10.0})

    def test_start_equals_target(self) -> None:
        res = self.basic_db.dijkstra("A", "A")
        self.assertTrue(res["found"])
        self.assertEqual(res["path"], ["A"])
        self.assertEqual(res["hops"], 0)
        self.assertEqual(res["total_weight"], 0.0)

    def test_disconnected_target_returns_not_found(self) -> None:
        db = GraphDatabase("Test Terputus")
        db.add_node("A", "Titik", {"nama": "Titik A"})
        db.add_node("B", "Titik", {"nama": "Titik B"})
        db.add_node("Z", "Titik", {"nama": "Titik Terisolasi"})
        db.add_edge("A", "B", weight=4)

        res = db.dijkstra("A", "Z")
        self.assertFalse(res["found"])
        self.assertEqual(res["path"], [])
        self.assertIsNone(res["total_weight"])

    def test_negative_weight_is_rejected(self) -> None:
        db = GraphDatabase("Test Negatif")
        db.add_node("A", "Titik", {"nama": "Titik A"})
        db.add_node("B", "Titik", {"nama": "Titik B"})

        with self.assertRaises(ValueError):
            db.add_edge("A", "B", weight=-3)

    def test_crud_and_update_weight_changes_optimal_route(self) -> None:
        db = load_preset("dasar_5_titik")
        # Ubah jalur C - E dari 10 menjadi 1 -> jalur terbaik langsung A -> C -> E = 3
        updated = db.update_edge_weight("C", "E", weight=1, bidirectional=True)
        self.assertEqual(updated, 2)
        res = db.dijkstra("A", "E")
        self.assertEqual(res["path"], ["A", "C", "E"])
        self.assertEqual(res["total_weight"], 3.0)

        # Hapus titik C juga menghapus semua jalur terkait secara bersih
        db.delete_node("C")
        self.assertNotIn("C", db.nodes)
        res2 = db.dijkstra("A", "E")
        self.assertEqual(res2["path"], ["A", "B", "D", "E"])
        self.assertEqual(res2["total_weight"], 11.0)

    def test_json_save_and_load_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "peta.json"
            self.city_db.save_to_file(path)
            loaded = GraphDatabase.load_from_file(path)

            self.assertEqual(loaded.name, self.city_db.name)
            self.assertEqual(loaded.unit, self.city_db.unit)
            self.assertEqual(set(loaded.nodes.keys()), set(self.city_db.nodes.keys()))
            self.assertEqual(len(loaded.all_edges()), len(self.city_db.all_edges()))

    def test_stateless_vercel_api_roundtrip(self) -> None:
        status, snap = handle_api_get("/api/state", state=None)
        self.assertEqual(status, 200)
        self.assertEqual(snap["preset_key"], "dasar_5_titik")

        # Tambah titik baru tanpa menyertakan ID manual (auto-slugify)
        status, snap2 = handle_api_post(
            "/api/node",
            {"nama": "Titik F", "graph": snap["graph"]},
            state=None,
        )
        self.assertEqual(status, 200)
        new_node = next(
            n for n in snap2["graph"]["nodes"] if n["properties"].get("nama") == "Titik F"
        )

        status, snap3 = handle_api_post(
            "/api/edge",
            {
                "source": "E",
                "target": new_node["id"],
                "weight": 4,
                "bidirectional": True,
                "graph": snap2["graph"],
            },
            state=None,
        )
        self.assertEqual(status, 200)

        status, res = handle_api_post(
            "/api/dijkstra",
            {"start": "A", "target": new_node["id"], "graph": snap3["graph"]},
            state=None,
        )
        self.assertEqual(status, 200)
        self.assertTrue(res["found"])
        self.assertEqual(res["total_weight"], 14.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
