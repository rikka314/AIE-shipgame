# Ship Catalog & Navigation Rules

This note records where the Section E parameters live and how to consume them.

## Files

- `src/config/ships/ship_catalog.json` – the canonical list of ship classes and their stats.
- `src/config/ships/catalog.py` – dataclasses (`ShipCatalog`, `ShipClassDef`) plus loader.
- `src/config/parameters/global_parameters.json` – see `navigation.*` group for route rules.
- `src/config/__init__.py` – exports `load_ship_catalog` and navigation parameters via `load_default_global_parameters`.

## Access example

```python
from src.config import load_ship_catalog, load_default_global_parameters

ships = load_ship_catalog()
rules = load_default_global_parameters()

heavy = ships.get("S3")
print(heavy.cargo_capacity_vu, heavy.speed_du_per_turn)

nav = rules.get("navigation.arrival_actions").value
print(nav["allow_load_on_arrival"])
```

## Ship class design highlights

- **S1 Light Runner**: 120 VU cargo, 120 DU/turn, cost 0.8×C₀, no maintenance. Encourages early multi-ship loops and quick response to perishable goods.
- **S2 Medium Freighter**: 300 VU, 90 DU/turn, cost 1.6×C₀. Core workhorse for grain and industrial routes.
- **S3 Heavy Hauler**: 700 VU, 70 DU/turn, cost 3.0×C₀. Late-game anchor for long-haul arbitrage once docks/warehouses expand.
- Maintenance costs are set to zero per design request; economic pressure comes from docking/storage fees defined in Section B.

## Navigation rules

- `route_lock_mode = "no_midcourse_change"` keeps planning deliberate.
- Arriving ships may load or sell immediately; future variants can flip `allows_chain_orders`.
- Movement resolves via distance accumulation, matching the DU map metric.
- `mix_cargo_penalty` is presently 0, but the slot exists for scenario tuning or ML experiments.

## Extending the catalog

1. Add new ship objects to the JSON with unique ids (e.g., `S4`).
2. Include tags (e.g., `research_unlocked`, `support`) and fill out `metadata` with design notes.
3. If a ship requires research to unlock, set `start_unlocked: false` and record the dependency in `metadata`.
4. Adjust `navigation.*` parameters only when altering core movement behaviour; scenarios can override per save if needed.

