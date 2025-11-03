from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, Optional


@dataclass(frozen=True)
class ShipClassDef:
    """Single ship class definition."""

    ship_id: str
    name: str
    tier: int
    role: str
    cargo_capacity_vu: int
    speed_du_per_turn: float
    build_cost_ratio_c0: float
    maintenance_cost_per_turn: float
    start_unlocked: bool
    tags: tuple[str, ...]
    metadata: Dict[str, Any]


@dataclass(frozen=True)
class ShipCatalog:
    """Container for all ship classes."""

    version: str
    updated_at: str
    description: str
    classes: Dict[str, ShipClassDef]
    source: Optional[Path] = None

    def iter_classes(self) -> Iterable[ShipClassDef]:
        return self.classes.values()

    def get(self, ship_id: str) -> ShipClassDef:
        try:
            return self.classes[ship_id]
        except KeyError as exc:
            raise KeyError(f"Ship class '{ship_id}' not found in catalog.") from exc


def load_ship_catalog(path: Optional[Path] = None) -> ShipCatalog:
    """Load ship class definitions from JSON."""
    target = path or Path(__file__).with_name("ship_catalog.json")
    with target.open("r", encoding="utf-8") as handle:
        raw = json.load(handle)

    version = str(raw.get("version", "0.0.0"))
    updated_at = raw.get("updated_at", "")
    description = raw.get("description", "")

    classes_payload = raw.get("classes", [])
    classes: Dict[str, ShipClassDef] = {}
    for entry in classes_payload:
        ship_id = entry["id"]
        ship_class = ShipClassDef(
            ship_id=ship_id,
            name=entry.get("name", ship_id),
            tier=int(entry.get("tier", 1)),
            role=entry.get("role", ""),
            cargo_capacity_vu=int(entry.get("cargo_capacity_vu", 0)),
            speed_du_per_turn=float(entry.get("speed_du_per_turn", 0.0)),
            build_cost_ratio_c0=float(entry.get("build_cost_ratio_c0", 0.0)),
            maintenance_cost_per_turn=float(entry.get("maintenance_cost_per_turn", 0.0)),
            start_unlocked=bool(entry.get("start_unlocked", True)),
            tags=tuple(entry.get("tags", [])),
            metadata=dict(entry.get("metadata", {})),
        )
        classes[ship_id] = ship_class

    return ShipCatalog(
        version=version,
        updated_at=updated_at,
        description=description,
        classes=classes,
        source=target,
    )

