"""
Inti API HTTP untuk PyGraphDB Studio
------------------------------------
Digunakan bersama oleh:
1. `ui_app.py` (server lokal Python dengan state opsional di memori)
2. `api/index.py` (Vercel Python Serverless Function yang bersifat stateless)

Mendukung pengiriman objek `graph` dari browser pada setiap request POST agar
penambahan/penghapusan simpul, perubahan posisi, dan pergantian dataset tetap
konsisten di lingkungan serverless Vercel maupun lokal.
"""

from __future__ import annotations

from http import HTTPStatus
import threading
from typing import Any

from graph_db import GraphDatabase
from sample_data import PRESETS, load_preset


class LocalAppState:
    """State aktif GraphDatabase di memori untuk server lokal (`ui_app.py`)."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.preset_key = "kota_transportasi"
        self.db: GraphDatabase = load_preset(self.preset_key)


def build_snapshot(db: GraphDatabase, preset_key: str) -> dict[str, Any]:
    safe_preset = preset_key if preset_key in PRESETS else "kota_transportasi"
    labels = sorted({n.label for n in db.nodes.values()})
    relations = sorted({e.relation for e in db.all_edges()})
    return {
        "preset_key": safe_preset,
        "presets": {
            key: {
                "title": meta["title"],
                "description": meta["description"],
                "default_start": meta["default_start"],
                "default_target": meta["default_target"],
            }
            for key, meta in PRESETS.items()
        },
        "graph": db.to_dict(),
        "labels": labels,
        "relations": relations,
    }


def _resolve_db_and_preset(
    body: dict[str, Any], state: LocalAppState | None
) -> tuple[GraphDatabase, str]:
    preset_key = str(
        body.get("preset_key")
        or (state.preset_key if state is not None else "kota_transportasi")
    )
    if preset_key not in PRESETS:
        preset_key = "kota_transportasi"

    raw_graph = body.get("graph")
    if isinstance(raw_graph, dict) and isinstance(raw_graph.get("nodes"), list):
        return GraphDatabase.from_dict(raw_graph), preset_key

    if state is not None:
        return state.db, state.preset_key

    return load_preset(preset_key), preset_key


def _sync_local_state(
    state: LocalAppState | None, db: GraphDatabase, preset_key: str
) -> None:
    if state is not None:
        state.db = db
        state.preset_key = preset_key


def handle_api_get(
    path: str, state: LocalAppState | None = None
) -> tuple[int, Any]:
    if path == "/api/state":
        if state is not None:
            with state.lock:
                return HTTPStatus.OK, build_snapshot(state.db, state.preset_key)
        default_key = "kota_transportasi"
        return HTTPStatus.OK, build_snapshot(load_preset(default_key), default_key)

    if path == "/api/export":
        if state is not None:
            with state.lock:
                return HTTPStatus.OK, state.db.to_dict()
        return HTTPStatus.OK, load_preset("kota_transportasi").to_dict()

    return HTTPStatus.NOT_FOUND, {"error": "Endpoint tidak ditemukan."}


def handle_api_post(
    path: str, body: dict[str, Any], state: LocalAppState | None = None
) -> tuple[int, Any]:
    try:
        if state is not None:
            with state.lock:
                return _execute_post(path, body, state)
        return _execute_post(path, body, None)
    except (ValueError, KeyError) as exc:
        return HTTPStatus.BAD_REQUEST, {"error": str(exc)}


def _execute_post(
    path: str, body: dict[str, Any], state: LocalAppState | None
) -> tuple[int, Any]:
    if path == "/api/preset":
        key = str(body.get("preset_key", "kota_transportasi"))
        db = load_preset(key)
        _sync_local_state(state, db, key)
        return HTTPStatus.OK, build_snapshot(db, key)

    db, preset_key = _resolve_db_and_preset(body, state)

    if path == "/api/node":
        props = body.get("properties")
        if not isinstance(props, dict):
            props = {}
        nama = str(body.get("nama", "")).strip()
        if nama and "nama" not in props:
            props["nama"] = nama
        kota = str(body.get("kota", "")).strip()
        if kota and "kota" not in props:
            props["kota"] = kota

        db.add_node(
            node_id=str(body.get("id", "")),
            label=str(body.get("label", "")),
            properties=props,
            x=float(body.get("x", 420)),
            y=float(body.get("y", 260)),
        )
        _sync_local_state(state, db, preset_key)
        return HTTPStatus.OK, build_snapshot(db, preset_key)

    if path == "/api/node/position":
        nid = str(body.get("id", ""))
        if nid in db.nodes:
            db.nodes[nid].x = float(body.get("x", db.nodes[nid].x))
            db.nodes[nid].y = float(body.get("y", db.nodes[nid].y))
            _sync_local_state(state, db, preset_key)
        return HTTPStatus.OK, {"ok": True}

    if path == "/api/node/delete":
        db.delete_node(str(body.get("id", "")))
        _sync_local_state(state, db, preset_key)
        return HTTPStatus.OK, build_snapshot(db, preset_key)

    if path == "/api/edge":
        db.add_edge(
            source=str(body.get("source", "")),
            target=str(body.get("target", "")),
            relation=str(body.get("relation", "")),
            weight=float(body.get("weight", 1)),
            bidirectional=bool(body.get("bidirectional", False)),
        )
        _sync_local_state(state, db, preset_key)
        return HTTPStatus.OK, build_snapshot(db, preset_key)

    if path == "/api/edge/delete":
        db.delete_edge(
            source=str(body.get("source", "")),
            target=str(body.get("target", "")),
            relation=body.get("relation") or None,
            bidirectional=bool(body.get("bidirectional", False)),
        )
        _sync_local_state(state, db, preset_key)
        return HTTPStatus.OK, build_snapshot(db, preset_key)

    if path == "/api/algorithm":
        algo = str(body.get("algorithm", "bfs")).lower()
        start = str(body.get("start", ""))
        target = body.get("target") or None
        relation = body.get("relation") or None

        if algo == "bfs":
            return HTTPStatus.OK, db.bfs(start, target, relation)
        if algo == "dfs":
            return HTTPStatus.OK, db.dfs(start, target, relation)
        if algo == "dijkstra":
            return HTTPStatus.OK, db.dijkstra(start, target, relation)
        return HTTPStatus.BAD_REQUEST, {"error": f"Algoritma '{algo}' tidak didukung."}

    if path == "/api/compare":
        start = str(body.get("start", ""))
        target = body.get("target") or None
        relation = body.get("relation") or None
        if not target:
            return HTTPStatus.BAD_REQUEST, {
                "error": "Pilih simpul tujuan untuk membandingkan algoritma."
            }

        results = []
        for fn in (db.bfs, db.dfs, db.dijkstra):
            r = fn(start, target, relation)
            results.append(
                {
                    "algorithm": r["algorithm"],
                    "found": r["found"],
                    "path": r["path"],
                    "hops": r["hops"],
                    "total_weight": r["total_weight"],
                    "visited_count": len(r["order"]),
                    "order": r["order"],
                }
            )
        return HTTPStatus.OK, {"comparisons": results}

    if path == "/api/query":
        mode = str(body.get("mode", "find_nodes"))
        if mode == "find_nodes":
            label = (body.get("label") or "").strip() or None
            prop_key = (body.get("prop_key") or "").strip()
            prop_val = (body.get("prop_val") or "").strip()
            filters = {prop_key: prop_val} if prop_key and prop_val else {}
            nodes = db.find_nodes(label=label, **filters)

            label_part = f":{label}" if label else ""
            where_part = (
                f" WHERE n.{prop_key} CONTAINS '{prop_val}'" if filters else ""
            )
            cypher = f"MATCH (n{label_part}){where_part} RETURN n"
            return HTTPStatus.OK, {
                "mode": mode,
                "cypher": cypher,
                "matched_nodes": [n.id for n in nodes],
                "matched_edges": [],
                "rows": [n.to_dict() for n in nodes],
            }

        if mode == "match_pattern":
            src_label = (body.get("source_label") or "").strip() or None
            rel = (body.get("relation") or "").strip() or None
            dst_label = (body.get("target_label") or "").strip() or None
            matches = db.match_pattern(
                source_label=src_label,
                relation=rel,
                target_label=dst_label,
            )
            a_part = f":{src_label}" if src_label else ""
            r_part = f":{rel}" if rel else ""
            b_part = f":{dst_label}" if dst_label else ""
            cypher = f"MATCH (a{a_part})-[r{r_part}]->(b{b_part}) RETURN a, r, b"
            matched_nodes = sorted(
                {m["source"].id for m in matches}
                | {m["target"].id for m in matches}
            )
            matched_edges = [
                [m["edge"].source, m["edge"].target, m["edge"].relation]
                for m in matches
            ]
            rows = [
                {
                    "source": m["source"].to_dict(),
                    "edge": m["edge"].to_dict(),
                    "target": m["target"].to_dict(),
                }
                for m in matches
            ]
            return HTTPStatus.OK, {
                "mode": mode,
                "cypher": cypher,
                "matched_nodes": matched_nodes,
                "matched_edges": matched_edges,
                "rows": rows,
            }

        if mode == "recommend":
            nid = str(body.get("node_id", "")).strip()
            rel = (body.get("relation") or "").strip() or None
            recs = db.recommend_connections(nid, relation=rel)
            r_part = f":{rel}" if rel else ""
            cypher = (
                f"MATCH (u {{id:'{nid}'}})-[{r_part}]->(mid)-[{r_part}]->(cand) "
                f"WHERE NOT (u)-[{r_part}]->(cand) AND u <> cand "
                f"RETURN cand, COUNT(DISTINCT mid) AS mutual"
            )
            bridge_nodes = {mid for r in recs for mid in r["via"]}
            cand_nodes = {r["node"].id for r in recs}
            matched_nodes = sorted({nid} | bridge_nodes | cand_nodes)

            matched_edges_set: set[tuple[str, str, str]] = set()
            for r in recs:
                cand_id = r["node"].id
                for mid in r["via"]:
                    for e1 in db.get_neighbors(nid, rel):
                        if e1.target == mid:
                            matched_edges_set.add((e1.source, e1.target, e1.relation))
                    for e2 in db.get_neighbors(mid, rel):
                        if e2.target == cand_id:
                            matched_edges_set.add((e2.source, e2.target, e2.relation))

            rows = [
                {
                    "node": r["node"].to_dict(),
                    "mutual_count": r["mutual_count"],
                    "via": r["via"],
                }
                for r in recs
            ]
            return HTTPStatus.OK, {
                "mode": mode,
                "cypher": cypher,
                "source_node": nid,
                "matched_nodes": matched_nodes,
                "matched_edges": [list(item) for item in sorted(matched_edges_set)],
                "rows": rows,
            }

        return HTTPStatus.BAD_REQUEST, {"error": f"Mode query '{mode}' tidak dikenal."}

    if path == "/api/import":
        graph_data = body.get("graph")
        if not isinstance(graph_data, dict):
            raise ValueError("Payload JSON harus memiliki objek 'graph'.")
        imported = GraphDatabase.from_dict(graph_data)
        _sync_local_state(state, imported, preset_key)
        return HTTPStatus.OK, build_snapshot(imported, preset_key)

    return HTTPStatus.NOT_FOUND, {"error": "Endpoint tidak ditemukan."}
