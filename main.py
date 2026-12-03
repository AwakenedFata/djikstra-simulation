"""
Program CLI Sederhana — Simulasi Algoritma Dijkstra
---------------------------------------------------
Menampilkan simulasi pencarian rute terpendek dengan Algoritma Dijkstra
secara jelas, ringkas, dan mudah dijelaskan saat presentasi.

Cara menjalankan:
1. Demo otomatis (langsung tampilkan hasil kedua peta):
   python main.py --demo
2. Menu interaktif:
   python main.py
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from graph_db import GraphDatabase
from sample_data import PRESETS, load_preset


def format_weight(db: GraphDatabase, value: float | None) -> str:
    if value is None:
        return "-"
    num = f"{int(value)}" if float(value).is_integer() else f"{round(value, 2):g}"
    return f"{num} {db.unit}".strip() if db.unit else num


def format_route(db: GraphDatabase, path: list[str]) -> str:
    if not path:
        return "(tidak ada rute)"
    names = [str(db.nodes[nid].properties.get("nama", nid)) for nid in path]
    return " -> ".join(names)


def print_header(title: str) -> None:
    line = "=" * 68
    print(f"\n{line}")
    print(f"  {title}")
    print(line)


def print_map_overview(db: GraphDatabase) -> None:
    print_header(f"PETA JALUR: {db.name}")
    print(f"Jumlah Titik: {len(db.nodes)} | Jumlah Jalur Berarah: {len(db.all_edges())}\n")

    print("[ Daftar Titik ]")
    for node in db.nodes.values():
        nama = node.properties.get("nama", node.id)
        print(f"  - {nama} (kode: {node.id})")

    print("\n[ Daftar Jalur & Jarak ]")
    shown_pairs: set[tuple[str, str, float]] = set()
    for edge in db.all_edges():
        reverse_same = any(
            e.source == edge.target and e.target == edge.source and e.weight == edge.weight
            for e in db.adjacency[edge.target]
        )
        src_name = db.nodes[edge.source].properties.get("nama", edge.source)
        dst_name = db.nodes[edge.target].properties.get("nama", edge.target)
        if reverse_same:
            pair = tuple(sorted((edge.source, edge.target))) + (edge.weight,)
            if pair in shown_pairs:
                continue
            shown_pairs.add(pair)
            print(f"  - {src_name:<20} <---> {dst_name:<20} (jarak: {format_weight(db, edge.weight)})")
        else:
            print(f"  - {src_name:<20} ----> {dst_name:<20} (jarak: {format_weight(db, edge.weight)})")


def print_dijkstra_result(
    db: GraphDatabase, result: dict, show_steps: bool = True
) -> None:
    start = result["start"]
    target = result["target"]
    start_name = db.nodes[start].properties.get("nama", start)
    target_name = (
        db.nodes[target].properties.get("nama", target) if target else "Semua Titik"
    )

    print_header(f"HASIL DIJKSTRA: {start_name} -> {target_name}")
    if show_steps:
        print("[ Proses Langkah demi Langkah ]")
        for idx, step in enumerate(result["steps"], start=1):
            print(f"  {idx:02d}. [{step['action_label']}] {step['message']}")

    print("\n[ Ringkasan Hasil ]")
    if target:
        if result["found"]:
            print(f"  Rute Terpendek : {format_route(db, result['path'])}")
            print(f"  Total Jarak    : {format_weight(db, result['total_weight'])}")
            print(f"  Jumlah Ruas    : {result['hops']} jalur dilewati")
        else:
            print("  Tidak ditemukan rute dari titik awal menuju titik tujuan.")
    else:
        print("  Jarak terpendek ke setiap titik:")
        for nid, dist in result["distances"].items():
            nama = db.nodes[nid].properties.get("nama", nid)
            dist_text = "∞ (tak terjangkau)" if dist is None else format_weight(db, dist)
            print(f"    - {nama:<20} : {dist_text}")


def run_demo() -> None:
    """Menjalankan simulasi contoh pada kedua peta untuk presentasi cepat."""
    db_basic = load_preset("dasar_5_titik")
    print_map_overview(db_basic)
    res_basic = db_basic.dijkstra("A", "E")
    print_dijkstra_result(db_basic, res_basic, show_steps=True)

    db_city = load_preset("kota_transportasi")
    print_map_overview(db_city)
    res_city = db_city.dijkstra("gambir", "kampus_ui")
    print_dijkstra_result(db_city, res_city, show_steps=False)
    print(
        "\n  Catatan Pedagogis: Jalur 2 ruas lewat Terminal Senen memakan 32 km,\n"
        "  sedangkan Algoritma Dijkstra menemukan jalur 3 ruas lewat Manggarai & Depok\n"
        "  yang totalnya hanya 19 km."
    )


def interactive_menu() -> None:
    current_key = "dasar_5_titik"
    db = load_preset(current_key)

    while True:
        print_header(f"SIMULASI DIJKSTRA CLI | Peta: {PRESETS[current_key]['title']}")
        print("1. Jalankan Demo Lengkap (Siap Presentasi)")
        print("2. Lihat Daftar Titik & Jalur Saat Ini")
        print("3. Cari Rute Terpendek (Dijkstra)")
        print("4. Tambah Titik atau Jalur Baru")
        print("5. Ganti Peta Contoh")
        print("6. Simpan / Muat Peta (JSON)")
        print("0. Keluar")

        choice = input("\nPilih menu (0-6): ").strip()

        try:
            if choice == "0":
                print("Program selesai. Terima kasih!")
                break
            elif choice == "1":
                run_demo()
            elif choice == "2":
                print_map_overview(db)
            elif choice == "3":
                print("\nKode Titik tersedia:", ", ".join(db.nodes.keys()))
                start = input("Titik Awal   : ").strip()
                target = input("Titik Tujuan (kosongkan untuk cek semua titik): ").strip() or None
                res = db.dijkstra(start, target)
                print_dijkstra_result(db, res, show_steps=True)
            elif choice == "4":
                sub = input("Tambah [1] Titik atau [2] Jalur? ").strip()
                if sub == "1":
                    kode = input("Kode singkat (mis. bekasi): ").strip()
                    nama = input("Nama titik (mis. Stasiun Bekasi): ").strip()
                    db.add_node(kode, "Titik", {"nama": nama or kode}, x=420, y=240)
                    print(f"Titik '{nama or kode}' berhasil ditambahkan.")
                elif sub == "2":
                    src = input("Dari kode titik : ").strip()
                    dst = input("Ke kode titik   : ").strip()
                    w = float(input("Jarak / bobot   : ").strip() or "1")
                    bidir = input("Jalur dua arah? (y/n): ").strip().lower() != "n"
                    db.add_edge(src, dst, "JALUR", weight=w, bidirectional=bidir)
                    print("Jalur berhasil ditambahkan.")
            elif choice == "5":
                print("\nPeta contoh tersedia:")
                keys = list(PRESETS.keys())
                for idx, k in enumerate(keys, start=1):
                    print(f"  {idx}. {PRESETS[k]['title']} - {PRESETS[k]['description']}")
                sel = int(input("Pilih nomor peta: ").strip()) - 1
                if 0 <= sel < len(keys):
                    current_key = keys[sel]
                    db = load_preset(current_key)
                    print(f"Berhasil beralih ke '{PRESETS[current_key]['title']}'.")
            elif choice == "6":
                action = input("[1] Simpan ke JSON atau [2] Muat dari JSON? ").strip()
                file_path = Path(
                    input("Nama file (default: peta_dijkstra.json): ").strip()
                    or "peta_dijkstra.json"
                )
                if action == "1":
                    db.save_to_file(file_path)
                    print(f"Peta tersimpan di '{file_path}'.")
                elif action == "2":
                    db = GraphDatabase.load_from_file(file_path)
                    print(f"Peta dimuat dari '{file_path}'.")
            else:
                print("Pilihan tidak valid.")
        except Exception as exc:
            print(f"\n[Peringatan] {exc}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Simulasi Algoritma Dijkstra - Pencarian Jalur Terpendek"
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Langsung jalankan simulasi demo lengkap.",
    )
    args = parser.parse_args()

    if args.demo or not sys.stdin.isatty():
        run_demo()
    else:
        interactive_menu()


if __name__ == "__main__":
    main()
