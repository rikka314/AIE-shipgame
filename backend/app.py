# -*- coding: utf-8 -*-
"""Flask backend application for ShipGame web layer."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

from flask import Flask, jsonify, render_template
from flask_cors import CORS

from src.config.constants import PORT_CONFIG

BASE_DIR = Path(__file__).resolve().parents[1]
TEMPLATES_DIR = BASE_DIR / "frontend" / "templates"
STATIC_DIR = BASE_DIR / "frontend" / "static"

app = Flask(
    __name__,
    template_folder=str(TEMPLATES_DIR),
    static_folder=str(STATIC_DIR),
    static_url_path="/static",
)
CORS(app)


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.get("/api/ports")
def list_ports() -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    for p in PORT_CONFIG:
        items.append(
            {
                "name": p["name"],
                "type": p["type"],
                "country": p["country"],
                "x": p["pos"][0],
                "y": p["pos"][1],
                "desc": p.get("desc", ""),
            }
        )
    return jsonify(items)


@app.get("/")
def index() -> str:
    return render_template("index.html")


if __name__ == "__main__":  # pragma: no cover
    app.run(host="0.0.0.0", port=8000, debug=True)
