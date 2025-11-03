from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, Optional, Tuple


@dataclass(frozen=True)
class PortRecord:
    """Immutable port record supporting versioned catalogues."""

    port_id: str
    legacy_id: int
    names: Dict[str, str]
    port_type: int
    country: str
    position: Tuple[float, float]
    status: str
    effective_from: str
    effective_to: Optional[str]
    tags: Tuple[str, ...]
    notes: Optional[str]

    def as_dict(self) -> Dict[str, Any]:
        return {
            "port_id": self.port_id,
            "legacy_id": self.legacy_id,
            "names": self.names,
            "port_type": self.port_type,
            "country": self.country,
            "position": {"x": self.position[0], "y": self.position[1]},
            "status": self.status,
            "effective_from": self.effective_from,
            "effective_to": self.effective_to,
            "tags": list(self.tags),
            "notes": self.notes,
        }


@dataclass(frozen=True)
class PortCatalog:
    """Container describing all static ports for a given content version."""

    catalog_version: str
    description: str
    updated_at: str
    ports: Dict[str, PortRecord]
    change_log: Tuple[Dict[str, Any], ...]
    source: Optional[Path] = None

    def iter_ports(self) -> Iterable[PortRecord]:
        return self.ports.values()

    def get(self, port_id: str) -> PortRecord:
        try:
            return self.ports[port_id]
        except KeyError as exc:
            raise KeyError(f"Port '{port_id}' not found in catalog.") from exc

    def to_dict(self) -> Dict[str, Any]:
        return {
            "catalog_version": self.catalog_version,
            "description": self.description,
            "updated_at": self.updated_at,
            "ports": [record.as_dict() for record in self.iter_ports()],
            "change_log": list(self.change_log),
            "source": str(self.source) if self.source else None,
        }

    @classmethod
    def from_file(cls, path: Path) -> "PortCatalog":
        with path.open("r", encoding="utf-8") as handle:
            raw = json.load(handle)
        return cls._from_dict(raw, source=path)

    @classmethod
    def _from_dict(cls, raw: Dict[str, Any], *, source: Optional[Path] = None) -> "PortCatalog":
        version = str(raw.get("catalog_version", "0.0.0"))
        description = raw.get("description", "")
        updated_at = raw.get("updated_at", "")
        change_log = tuple(raw.get("change_log", []))

        ports_payload = raw.get("ports", [])
        ports: Dict[str, PortRecord] = {}
        for entry in ports_payload:
            port_id = entry["port_id"]
            legacy_id = int(entry.get("legacy_id", 0))
            names = dict(entry.get("names", {}))
            port_type = int(entry.get("port_type", 0))
            country = str(entry.get("country", ""))
            position_payload = entry.get("position", {})
            x = float(position_payload.get("x", 0.0))
            y = float(position_payload.get("y", 0.0))
            status = entry.get("status", "active")
            effective_from = entry.get("effective_from", version)
            effective_to = entry.get("effective_to")
            tags = tuple(entry.get("tags", ()))
            notes = entry.get("notes")
            record = PortRecord(
                port_id=port_id,
                legacy_id=legacy_id,
                names=names,
                port_type=port_type,
                country=country,
                position=(x, y),
                status=status,
                effective_from=effective_from,
                effective_to=effective_to,
                tags=tags,
                notes=notes,
            )
            ports[port_id] = record

        return cls(
            catalog_version=version,
            description=description,
            updated_at=updated_at,
            ports=ports,
            change_log=change_log,
            source=source,
        )


def load_default_port_catalog() -> PortCatalog:
    """Load the default world port catalogue."""
    default_path = Path(__file__).with_name("port_catalog.json")
    return PortCatalog.from_file(default_path)


@dataclass(frozen=True)
class PortEconomyProfile:
    """Port-level economic settings aligning with Section B design."""

    port_id: str
    free_dock_limit: int
    storage_capacity_vu: int
    base_workers: int
    foreign_storage_fee_multiplier: float
    legal_market_multiplier: float
    contraband_market_multiplier: float
    notes: Optional[str]

    def as_dict(self) -> Dict[str, Any]:
        return {
            "port_id": self.port_id,
            "free_dock_limit": self.free_dock_limit,
            "storage_capacity_vu": self.storage_capacity_vu,
            "base_workers": self.base_workers,
            "foreign_storage_fee_multiplier": self.foreign_storage_fee_multiplier,
            "legal_market_multiplier": self.legal_market_multiplier,
            "contraband_market_multiplier": self.contraband_market_multiplier,
            "notes": self.notes,
        }


@dataclass(frozen=True)
class PortEconomyConfig:
    """Container for general port economy settings plus per-port profiles."""

    version: str
    updated_at: str
    description: str
    general: Dict[str, Any]
    profiles: Dict[str, PortEconomyProfile]
    source: Optional[Path] = None

    def iter_profiles(self) -> Iterable[PortEconomyProfile]:
        return self.profiles.values()

    def get(self, port_id: str) -> PortEconomyProfile:
        try:
            return self.profiles[port_id]
        except KeyError as exc:
            raise KeyError(f"Economy profile for port '{port_id}' not found.") from exc

    def to_dict(self) -> Dict[str, Any]:
        return {
            "version": self.version,
            "updated_at": self.updated_at,
            "description": self.description,
            "general": self.general,
            "profiles": [profile.as_dict() for profile in self.iter_profiles()],
            "source": str(self.source) if self.source else None,
        }

    @classmethod
    def from_file(cls, path: Path) -> "PortEconomyConfig":
        with path.open("r", encoding="utf-8") as handle:
            raw = json.load(handle)
        return cls._from_dict(raw, source=path)

    @classmethod
    def _from_dict(cls, raw: Dict[str, Any], *, source: Optional[Path] = None) -> "PortEconomyConfig":
        version = str(raw.get("version", "0.0.0"))
        updated_at = raw.get("updated_at", "")
        description = raw.get("description", "")
        general = dict(raw.get("general", {}))

        profiles_payload = raw.get("ports", [])
        profiles: Dict[str, PortEconomyProfile] = {}
        for entry in profiles_payload:
            port_id = entry["port_id"]
            profile = PortEconomyProfile(
                port_id=port_id,
                free_dock_limit=int(entry.get("free_dock_limit", 0)),
                storage_capacity_vu=int(entry.get("storage_capacity_vu", 0)),
                base_workers=int(entry.get("base_workers", 0)),
                foreign_storage_fee_multiplier=float(entry.get("foreign_storage_fee_multiplier", 1.0)),
                legal_market_multiplier=float(entry.get("legal_market_multiplier", 1.0)),
                contraband_market_multiplier=float(entry.get("contraband_market_multiplier", 0.2)),
                notes=entry.get("notes"),
            )
            profiles[port_id] = profile

        return cls(
            version=version,
            updated_at=updated_at,
            description=description,
            general=general,
            profiles=profiles,
            source=source,
        )


def load_port_economy_config() -> PortEconomyConfig:
    """Load per-port economy parameters."""
    default_path = Path(__file__).with_name("port_parameters.json")
    return PortEconomyConfig.from_file(default_path)
