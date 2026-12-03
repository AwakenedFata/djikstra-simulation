"""
Inti API HTTP untuk Simulasi Rute Dijkstra
-----------------------------------------
Digunakan bersama oleh `ui_app.py` (server lokal) dan `api/index.py` (Vercel).
"""

from __future__ import annotations

from http import HTTPStatus
import re
import threading
from typing import Any

from graph_db import GraphDatabase
from sample_data import PRESETS, load_preset


class LocalAppState:
    """Menyimpan state graf aktif saat dijalankan di server lokal."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.preset_key = "dasar_5_titik"
        self.db: GraphDatabase = load_preset(self.preset_key)


def build_snapshot(db: GraphDatabase, preset_key: str) -> dict[str, Any]:
    safe_preset = preset_key if preset_key in PRESETS else "dasar_5_titik"
    return {
        "preset_key": safe_preset,
        "presets": {
            key: {
                "title": meta["title"],
                "description": meta["description"],
                "unit": meta.get("unit", ""),
                "default_start": meta["default_start"],
                "default_target": meta["default_target"],
            }
            for key, meta in PRESETS.items()
        },
        "graph": db.to_dict(),
    }


def _slugify_node_id(name: str, existing_ids: set[str]) -> str:
    base = re.sub(r"[^a-zA-Z0-9]+", "_", name.strip().lower()).strip("_") or "titik"
    candidate = base
    suffix = 2
    while candidate in existing_ids:
        candidate = f"{base}_{suffix}"
        suffix += 1
    return candidate


def _resolve_db_and_preset(
    body: dict[str, Any], state: LocalAppState | None
) -> tuple[GraphDatabase, str]:
    preset_key = str(
        body.get("preset_key")
        or (state.preset_key if state is not None else "dasar_5_titik")
    )
    if preset_key not in PRESETS:
        preset_key = "dasar_5_titik"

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
        default_key = "dasar_5_titik"
        return HTTPStatus.OK, build_snapshot(load_preset(default_key), default_key)

    return HTTPStatus.NOT_FOUND, {"error": "Layanan tidak ditemukan."}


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
        key = str(body.get("preset_key", "dasar_5_titik"))
        db = load_preset(key)
        _sync_local_state(state, db, key)
        return HTTPStatus.OK, build_snapshot(db, key)

    db, preset_key = _resolve_db_and_preset(body, state)

    if path == "/api/node":
        nama = str(body.get("nama", "")).strip()
        if not nama:
            raise ValueError("Nama titik tidak boleh kosong.")
        node_id = str(body.get("id", "")).strip() or _slugify_node_id(
            nama, set(db.nodes.keys())
        )
        label = str(body.get("label", "Titik")).strip() or "Titik"
        db.add_node(
            node_id=node_id,
            label=label,
            properties={"nama": nama},
            x=float(body.get("x", 420)),
            y=float(body.get("y", 230)),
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
            relation="JALUR",
            weight=float(body.get("weight", 1)),
            bidirectional=bool(body.get("bidirectional", True)),
        )
        _sync_local_state(state, db, preset_key)
        return HTTPStatus.OK, build_snapshot(db, preset_key)

    if path == "/api/edge/update":
        db.update_edge_weight(
            source=str(body.get("source", "")),
            target=str(body.get("target", "")),
            weight=float(body.get("weight", 1)),
            bidirectional=bool(body.get("bidirectional", True)),
        )
        _sync_local_state(state, db, preset_key)
        return HTTPStatus.OK, build_snapshot(db, preset_key)

    if path == "/api/edge/delete":
        db.delete_edge(
            source=str(body.get("source", "")),
            target=str(body.get("target", "")),
            relation=body.get("relation") or None,
            bidirectional=bool(body.get("bidirectional", True)),
        )
        _sync_local_state(state, db, preset_key)
        return HTTPStatus.OK, build_snapshot(db, preset_key)

    if path == "/api/dijkstra":
        start = str(body.get("start", ""))
        target = body.get("target") or None
        return HTTPStatus.OK, db.dijkstra(start, target)

    return HTTPStatus.NOT_FOUND, {"error": "Layanan tidak ditemukan."}
