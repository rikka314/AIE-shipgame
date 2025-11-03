# Intel Catalog & Forecast Rules

This note explains how the Section I intel and forecast settings are stored and consumed.

## Files

- `src/config/intel/intel_catalog.json` – investigation noise caps, forecast cadence, selection heuristics, and operational limits.
- `src/config/intel/catalog.py` – dataclasses (`IntelCatalog`, `InvestigationSettings`, `ForecastSettings`, `SelectionRules`) plus loader.
- `src/config/parameters/global_parameters.json` – `intel_system.*` group references the catalog for global toggles.
- `src/config/__init__.py` – re-exports `load_intel_catalog`.

## Access example

```python
from src.config import load_intel_catalog

intel = load_intel_catalog()

print(intel.investigation.distribution)      # truncated_laplace
print(intel.forecast.entries_per_batch)      # 12
print(intel.selection_rules.reserved_categories)  # ('G6', 'G7', 'G8')
```

## Investigation noise

- Distribution: truncated Laplace (zero mean, heavy tail, capped by research-driven error ceilings).
- `local_error_caps` and `foreign_error_caps` arrays correspond to research levels L0–L5.
- `scale_ratio = 0.6` keeps most samples inside ±60% of the cap while allowing occasional near-cap surprises.
- Results are rounded to 0.1 C; stale intel after `freshness_turns` is flagged as “old” but remains viewable.
- Per-turn limits: max 4 queries globally, 2 per port.

## Forecast cadence

- Refresh every `frequency_turns = 10` turns; batches replace existing forecasts wholesale.
- Window length is keyed by research level (e.g., level ≥2 → 8-turn window). Upper bound 10.
- Forecast error caps shrink with research (`forecast_error_caps` array), floored at 12%.
- Each batch lists 12 entries with 80 % confidence bands; prices are rounded to 0.1 C.
- `noise_model = "ema_projection"` signals UI/analytics to align presentation with EMA smoothing.

## Selection rules

- Minimum 2 entries per port in every batch.
- Reserved categories ensure at least one regulated/contraband good (G6/G7/G8).
- Scoring weights (volatility 0.5, demand 0.3, port bias 0.2) rank candidates before applying a small 5 % shuffle to preserve variety.

## Extending

1. Adjust the `score_weights` or add new factors (e.g., `profit_margin`) to refine selection heuristics.
2. If forecast frequency or batch size changes, update both the catalog and `intel_system.*` in global parameters.
3. Future intel modules can add additional fields (e.g., “intel decay rates”) without breaking existing consumers if they only read the dataclasses.

