"""
Program CLI Sederhana — Mini Graph Database & Algoritma Graf
------------------------------------------------------------
Menyediakan dua cara pakai:
1. Mode Demo Otomatis (`python main.py --demo`) untuk menampilkan seluruh
   kemampuan program secara cepat dan rapi.
2. Mode Menu Interaktif (`python main.py`) untuk eksplorasi langsung saat demo
   atau presentasi kelompok.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from graph_db import GraphDatabase
from sample_data import PRESETS, load_preset


def format_path(db: GraphDatabase, path: list[str]) -> str:
    if not path:
        return "(tidak ada jalur)"
    labels = [f"{db.nodes[nid].properties.get('nama', nid)} ({nid})" for nid in path]
    return " -> ".join(labels)


def print_header(title: str) -> None:
    line = "=" * 68
    print(f"\n{line}")
    print(f"  {title}")
    print(line)


def print_graph_summary(db: GraphDatabase) -> None:
    edges = db.all_edges()
    print_header(f"ISI GRAPH DATABASE: {db.name}")
    print(f"Total Simpul (Node): {len(db.nodes)} | Total Relasi (Edge): {len(edges)}\n")

    print("[ Daftar Simpul / Node ]")
    for node in db.nodes.values():
        props = ", ".join(f"{k}={v}" for k, v in node.properties.items())
        print(f"  - {node.id:<14} | Label: {node.label:<13} | {props}")

    print("\n[ Daftar Relasi / Edge (Adjacency List) ]")
    for edge in edges:
        print(
            f"  - {edge.source:<14} --[{edge.relation}, bobot={edge.weight:g}]--> {edge.target}"
        )


def print_algorithm_result(db: GraphDatabase, result: dict) -> None:
    algo = result["algorithm"]
    start = result["start"]
    target = result["target"]

    print(f"\n--- Hasil {algo} ---")
    print(f"Asal   : {db.nodes[start].properties.get('nama', start)} ({start})")
    if target:
        print(f"Tujuan : {db.nodes[target].properties.get('nama', target)} ({target})")
    print(f"Ditemukan         : {'Ya' if result['found'] else 'Tidak'}")
    print(f"Urutan Kunjungan  : {' -> '.join(result['order'])}")
    if target and result["found"]:
        print(f"Jalur Terpilih    : {format_path(db, result['path'])}")
        print(f"Jumlah Langkah    : {result['hops']} lompatan (edge)")
        print(f"Total Bobot Jalur : {result['total_weight']:g}")


def run_demo() -> None:
    """Menampilkan demo lengkap yang mudah dibaca untuk kedua dataset."""
    db_city = load_preset("kota_transportasi")
    print_graph_summary(db_city)

    print_header("QUERY GRAPH DATABASE (DATASET KOTA)")
    stasiun = db_city.find_nodes(label="Stasiun")
    print("1. Cari semua node dengan label 'Stasiun':")
    for node in stasiun:
        print(f"   - {node.properties.get('nama')} (kota: {node.properties.get('kota')})")

    kereta = db_city.match_pattern(relation="JALUR_KERETA")
    print(f"\n2. Pola relasi JALUR_KERETA (ditemukan {len(kereta)} sisi berarah):")
    for m in kereta[:6]:
        print(
            f"   - {m['source'].id} -> {m['target'].id} ({m['edge'].weight:g} km)"
        )
    if len(kereta) > 6:
        print(f"   ... dan {len(kereta) - 6} relasi lainnya.")

    print_header("PERBANDINGAN ALGORITMA: gambir -> kampus_ui")
    bfs_res = db_city.bfs("gambir", "kampus_ui")
    dfs_res = db_city.dfs("gambir", "kampus_ui")
    dij_res = db_city.dijkstra("gambir", "kampus_ui")

    for res in (bfs_res, dfs_res, dij_res):
        print_algorithm_result(db_city, res)

    print("\n[ Kesimpulan Perbandingan ]")
    print(
        f"  * BFS memilih {bfs_res['hops']} langkah (transit paling sedikit), "
        f"total jarak {bfs_res['total_weight']:g} km."
    )
    print(
        f"  * DFS memilih {dfs_res['hops']} langkah (menelusuri cabang terdalam dulu), "
        f"total jarak {dfs_res['total_weight']:g} km."
    )
    print(
        f"  * Dijkstra memilih {dij_res['hops']} langkah dengan total jarak paling pendek "
        f"yaitu {dij_res['total_weight']:g} km."
    )

    db_social = load_preset("jejaring_sosial")
    print_header("DEMO REKOMENDASI 2-HOP (DATASET JEJARING MAHASISWA)")
    recs = db_social.recommend_connections("andi", relation="BERTEMAN")
    print("Rekomendasi teman baru untuk 'Andi' berdasarkan teman bersama (2-hop):")
    for item in recs:
        cand = item["node"]
        via = ", ".join(item["via"])
        print(
            f"  - {cand.properties.get('nama', cand.id)} ({cand.id}) | "
            f"Mutual: {item['mutual_count']} (lewat: {via})"
        )


def interactive_menu() -> None:
    current_key = "kota_transportasi"
    db = load_preset(current_key)

    while True:
        print_header(f"MINI GRAPH DATABASE CLI | Dataset: {PRESETS[current_key]['title']}")
        print("1. Jalankan Demo Lengkap (Rekomendasi Awal)")
        print("2. Lihat Semua Node & Edge")
        print("3. Query Graph DB (Filter Label / Pola Relasi)")
        print("4. Jalankan Algoritma (BFS / DFS / Dijkstra)")
        print("5. Bandingkan BFS vs DFS vs Dijkstra")
        print("6. Rekomendasi Koneksi 2-Hop")
        print("7. Tambah Node atau Edge Baru")
        print("8. Ganti Dataset Contoh")
        print("9. Simpan / Muat Database ke File JSON")
        print("0. Keluar")

        choice = input("\nPilih menu (0-9): ").strip()

        try:
            if choice == "0":
                print("Program selesai. Terima kasih!")
                break
            elif choice == "1":
                run_demo()
            elif choice == "2":
                print_graph_summary(db)
            elif choice == "3":
                label = input("Filter Label Node (kosongkan jika semua): ").strip() or None
                rel = input("Filter Tipe Relasi (kosongkan jika tidak cek pola): ").strip() or None
                if rel:
                    matches = db.match_pattern(source_label=label, relation=rel)
                    print(f"\nDitemukan {len(matches)} relasi:")
                    for m in matches:
                        print(
                            f"  - ({m['source'].id}:{m['source'].label}) "
                            f"-[{m['edge'].relation}, {m['edge'].weight:g}]-> "
                            f"({m['target'].id}:{m['target'].label})"
                        )
                else:
                    nodes = db.find_nodes(label=label)
                    print(f"\nDitemukan {len(nodes)} simpul:")
                    for n in nodes:
                        print(f"  - {n.id} ({n.label}): {n.properties}")
            elif choice in {"4", "5"}:
                print("\nDaftar ID Node:", ", ".join(db.nodes.keys()))
                start = input("ID Node Awal   : ").strip()
                target = input("ID Node Tujuan : ").strip() or None
                if choice == "4":
                    algo = input("Algoritma (bfs/dfs/dijkstra): ").strip().lower()
                    if algo == "bfs":
                        res = db.bfs(start, target)
                    elif algo == "dfs":
                        res = db.dfs(start, target)
                    elif algo == "dijkstra":
                        res = db.dijkstra(start, target)
                    else:
                        print("Pilihan algoritma tidak dikenal.")
                        continue
                    print_algorithm_result(db, res)
                    show_steps = input("\nTampilkan trace langkah demi langkah? (y/n): ").strip().lower()
                    if show_steps == "y":
                        for idx, step in enumerate(res["steps"], start=1):
                            print(f"  [{idx:02d}] {step['message']}")
                else:
                    if not target:
                        print("Isi ID Node Tujuan untuk membandingkan jalur.")
                        continue
                    for fn in (db.bfs, db.dfs, db.dijkstra):
                        print_algorithm_result(db, fn(start, target))
            elif choice == "6":
                print("\nDaftar ID Node:", ", ".join(db.nodes.keys()))
                nid = input("ID Node yang ingin dicari rekomendasinya: ").strip()
                rel = input("Filter Relasi (kosongkan jika semua): ").strip() or None
                recs = db.recommend_connections(nid, relation=rel)
                if not recs:
                    print("Tidak ada rekomendasi 2-hop ditemukan.")
                else:
                    for item in recs:
                        print(
                            f"  - {item['node'].id} | mutual={item['mutual_count']} "
                            f"| via={', '.join(item['via'])}"
                        )
            elif choice == "7":
                sub = input("Tambah [1] Node atau [2] Edge? ").strip()
                if sub == "1":
                    nid = input("ID Node baru (tanpa spasi, mis. bandung): ").strip()
                    label = input("Label (mis. Stasiun/Mahasiswa): ").strip()
                    nama = input("Nama tampilan: ").strip()
                    db.add_node(nid, label, {"nama": nama or nid}, x=420, y=260)
                    print(f"Node '{nid}' berhasil ditambahkan.")
                elif sub == "2":
                    src = input("Node Asal   : ").strip()
                    dst = input("Node Tujuan : ").strip()
                    rel = input("Tipe Relasi : ").strip()
                    w = float(input("Bobot angka : ").strip() or "1")
                    bidir = input("Dua arah? (y/n): ").strip().lower() == "y"
                    db.add_edge(src, dst, rel, weight=w, bidirectional=bidir)
                    print("Relasi berhasil ditambahkan.")
            elif choice == "8":
                print("\nDataset tersedia:")
                keys = list(PRESETS.keys())
                for i, k in enumerate(keys, start=1):
                    print(f"  {i}. {k} - {PRESETS[k]['title']}")
                idx = int(input("Pilih nomor dataset: ").strip()) - 1
                if 0 <= idx < len(keys):
                    current_key = keys[idx]
                    db = load_preset(current_key)
                    print(f"Berhasil beralih ke dataset '{PRESETS[current_key]['title']}'.")
            elif choice == "9":
                action = input("[1] Simpan ke JSON atau [2] Muat dari JSON? ").strip()
                file_path = Path(
                    input("Nama file (default: graph_backup.json): ").strip()
                    or "graph_backup.json"
                )
                if action == "1":
                    db.save_to_file(file_path)
                    print(f"Database tersimpan di '{file_path}'.")
                elif action == "2":
                    db = GraphDatabase.load_from_file(file_path)
                    print(f"Database dimuat dari '{file_path}'.")
            else:
                print("Pilihan tidak valid.")
        except Exception as exc:
            print(f"\n[Error] {exc}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Mini Graph Database & Algoritma Graf (BFS, DFS, Dijkstra)"
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Langsung jalankan demo otomatis tanpa menu interaktif.",
    )
    args = parser.parse_args()

    if args.demo or not sys.stdin.isatty():
        run_demo()
    else:
        interactive_menu()


if __name__ == "__main__":
    main()
