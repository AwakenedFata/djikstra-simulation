"""
Mini Graph Database & Algoritma Graf (Pure Python)
------------------------------------------------
Implementasi sederhana namun akurat dari model Property Graph menggunakan
struktur data Adjacency List, dilengkapi operasi CRUD, Query pola relasi,
rekomendasi koneksi 2-hop, serta algoritma BFS, DFS, dan Dijkstra.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
import heapq
import json
import math
from pathlib import Path
from typing import Any


@dataclass
class Node:
    """Merepresentasikan simpul (entitas) di dalam Graph Database."""

    id: str
    label: str
    properties: dict[str, Any] = field(default_factory=dict)
    x: float = 0.0
    y: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "label": self.label,
            "properties": dict(self.properties),
            "x": self.x,
            "y": self.y,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Node:
        return cls(
            id=str(data["id"]),
            label=str(data["label"]),
            properties=dict(data.get("properties", {})),
            x=float(data.get("x", 0.0)),
            y=float(data.get("y", 0.0)),
        )


@dataclass
class Edge:
    """Merepresentasikan sisi (relasi berarah & berbobot) antar dua simpul."""

    source: str
    target: str
    relation: str
    weight: float = 1.0
    properties: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "target": self.target,
            "relation": self.relation,
            "weight": self.weight,
            "properties": dict(self.properties),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Edge:
        return cls(
            source=str(data["source"]),
            target=str(data["target"]),
            relation=str(data["relation"]),
            weight=float(data.get("weight", 1.0)),
            properties=dict(data.get("properties", {})),
        )


class GraphDatabase:
    """
    Mini Graph Database berbasis Property Graph dan Adjacency List.

    - nodes: mapping node_id -> Node
    - adjacency: mapping source_id -> list[Edge] (semua relasi keluar dari node)
    """

    def __init__(self, name: str = "Mini Graph DB") -> None:
        self.name = name
        self.nodes: dict[str, Node] = {}
        self.adjacency: dict[str, list[Edge]] = {}

    # ------------------------------------------------------------------
    # Operasi CRUD (Create, Read, Update, Delete)
    # ------------------------------------------------------------------

    def add_node(
        self,
        node_id: str,
        label: str,
        properties: dict[str, Any] | None = None,
        x: float = 0.0,
        y: float = 0.0,
    ) -> Node:
        clean_id = node_id.strip()
        clean_label = label.strip()
        if not clean_id:
            raise ValueError("ID simpul tidak boleh kosong.")
        if not clean_label:
            raise ValueError("Label simpul tidak boleh kosong.")
        if clean_id in self.nodes:
            raise ValueError(f"Simpul dengan ID '{clean_id}' sudah ada.")

        node = Node(
            id=clean_id,
            label=clean_label,
            properties=dict(properties or {}),
            x=float(x),
            y=float(y),
        )
        self.nodes[clean_id] = node
        self.adjacency[clean_id] = []
        return node

    def update_node(
        self,
        node_id: str,
        label: str | None = None,
        properties: dict[str, Any] | None = None,
    ) -> Node:
        if node_id not in self.nodes:
            raise KeyError(f"Simpul '{node_id}' tidak ditemukan.")
        node = self.nodes[node_id]
        if label is not None:
            clean_label = label.strip()
            if not clean_label:
                raise ValueError("Label simpul tidak boleh kosong.")
            node.label = clean_label
        if properties is not None:
            node.properties.update(properties)
        return node

    def delete_node(self, node_id: str) -> None:
        if node_id not in self.nodes:
            raise KeyError(f"Simpul '{node_id}' tidak ditemukan.")

        del self.nodes[node_id]
        del self.adjacency[node_id]

        # Hapus seluruh edge dari simpul lain yang menunjuk ke simpul ini
        for src_id, edges in self.adjacency.items():
            self.adjacency[src_id] = [e for e in edges if e.target != node_id]

    def add_edge(
        self,
        source: str,
        target: str,
        relation: str,
        weight: float = 1.0,
        properties: dict[str, Any] | None = None,
        bidirectional: bool = False,
    ) -> list[Edge]:
        if source not in self.nodes:
            raise KeyError(f"Simpul asal '{source}' tidak ditemukan.")
        if target not in self.nodes:
            raise KeyError(f"Simpul tujuan '{target}' tidak ditemukan.")

        clean_rel = relation.strip()
        if not clean_rel:
            raise ValueError("Tipe relasi tidak boleh kosong.")

        numeric_weight = float(weight)
        if math.isnan(numeric_weight) or math.isinf(numeric_weight):
            raise ValueError("Bobot sisi harus berupa angka valid.")

        created: list[Edge] = []
        pairs = [(source, target)]
        if bidirectional and source != target:
            pairs.append((target, source))

        for src, dst in pairs:
            for existing in self.adjacency[src]:
                if existing.target == dst and existing.relation == clean_rel:
                    raise ValueError(
                        f"Relasi '{src} -[{clean_rel}]-> {dst}' sudah ada."
                    )

        for src, dst in pairs:
            edge = Edge(
                source=src,
                target=dst,
                relation=clean_rel,
                weight=numeric_weight,
                properties=dict(properties or {}),
            )
            self.adjacency[src].append(edge)
            created.append(edge)

        return created

    def delete_edge(
        self,
        source: str,
        target: str,
        relation: str | None = None,
        bidirectional: bool = False,
    ) -> int:
        if source not in self.nodes or target not in self.nodes:
            raise KeyError("Simpul asal atau tujuan tidak ditemukan.")

        removed = 0
        pairs = [(source, target)]
        if bidirectional and source != target:
            pairs.append((target, source))

        for src, dst in pairs:
            before = len(self.adjacency[src])
            self.adjacency[src] = [
                e
                for e in self.adjacency[src]
                if not (
                    e.target == dst
                    and (relation is None or e.relation == relation)
                )
            ]
            removed += before - len(self.adjacency[src])
        return removed

    def get_neighbors(
        self, node_id: str, relation: str | None = None
    ) -> list[Edge]:
        if node_id not in self.nodes:
            raise KeyError(f"Simpul '{node_id}' tidak ditemukan.")
        edges = self.adjacency[node_id]
        if relation:
            return [e for e in edges if e.relation == relation]
        return list(edges)

    def all_edges(self) -> list[Edge]:
        edges: list[Edge] = []
        for edge_list in self.adjacency.values():
            edges.extend(edge_list)
        return edges

    # ------------------------------------------------------------------
    # Query Graph Database
    # ------------------------------------------------------------------

    def find_nodes(
        self, label: str | None = None, **prop_filters: Any
    ) -> list[Node]:
        """Mencari simpul berdasarkan label dan/atau nilai properti."""
        results: list[Node] = []
        for node in self.nodes.values():
            if label and node.label.lower() != label.lower():
                continue
            matched = True
            for key, expected in prop_filters.items():
                if key not in node.properties:
                    matched = False
                    break
                actual = node.properties[key]
                if isinstance(actual, str) and isinstance(expected, str):
                    if expected.lower() not in actual.lower():
                        matched = False
                        break
                elif actual != expected:
                    matched = False
                    break
            if matched:
                results.append(node)
        return results

    def match_pattern(
        self,
        source_label: str | None = None,
        relation: str | None = None,
        target_label: str | None = None,
    ) -> list[dict[str, Any]]:
        """
        Pencarian pola graf ala Cypher:
        MATCH (a:source_label)-[r:relation]->(b:target_label) RETURN a, r, b
        """
        matches: list[dict[str, Any]] = []
        for src_id, edges in self.adjacency.items():
            src_node = self.nodes[src_id]
            if source_label and src_node.label.lower() != source_label.lower():
                continue
            for edge in edges:
                if relation and edge.relation.lower() != relation.lower():
                    continue
                dst_node = self.nodes[edge.target]
                if target_label and dst_node.label.lower() != target_label.lower():
                    continue
                matches.append(
                    {
                        "source": src_node,
                        "edge": edge,
                        "target": dst_node,
                    }
                )
        return matches

    def recommend_connections(
        self, node_id: str, relation: str | None = None
    ) -> list[dict[str, Any]]:
        """
        Rekomendasi koneksi 2-hop (teman dari teman / simpul perantara):
        Mencari simpul yang belum terhubung langsung dari node_id, namun
        terhubung melalui minimal satu tetangga perantara.
        """
        if node_id not in self.nodes:
            raise KeyError(f"Simpul '{node_id}' tidak ditemukan.")

        direct_targets = {e.target for e in self.get_neighbors(node_id, relation)}
        via_map: dict[str, list[str]] = {}

        for first_hop in self.get_neighbors(node_id, relation):
            mid_id = first_hop.target
            for second_hop in self.get_neighbors(mid_id, relation):
                candidate = second_hop.target
                if candidate == node_id or candidate in direct_targets:
                    continue
                via_map.setdefault(candidate, [])
                if mid_id not in via_map[candidate]:
                    via_map[candidate].append(mid_id)

        recommendations = [
            {
                "node": self.nodes[cand_id],
                "mutual_count": len(via_nodes),
                "via": via_nodes,
            }
            for cand_id, via_nodes in via_map.items()
        ]
        recommendations.sort(
            key=lambda item: (-item["mutual_count"], item["node"].id)
        )
        return recommendations

    # ------------------------------------------------------------------
    # Utilitas Rekonstruksi & Validasi
    # ------------------------------------------------------------------

    def _validate_endpoints(
        self, start_id: str, target_id: str | None
    ) -> None:
        if start_id not in self.nodes:
            raise KeyError(f"Simpul awal '{start_id}' tidak ditemukan.")
        if target_id is not None and target_id not in self.nodes:
            raise KeyError(f"Simpul tujuan '{target_id}' tidak ditemukan.")

    @staticmethod
    def _reconstruct_path(
        parent: dict[str, str | None], target_id: str
    ) -> list[str]:
        path: list[str] = []
        cursor: str | None = target_id
        while cursor is not None:
            path.append(cursor)
            cursor = parent.get(cursor)
        path.reverse()
        return path

    def _calculate_path_weight(
        self, path: list[str], relation: str | None = None
    ) -> float:
        if len(path) < 2:
            return 0.0
        total = 0.0
        for u, v in zip(path, path[1:]):
            matching = [
                e.weight for e in self.get_neighbors(u, relation) if e.target == v
            ]
            if not matching:
                return float("inf")
            total += min(matching)
        return total

    def _display_name(self, node_id: str) -> str:
        node = self.nodes[node_id]
        return str(node.properties.get("nama", node.id))

    # ------------------------------------------------------------------
    # Algoritma Inti Graf: BFS, DFS, Dijkstra
    # ------------------------------------------------------------------

    def bfs(
        self,
        start_id: str,
        target_id: str | None = None,
        relation: str | None = None,
    ) -> dict[str, Any]:
        """
        Breadth-First Search (BFS):
        Menelusuri graf melebar per tingkat menggunakan Queue (FIFO).
        Menjamin jumlah langkah (hop/transit) paling sedikit pada graf tak berbobot.
        """
        self._validate_endpoints(start_id, target_id)

        queue: deque[str] = deque([start_id])
        visited: set[str] = {start_id}
        parent: dict[str, str | None] = {start_id: None}
        order: list[str] = []
        steps: list[dict[str, Any]] = []
        found = target_id is None

        steps.append(
            {
                "action": "init",
                "current": start_id,
                "active_edge": None,
                "frontier": list(queue),
                "visited": list(visited),
                "order": list(order),
                "message": (
                    f"Inisialisasi BFS: masukkan '{self._display_name(start_id)}' "
                    f"ke dalam antrean (Queue)."
                ),
            }
        )

        while queue:
            current = queue.popleft()
            order.append(current)

            steps.append(
                {
                    "action": "visit",
                    "current": current,
                    "active_edge": None,
                    "frontier": list(queue),
                    "visited": sorted(visited),
                    "order": list(order),
                    "message": (
                        f"Ambil '{self._display_name(current)}' dari depan Queue "
                        f"dan tandai sudah dikunjungi."
                    ),
                }
            )

            if target_id is not None and current == target_id:
                found = True
                steps.append(
                    {
                        "action": "found",
                        "current": current,
                        "active_edge": None,
                        "frontier": list(queue),
                        "visited": sorted(visited),
                        "order": list(order),
                        "message": (
                            f"Tujuan '{self._display_name(target_id)}' ditemukan! "
                            f"Jalur dengan jumlah langkah terdikit berhasil didapat."
                        ),
                    }
                )
                break

            for edge in self.get_neighbors(current, relation):
                nxt = edge.target
                if nxt not in visited:
                    visited.add(nxt)
                    parent[nxt] = current
                    queue.append(nxt)
                    steps.append(
                        {
                            "action": "enqueue",
                            "current": current,
                            "active_edge": [current, nxt, edge.relation],
                            "frontier": list(queue),
                            "visited": sorted(visited),
                            "order": list(order),
                            "message": (
                                f"Tetangga '{self._display_name(nxt)}' belum dikunjungi; "
                                f"masukkan ke Queue lewat relasi {edge.relation}."
                            ),
                        }
                    )
                else:
                    steps.append(
                        {
                            "action": "skip",
                            "current": current,
                            "active_edge": [current, nxt, edge.relation],
                            "frontier": list(queue),
                            "visited": sorted(visited),
                            "order": list(order),
                            "message": (
                                f"Lewati '{self._display_name(nxt)}' karena sudah pernah "
                                f"masuk antrean/dikunjungi."
                            ),
                        }
                    )

        path = (
            self._reconstruct_path(parent, target_id)
            if target_id is not None and found
            else []
        )
        total_weight = (
            self._calculate_path_weight(path, relation) if path else None
        )

        if target_id is not None and not found:
            steps.append(
                {
                    "action": "not_found",
                    "current": None,
                    "active_edge": None,
                    "frontier": [],
                    "visited": sorted(visited),
                    "order": list(order),
                    "message": (
                        f"Antrean kosong: tidak ada jalur dari "
                        f"'{self._display_name(start_id)}' ke '{self._display_name(target_id)}'."
                    ),
                }
            )

        return {
            "algorithm": "BFS",
            "start": start_id,
            "target": target_id,
            "found": found,
            "order": order,
            "path": path,
            "hops": max(0, len(path) - 1) if path else None,
            "total_weight": total_weight,
            "steps": steps,
        }

    def dfs(
        self,
        start_id: str,
        target_id: str | None = None,
        relation: str | None = None,
    ) -> dict[str, Any]:
        """
        Depth-First Search (DFS):
        Menelusuri satu cabang sampai ke ujung terdalam sebelum mundur (backtrack).
        """
        self._validate_endpoints(start_id, target_id)

        visited: set[str] = set()
        parent: dict[str, str | None] = {start_id: None}
        order: list[str] = []
        call_stack: list[str] = []
        steps: list[dict[str, Any]] = []
        found = target_id is None

        steps.append(
            {
                "action": "init",
                "current": start_id,
                "active_edge": None,
                "frontier": [start_id],
                "visited": [],
                "order": [],
                "message": (
                    f"Inisialisasi DFS: mulai penelusuran mendalam dari "
                    f"'{self._display_name(start_id)}'."
                ),
            }
        )

        def _visit(current: str) -> None:
            nonlocal found
            if target_id is not None and found:
                return

            visited.add(current)
            order.append(current)
            call_stack.append(current)

            steps.append(
                {
                    "action": "visit",
                    "current": current,
                    "active_edge": None,
                    "frontier": list(call_stack),
                    "visited": sorted(visited),
                    "order": list(order),
                    "message": (
                        f"Kunjungi '{self._display_name(current)}' "
                        f"(kedalaman stack: {len(call_stack)})."
                    ),
                }
            )

            if target_id is not None and current == target_id:
                found = True
                steps.append(
                    {
                        "action": "found",
                        "current": current,
                        "active_edge": None,
                        "frontier": list(call_stack),
                        "visited": sorted(visited),
                        "order": list(order),
                        "message": (
                            f"Tujuan '{self._display_name(target_id)}' ditemukan "
                            f"pada penelusuran DFS!"
                        ),
                    }
                )
                call_stack.pop()
                return

            for edge in self.get_neighbors(current, relation):
                if target_id is not None and found:
                    break
                nxt = edge.target
                if nxt not in visited:
                    parent[nxt] = current
                    steps.append(
                        {
                            "action": "traverse",
                            "current": current,
                            "active_edge": [current, nxt, edge.relation],
                            "frontier": list(call_stack) + [nxt],
                            "visited": sorted(visited),
                            "order": list(order),
                            "message": (
                                f"Telusuri lebih dalam dari '{self._display_name(current)}' "
                                f"ke '{self._display_name(nxt)}' ({edge.relation})."
                            ),
                        }
                    )
                    _visit(nxt)
                else:
                    steps.append(
                        {
                            "action": "skip",
                            "current": current,
                            "active_edge": [current, nxt, edge.relation],
                            "frontier": list(call_stack),
                            "visited": sorted(visited),
                            "order": list(order),
                            "message": (
                                f"Lewati '{self._display_name(nxt)}' karena sudah dikunjungi "
                                f"(mencegah loop)."
                            ),
                        }
                    )

            popped = call_stack.pop()
            if not (target_id is not None and found) and call_stack:
                steps.append(
                    {
                        "action": "backtrack",
                        "current": call_stack[-1],
                        "active_edge": None,
                        "frontier": list(call_stack),
                        "visited": sorted(visited),
                        "order": list(order),
                        "message": (
                            f"Cabang '{self._display_name(popped)}' selesai; "
                            f"mundur (backtrack) ke '{self._display_name(call_stack[-1])}'."
                        ),
                    }
                )

        _visit(start_id)

        path = (
            self._reconstruct_path(parent, target_id)
            if target_id is not None and found
            else []
        )
        total_weight = (
            self._calculate_path_weight(path, relation) if path else None
        )

        if target_id is not None and not found:
            steps.append(
                {
                    "action": "not_found",
                    "current": None,
                    "active_edge": None,
                    "frontier": [],
                    "visited": sorted(visited),
                    "order": list(order),
                    "message": (
                        f"Seluruh cabang habis: tidak ada jalur dari "
                        f"'{self._display_name(start_id)}' ke '{self._display_name(target_id)}'."
                    ),
                }
            )

        return {
            "algorithm": "DFS",
            "start": start_id,
            "target": target_id,
            "found": found,
            "order": order,
            "path": path,
            "hops": max(0, len(path) - 1) if path else None,
            "total_weight": total_weight,
            "steps": steps,
        }

    def dijkstra(
        self,
        start_id: str,
        target_id: str | None = None,
        relation: str | None = None,
    ) -> dict[str, Any]:
        """
        Algoritma Dijkstra:
        Mencari jalur dengan total bobot (jarak/waktu/biaya) paling kecil
        menggunakan Min-Priority Queue (heapq). Semua bobot harus >= 0.
        """
        self._validate_endpoints(start_id, target_id)

        for edge in self.all_edges():
            if relation and edge.relation != relation:
                continue
            if edge.weight < 0:
                raise ValueError(
                    f"Algoritma Dijkstra tidak mendukung bobot negatif "
                    f"({edge.source} -> {edge.target}: {edge.weight})."
                )

        distances: dict[str, float] = {nid: float("inf") for nid in self.nodes}
        distances[start_id] = 0.0
        parent: dict[str, str | None] = {start_id: None}
        settled: set[str] = set()
        order: list[str] = []
        pq: list[tuple[float, str]] = [(0.0, start_id)]
        steps: list[dict[str, Any]] = []
        found = target_id is None

        def _format_distances() -> dict[str, float | None]:
            return {
                nid: (None if math.isinf(dist) else round(dist, 4))
                for nid, dist in distances.items()
            }

        def _format_pq() -> list[str]:
            return [
                f"{self._display_name(nid)} ({round(dist, 2)})"
                for dist, nid in sorted(pq)
                if nid not in settled and dist == distances[nid]
            ]

        steps.append(
            {
                "action": "init",
                "current": start_id,
                "active_edge": None,
                "frontier": _format_pq(),
                "visited": [],
                "order": [],
                "distances": _format_distances(),
                "message": (
                    f"Inisialisasi Dijkstra: jarak '{self._display_name(start_id)}' = 0, "
                    f"simpul lainnya = ∞."
                ),
            }
        )

        while pq:
            curr_dist, current = heapq.heappop(pq)
            if current in settled or curr_dist > distances[current]:
                continue

            settled.add(current)
            order.append(current)

            steps.append(
                {
                    "action": "visit",
                    "current": current,
                    "active_edge": None,
                    "frontier": _format_pq(),
                    "visited": sorted(settled),
                    "order": list(order),
                    "distances": _format_distances(),
                    "message": (
                        f"Kunci simpul '{self._display_name(current)}' dengan total "
                        f"bobot minimum {round(curr_dist, 2)}."
                    ),
                }
            )

            if target_id is not None and current == target_id:
                found = True
                steps.append(
                    {
                        "action": "found",
                        "current": current,
                        "active_edge": None,
                        "frontier": _format_pq(),
                        "visited": sorted(settled),
                        "order": list(order),
                        "distances": _format_distances(),
                        "message": (
                            f"Tujuan '{self._display_name(target_id)}' tercapai dengan "
                            f"total bobot optimal = {round(curr_dist, 2)}!"
                        ),
                    }
                )
                break

            for edge in self.get_neighbors(current, relation):
                nxt = edge.target
                if nxt in settled:
                    continue

                candidate_dist = curr_dist + edge.weight
                if candidate_dist < distances[nxt]:
                    old_text = (
                        "∞" if math.isinf(distances[nxt]) else str(round(distances[nxt], 2))
                    )
                    distances[nxt] = candidate_dist
                    parent[nxt] = current
                    heapq.heappush(pq, (candidate_dist, nxt))
                    steps.append(
                        {
                            "action": "relax",
                            "current": current,
                            "active_edge": [current, nxt, edge.relation],
                            "frontier": _format_pq(),
                            "visited": sorted(settled),
                            "order": list(order),
                            "distances": _format_distances(),
                            "message": (
                                f"Relaksasi '{self._display_name(nxt)}': "
                                f"{round(curr_dist, 2)} + {round(edge.weight, 2)} = "
                                f"{round(candidate_dist, 2)} < {old_text}, perbarui jarak!"
                            ),
                        }
                    )
                else:
                    steps.append(
                        {
                            "action": "no_relax",
                            "current": current,
                            "active_edge": [current, nxt, edge.relation],
                            "frontier": _format_pq(),
                            "visited": sorted(settled),
                            "order": list(order),
                            "distances": _format_distances(),
                            "message": (
                                f"Cek '{self._display_name(nxt)}': "
                                f"{round(candidate_dist, 2)} tidak lebih kecil dari "
                                f"{round(distances[nxt], 2)}, abaikan."
                            ),
                        }
                    )

        path = (
            self._reconstruct_path(parent, target_id)
            if target_id is not None and found
            else []
        )
        total_weight = (
            round(distances[target_id], 4)
            if target_id is not None and found
            else None
        )

        if target_id is not None and not found:
            steps.append(
                {
                    "action": "not_found",
                    "current": None,
                    "active_edge": None,
                    "frontier": [],
                    "visited": sorted(settled),
                    "order": list(order),
                    "distances": _format_distances(),
                    "message": (
                        f"Tidak ada jalur dari '{self._display_name(start_id)}' "
                        f"ke '{self._display_name(target_id)}'."
                    ),
                }
            )

        return {
            "algorithm": "Dijkstra",
            "start": start_id,
            "target": target_id,
            "found": found,
            "order": order,
            "path": path,
            "hops": max(0, len(path) - 1) if path else None,
            "total_weight": total_weight,
            "distances": _format_distances(),
            "steps": steps,
        }

    # ------------------------------------------------------------------
    # Serialisasi JSON (Simpan & Muat Database)
    # ------------------------------------------------------------------

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "nodes": [node.to_dict() for node in self.nodes.values()],
            "edges": [edge.to_dict() for edge in self.all_edges()],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> GraphDatabase:
        db = cls(name=str(data.get("name", "Mini Graph DB")))
        for raw_node in data.get("nodes", []):
            node = Node.from_dict(raw_node)
            db.nodes[node.id] = node
            db.adjacency[node.id] = []
        for raw_edge in data.get("edges", []):
            edge = Edge.from_dict(raw_edge)
            if edge.source in db.nodes and edge.target in db.nodes:
                db.adjacency[edge.source].append(edge)
        return db

    def save_to_file(self, path: str | Path) -> None:
        target_path = Path(path)
        target_path.write_text(
            json.dumps(self.to_dict(), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    @classmethod
    def load_from_file(cls, path: str | Path) -> GraphDatabase:
        source_path = Path(path)
        data = json.loads(source_path.read_text(encoding="utf-8"))
        return cls.from_dict(data)
