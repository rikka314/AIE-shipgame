# Research Catalog & RP Economy

This document explains how the Section G research parameters are stored and how to consume them.

## Files

- `src/config/research/research_catalog.json` – table of research topics, base RP costs, growth factors, and per-level cost lists.
- `src/config/research/catalog.py` – dataclasses (`ResearchCatalog`, `ResearchTopicDef`) and loader.
- `src/config/parameters/global_parameters.json` – `research_economy.*` group references the catalog and records cancellation/upkeep policies.
- `src/config/__init__.py` – re-exports `load_research_catalog` for convenience.

## Access example

```python
from src.config import load_research_catalog, load_default_global_parameters

catalog = load_research_catalog()
params = load_default_global_parameters()

education = catalog.get("R-EDU")
methods = catalog.get("R-METHOD")

print(education.effects["per_level_addition"])   # [3, 6, 9, 12, 15]
print(methods.effects["per_level_multiplier"])  # [1.06, 1.124, ...]

policy = params.get("research_economy.cancellation_policy").value
print(policy["retain_progress"])  # True

future = catalog.get("R-PERMIT")
print(future.metadata["status"])  # planned
```

## Cost model

- Base cost and growth per topic follow `RP_cost(level) = round_to(base * growth^(level-1), step=5)`.
- Costs are RP-only; cancelling keeps progress and refunds unspent RP.
- Active topics handle:
  - `R-EDU` (flat RP bonus) and `R-METHOD` (RP multiplier)
  - `R-WORK` (worker efficiency) and `R-SHIP` (ship speed)
  - `R-MARKET` (intel error caps), `R-FORECAST` (forecast accuracy)
  - `R-PM` (global research slots)
- Planned hooks (`R-PERMIT`, `R-COLD`, `R-STORAGE`, `R-DOCK`, `R-HEDGE`) are scaffolded with `status: planned` for future updates.
- The `metadata.status` flag allows tooling or ML experiments to filter active vs planned topics.

## Upkeep

- Section G sets both build and research upkeep to zero. These knobs live in `maintenance.*` inside `global_parameters.json` and can be overridden for advanced scenarios.

## Extending

1. Add new topic entries with unique ids (e.g., `R-LOGISTICS-II`), filling `level_costs` for deterministic playtests.
2. Capture gameplay impact in the `effects` and `metadata` fields so downstream systems or ML agents can reason about expected gains.
3. Remember to bump the catalog `version` and update saves or validation scripts if the RP economy changes.
