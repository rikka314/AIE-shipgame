# -*- coding: utf-8 -*-
"""Game service that adapts domain models to API data."""
from __future__ import annotations
from typing import Any, Dict, List

from src.config.constants import PORT_CONFIG


def list_ports() -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    for p in PORT_CONFIG:
        items.append(
            {
                "id": p["name"],
                "name": p["name"],
                "type": p["type"],
                "country": p["country"],
                "x": p["pos"][0],
                "y": p["pos"][1],
                "desc": p.get("desc", ""),
            }
        )
    return items
