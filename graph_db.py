"""
Engine Graf & Algoritma Dijkstra (Pure Python)
--------------------------------------------
Implementasi sederhana dan terfokus untuk memodelkan graf berbobot
serta mencari rute terpendek menggunakan Algoritma Dijkstra lengkap dengan
rekaman langkah demi langkah untuk kebutuhan simulasi dan pembelajaran.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import heapq
import json
import math
from pathlib import Path
from typing import Any


@dataclass
class Node:
    """Merepresentasikan titik (simpul) di dalam graf."""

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
            label=str(data.get("label", "Titik")),
            properties=dict(data.get("properties", {})),
            x=float(data.get("x", 0.0)),
            y=float(data.get("y", 0.0)),
        )


@dataclass
class Edge:
    """Merepresentasikan jalur penghubung berarah dan berbobot antar dua titik."""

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
            relation=str(data.get("relation", "JALUR")),
            weight=float(data.get("weight", 1.0)),
            properties=dict(data.get("properties", {})),
        )


class GraphDatabase:
    """
    Penyimpanan graf berbasis daftar tetangga (Adjacency List)
    yang difokuskan untuk simulasi rute terpendek Algoritma Dijkstra.
    """

    def __init__(self, name: str = "Peta Graf", unit: str = "") -> None:
        self.name = name
        self.unit = unit
        self.nodes: dict[str, Node] = {}
        self.adjacency: dict[str, list[Edge]] = {}

    # ------------------------------------------------------------------
    # Kelola Titik & Jalur
    # ------------------------------------------------------------------

    def add_node(
        self,
        node_id: str,
        label: str = "Titik",
        properties: dict[str, Any] | None = None,
        x: float = 0.0,
        y: float = 0.0,
    ) -> Node:
        clean_id = node_id.strip()
        clean_label = label.strip() or "Titik"
        if not clean_id:
            raise ValueError("Nama atau kode titik tidak boleh kosong.")
        if clean_id in self.nodes:
            raise ValueError(f"Titik '{clean_id}' sudah ada di peta.")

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

    def delete_node(self, node_id: str) -> None:
        if node_id not in self.nodes:
            raise KeyError(f"Titik '{node_id}' tidak ditemukan.")

        del self.nodes[node_id]
        del self.adjacency[node_id]

        for src_id, edges in self.adjacency.items():
            self.adjacency[src_id] = [e for e in edges if e.target != node_id]

    def add_edge(
        self,
        source: str,
        target: str,
        relation: str = "JALUR",
        weight: float = 1.0,
        properties: dict[str, Any] | None = None,
        bidirectional: bool = False,
    ) -> list[Edge]:
        if source not in self.nodes:
            raise KeyError(f"Titik asal '{source}' tidak ditemukan.")
        if target not in self.nodes:
            raise KeyError(f"Titik tujuan '{target}' tidak ditemukan.")

        clean_rel = relation.strip() or "JALUR"
        numeric_weight = float(weight)
        if math.isnan(numeric_weight) or math.isinf(numeric_weight):
            raise ValueError("Jarak atau bobot harus berupa angka yang valid.")
        if numeric_weight < 0:
            raise ValueError(
                "Algoritma Dijkstra tidak menerima jarak atau bobot bernilai negatif."
            )

        pairs = [(source, target)]
        if bidirectional and source != target:
            pairs.append((target, source))

        for src, dst in pairs:
            for existing in self.adjacency[src]:
                if existing.target == dst and existing.relation == clean_rel:
                    raise ValueError(
                        f"Jalur dari '{self._display_name(src)}' ke "
                        f"'{self._display_name(dst)}' sudah ada."
                    )

        created: list[Edge] = []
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

    def update_edge_weight(
        self,
        source: str,
        target: str,
        weight: float,
        relation: str | None = None,
        bidirectional: bool = True,
    ) -> int:
        if source not in self.nodes or target not in self.nodes:
            raise KeyError("Titik asal atau tujuan tidak ditemukan.")

        numeric_weight = float(weight)
        if math.isnan(numeric_weight) or math.isinf(numeric_weight):
            raise ValueError("Jarak atau bobot harus berupa angka yang valid.")
        if numeric_weight < 0:
            raise ValueError(
                "Algoritma Dijkstra tidak menerima jarak atau bobot bernilai negatif."
            )

        pairs = [(source, target)]
        if bidirectional and source != target:
            pairs.append((target, source))

        updated = 0
        for src, dst in pairs:
            for edge in self.adjacency[src]:
                if edge.target == dst and (relation is None or edge.relation == relation):
                    edge.weight = numeric_weight
                    updated += 1
        return updated

    def delete_edge(
        self,
        source: str,
        target: str,
        relation: str | None = None,
        bidirectional: bool = False,
    ) -> int:
        if source not in self.nodes or target not in self.nodes:
            raise KeyError("Titik asal atau tujuan tidak ditemukan.")

        pairs = [(source, target)]
        if bidirectional and source != target:
            pairs.append((target, source))

        removed = 0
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

    def get_neighbors(self, node_id: str) -> list[Edge]:
        if node_id not in self.nodes:
            raise KeyError(f"Titik '{node_id}' tidak ditemukan.")
        return list(self.adjacency[node_id])

    def all_edges(self) -> list[Edge]:
        edges: list[Edge] = []
        for edge_list in self.adjacency.values():
            edges.extend(edge_list)
        return edges

    # ------------------------------------------------------------------
    # Utilitas Format & Rekonstruksi Jalur
    # ------------------------------------------------------------------

    def _display_name(self, node_id: str) -> str:
        node = self.nodes[node_id]
        return str(node.properties.get("nama", node.id))

    def _format_weight(self, value: float) -> str:
        text = f"{int(value)}" if float(value).is_integer() else f"{round(value, 2):g}"
        return f"{text} {self.unit}".strip() if self.unit else text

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

    # ------------------------------------------------------------------
    # Algoritma Inti: Dijkstra
    # ------------------------------------------------------------------

    def dijkstra(
        self,
        start_id: str,
        target_id: str | None = None,
    ) -> dict[str, Any]:
        """
        Menjalankan Algoritma Dijkstra untuk mencari rute dengan total jarak
        (bobot) paling kecil dari `start_id` ke `target_id` (atau ke semua titik).
        Setiap langkah direkam agar mudah dipelajari dan disimulasikan.
        """
        if start_id not in self.nodes:
            raise KeyError(f"Titik awal '{start_id}' tidak ditemukan.")
        if target_id is not None and target_id not in self.nodes:
            raise KeyError(f"Titik tujuan '{target_id}' tidak ditemukan.")

        for edge in self.all_edges():
            if edge.weight < 0:
                raise ValueError(
                    f"Algoritma Dijkstra tidak mendukung jarak negatif "
                    f"({self._display_name(edge.source)} -> {self._display_name(edge.target)}: {edge.weight})."
                )

        distances: dict[str, float] = {nid: float("inf") for nid in self.nodes}
        distances[start_id] = 0.0
        previous: dict[str, str | None] = {nid: None for nid in self.nodes}
        settled: set[str] = set()
        order: list[str] = []
        pq: list[tuple[float, str]] = [(0.0, start_id)]
        steps: list[dict[str, Any]] = []
        found = target_id is None

        def _snap_distances() -> dict[str, float | None]:
            return {
                nid: (None if math.isinf(dist) else round(dist, 4))
                for nid, dist in distances.items()
            }

        def _snap_previous() -> dict[str, str | None]:
            return dict(previous)

        def _snap_candidates() -> list[dict[str, Any]]:
            # Ambil hanya entri terbaru yang belum terkunci dan cocok dengan jarak terbaiknya
            seen: set[str] = set()
            items: list[dict[str, Any]] = []
            for dist, nid in sorted(pq):
                if nid in settled or nid in seen or dist != distances[nid]:
                    continue
                seen.add(nid)
                items.append(
                    {
                        "id": nid,
                        "name": self._display_name(nid),
                        "distance": round(dist, 4),
                    }
                )
            return items

        def _record(
            action: str,
            action_label: str,
            current: str | None,
            updated_node: str | None,
            active_edge: list[str] | None,
            edge_outcome: str | None,
            message: str,
        ) -> None:
            steps.append(
                {
                    "action": action,
                    "action_label": action_label,
                    "current": current,
                    "updated_node": updated_node,
                    "active_edge": active_edge,
                    "edge_outcome": edge_outcome,
                    "candidates": _snap_candidates(),
                    "settled": sorted(settled),
                    "order": list(order),
                    "distances": _snap_distances(),
                    "parents": _snap_previous(),
                    "message": message,
                }
            )

        _record(
            action="init",
            action_label="Mulai",
            current=start_id,
            updated_node=start_id,
            active_edge=None,
            edge_outcome=None,
            message=(
                f"Mulai dari '{self._display_name(start_id)}' dengan jarak awal "
                f"{self._format_weight(0)}. Titik lainnya masih dianggap tak terhingga (∞)."
            ),
        )

        while pq:
            curr_dist, current = heapq.heappop(pq)
            if current in settled or curr_dist > distances[current]:
                continue

            settled.add(current)
            order.append(current)

            _record(
                action="visit",
                action_label="Kunci Terdekat",
                current=current,
                updated_node=current,
                active_edge=None,
                edge_outcome=None,
                message=(
                    f"Pilih '{self._display_name(current)}' karena punya jarak sementara "
                    f"terkecil ({self._format_weight(curr_dist)}), lalu tandai selesai."
                ),
            )

            if target_id is not None and current == target_id:
                found = True
                _record(
                    action="found",
                    action_label="Tujuan Tercapai",
                    current=current,
                    updated_node=current,
                    active_edge=None,
                    edge_outcome=None,
                    message=(
                        f"Titik tujuan '{self._display_name(target_id)}' selesai diperiksa! "
                        f"Rute terpendek ditemukan dengan total {self._format_weight(curr_dist)}."
                    ),
                )
                break

            for edge in self.get_neighbors(current):
                nxt = edge.target
                if nxt in settled:
                    continue

                candidate_dist = curr_dist + edge.weight
                if candidate_dist < distances[nxt]:
                    old_text = (
                        "∞"
                        if math.isinf(distances[nxt])
                        else self._format_weight(distances[nxt])
                    )
                    distances[nxt] = candidate_dist
                    previous[nxt] = current
                    heapq.heappush(pq, (candidate_dist, nxt))
                    _record(
                        action="relax",
                        action_label="Perbarui Jarak",
                        current=current,
                        updated_node=nxt,
                        active_edge=[current, nxt],
                        edge_outcome="improved",
                        message=(
                            f"Cek jalur ke '{self._display_name(nxt)}': "
                            f"{round(curr_dist, 2):g} + {round(edge.weight, 2):g} = "
                            f"{self._format_weight(candidate_dist)}. Lebih dekat dari "
                            f"{old_text}, jarak diperbarui!"
                        ),
                    )
                else:
                    _record(
                        action="no_relax",
                        action_label="Lewati",
                        current=current,
                        updated_node=nxt,
                        active_edge=[current, nxt],
                        edge_outcome="ignored",
                        message=(
                            f"Cek jalur ke '{self._display_name(nxt)}': "
                            f"{round(curr_dist, 2):g} + {round(edge.weight, 2):g} = "
                            f"{self._format_weight(candidate_dist)}. Tidak lebih dekat dari "
                            f"{self._format_weight(distances[nxt])}, biarkan catatan lama."
                        ),
                    )

        path = (
            self._reconstruct_path(previous, target_id)
            if target_id is not None and found
            else []
        )
        total_weight = (
            round(distances[target_id], 4)
            if target_id is not None and found
            else None
        )

        if target_id is not None and not found:
            _record(
                action="not_found",
                action_label="Tidak Terjangkau",
                current=None,
                updated_node=None,
                active_edge=None,
                edge_outcome=None,
                message=(
                    f"Seluruh jalur sudah diperiksa, tetapi tidak ada jalan dari "
                    f"'{self._display_name(start_id)}' menuju '{self._display_name(target_id)}'."
                ),
            )

        return {
            "algorithm": "Dijkstra",
            "unit": self.unit,
            "start": start_id,
            "target": target_id,
            "found": found,
            "order": order,
            "path": path,
            "hops": max(0, len(path) - 1) if path else None,
            "total_weight": total_weight,
            "distances": _snap_distances(),
            "steps": steps,
        }

    # ------------------------------------------------------------------
    # Simpan & Muat JSON
    # ------------------------------------------------------------------

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "unit": self.unit,
            "nodes": [node.to_dict() for node in self.nodes.values()],
            "edges": [edge.to_dict() for edge in self.all_edges()],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> GraphDatabase:
        db = cls(
            name=str(data.get("name", "Peta Graf")),
            unit=str(data.get("unit", "")),
        )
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
