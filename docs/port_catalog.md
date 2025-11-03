# Port Catalogue Versioning

The game now keeps world port metadata in a dedicated JSON registry so future patches or ML experiments can reference consistent IDs.

## File layout

- `src/config/world/port_catalog.json` — authoritative list of ports for content version `1.0.0`.
- `src/config/world/catalog.py` — dataclasses (`PortCatalog`, `PortRecord`) and a loader helper.
- `src/config/world/port_parameters.json` — per-port economy baselines (free docks, storage, workers, market multipliers).
- `src/config/__init__.py` — re-exports `load_default_port_catalog` and `load_port_economy_config` for convenient access.

## Structure highlights

```json
{
  "catalog_version": "1.0.0",
  "ports": [
    {
      "port_id": "P-SZX",
      "legacy_id": 1,
      "names": {"zh_cn": "深圳港", "en": "Shenzhen Port"},
      "position": {"x": 230.0, "y": 360.0},
      "status": "active",
      "tags": ["starter_hub", "legacy_v1"]
    }
  ],
  "change_log": []
}
```

Each port stores:

- `port_id`: stable string key for simulation, saves, and analytics.
- `legacy_id`: integer mapping to earlier hard-coded tables (backwards compatibility).
- `names`: multi-lingual labels.
- `position`: map coordinates (DU); floats allow future fine adjustments.
- `status` and `effective_` fields to support temporary closures or seasonal rotations.
- `tags`/`notes` to mark gameplay roles (e.g., `smuggling`, `trade_hub`).

## Consuming the catalogue

```python
from src.config import load_default_port_catalog

from src.config import load_default_port_catalog
from src.config import load_port_economy_config

catalog = load_default_port_catalog()
economy = load_port_economy_config()

for port in catalog.iter_ports():
    profile = economy.get(port.port_id)
    print(port.port_id, port.position, profile.free_dock_limit)
```

The loader keeps data immutable and includes the source path, which is useful for analytics pipelines or training logs.

## Extending the map

1. Append new port entries with unique `port_id`s (suggested pattern `P-XXX`).
2. Add entries to `change_log` to summarise coordinate shifts or status changes.
3. Update `src/config/world/port_parameters.json` alongside the catalog when base capacities or fees shift.
4. Increment `catalog_version` and `updated_at` so saves or ML datasets can reference the correct geometry.
5. Retain legacy entries with `status: "retired"` instead of deletion to keep historical saves valid.
