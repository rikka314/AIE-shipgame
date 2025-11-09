from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Tuple

from ..constants import PORT_CONFIG

# Default coordinates for core storyline ports; used to bootstrap the JSON file if
# it is missing or malformed. Values correspond to the encoded names in PORT_CONFIG.
_DEFAULT_COORDINATES = [
    (22.5431, 114.0579),  # 深圳
    (51.5074, -0.1278),   # 伦敦
    (40.7128, -74.0060),  # 纽约
    (35.6762, 139.6503),  # 东京
    (14.7167, -17.4677),  # 达喀尔
]

DEFAULT_PORT_LATLON: Dict[str, Tuple[float, float]] = {
    cfg["name"]: coords for cfg, coords in zip(PORT_CONFIG, _DEFAULT_COORDINATES)
}

PORT_LATLON_FILENAME = "ports_latlon.json"
PORT_LATLON_PATH = Path(__file__).resolve().parent / PORT_LATLON_FILENAME


def _write_default_latlon_file(target: Path) -> None:
    payload = {name: {"lat": lat, "lon": lon} for name, (lat, lon) in DEFAULT_PORT_LATLON.items()}
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
    except OSError:
        # Swallow filesystem errors; caller will fall back to the defaults in memory.
        pass


def load_port_latlon(
    file_path: Path | str | None = None,
    *,
    ensure_file: bool = True,
) -> Dict[str, Tuple[float, float]]:
    """Load the port latitude/longitude mapping from JSON with safe fallbacks."""

    target = Path(file_path) if file_path else PORT_LATLON_PATH

    if ensure_file and not target.exists():
        _write_default_latlon_file(target)
        return DEFAULT_PORT_LATLON.copy()

    try:
        with target.open("r", encoding="utf-8") as fh:
            raw = json.load(fh)
    except (OSError, ValueError, TypeError):
        return DEFAULT_PORT_LATLON.copy()

    result: Dict[str, Tuple[float, float]] = {}
    for name, geo in raw.items():
        try:
            lat = float(geo["lat"])
            lon = float(geo["lon"])
        except (KeyError, TypeError, ValueError):
            continue
        result[name] = (lat, lon)

    if not result:
        return DEFAULT_PORT_LATLON.copy()

    return result
