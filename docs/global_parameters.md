# Global Parameter Registry (Section A)

This note describes where the Section A parameters live inside the game codebase and how to consume them.

## File layout

- `src/config/parameters/global_parameters.json` 鈥?canonical source of truth for currency, rounding and random-seed governance.
- `src/config/parameters/__init__.py` 鈥?exposes the parameter loading helpers.
- `src/config/parameters/store.py` 鈥?shared loader and immutable data classes (`ParameterStore`, `ParameterGroup`, `ParameterDefinition`).

## Loading parameters

```python
from src.config import load_default_global_parameters

params = load_default_global_parameters()

currency_code = params.get("currency.code").value
max_debt_ratio = params.get("currency.max_debt_ratio").value
rounding_sequence = params.get("rounding.settlement_sequence").value
bounding_box = params.get("map.default_bounding_box").value
dock_fee_formula = params.get("port_economy.dock_over_fee_formula").value
arrival_rules = params.get("navigation.arrival_actions").value
market_pricing_ref = params.get("market_system.pricing_model_reference").value
research_catalog_ref = params.get("research_economy.catalog_reference").value
maintenance_defaults = params.get("maintenance.build_project_upkeep").value
intel_catalog_ref = params.get("intel_system.catalog_reference").value
initial_catalog_ref = params.get("initial_state.catalog_reference").value
stability_catalog_ref = params.get("stability.catalog_reference").value
```

Each parameter bundles:

- `value` and `value_type` (e.g., `float`, `int`, `list[str]`)
- `unit` (where applicable) and a human-readable `description`
- `tunable` flag plus optional `bounds` for balancing tools or future ML optimisers
- `tags` and free-form `metadata` for downstream analytics

## Extending the registry

1. Duplicate the existing JSON structure for new groups (e.g., add `construction`, `workers`, `map`, `port_economy`, `market`).
2. Keep entries deterministic 鈥?the loader treats the file as immutable state.
3. When adding new parameters, provide `tags` and `bounds` if you expect AI tuning.
4. Consumers should avoid caching raw dictionaries; always go through `ParameterStore` to benefit from validation later.
5. For build/worker-specific knobs, see also `docs/construction_parameters.md`.
6. Pair per-port overrides with `src/config/world/port_parameters.json` documented in `docs/port_catalog.md`.
7. Ship stats live in `src/config/ships/ship_catalog.json`; see `docs/ships_catalog.md` for details.
8. Market curves are defined in `src/config/economy/market_catalog.json` (documented in `docs/market_catalog.md`).
9. Research costs are stored in `src/config/research/research_catalog.json` (see `docs/research_catalog.md`); upkeep defaults sit under `maintenance.*`.
10. Intel settings are in `src/config/intel/intel_catalog.json` (documented in `docs/intel_catalog.md`).
11. Initial setup lives in `src/config/init/initial_state.json` (documented in `docs/initial_state.md`).
12. Stability controls live in `src/config/system/stability_catalog.json` (documented in `docs/stability_catalog.md`).

## Integration notes

- Loading happens lazily, so importing `load_default_global_parameters` has no side effects beyond reading the JSON file.
- The JSON format is tool-friendly for spreadsheets and version-controlled diffs, and can be exported for reinforcement-learning experiments without code changes.
- Downstream systems (UI, economy simulation, analytics) should depend on the dotted keys (e.g., `currency.max_debt_ratio`) to stay compatible with future schema migrations.
