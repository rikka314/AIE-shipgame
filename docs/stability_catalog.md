# Stability Catalog

This note details the global caps and emergency controls that keep the economy stable (Section K).

## Files

- src/config/system/stability_catalog.json — master table for price caps, supply/demand limits, emergency triggers, and UI rounding.
- src/config/system/catalog.py — dataclasses (StabilityCatalog, PriceLimitConfig, etc.) and the loader.
- src/config/parameters/global_parameters.json — stability.* group references the catalog.
- src/config/__init__.py — re-exports load_stability_catalog.

## Access example

`python
from src.config import load_stability_catalog

stability = load_stability_catalog()
print(stability.price_limits.single_step_change_limit)
print(stability.emergency_controls.protective_injection_multiplier)
`

## Key parameters

- **Price limits**: global range 0.3–4.0×p0, with per-step clamp 35 %; emergency EMA alpha 0.6.
- **Supply/demand caps**: each capped at 10× baseline (max 999); injections limited to 2× baseline or 25 % of demand cap.
- **Order limits**: single order ≤1.5×company max (≤300 units); 30 open orders per port, 120 global; permit queue per port 10.
- **Capacity**: warehouse cap 10 000 VU; workers per port ≤50; per-project workers ≤8; build parallel max 6; research queue max 12; fleet max 20.
- **Routes/time**: path ≤2000 DU, voyage ≤30 turns; lead time ≤12 turns; permit latency ≤3; ship speed multiplier cap 1.5.
- **Emergency controls**: price clamp weight 0.35; protective injection triggers after 3 low-stock turns or 2 consecutive price ceilings; forecast recovery multiplies error band by 1.1 and reduces volatility weight 0.2.
- **Transactions/noise**: ≤10 000 transactions per turn; noise σ cap 0.15; seed mode per_save_fixed.
- **UI rounding**: currency 0.1C, internal precision 3 decimals, UI 2 decimals, error percent 1 decimal.

## Extending

1. Adjust clamps or add new emergency hooks by extending the JSON and dataclasses.
2. Keep multipliers dimensionless; downstream systems can scale by per-goods baselines.
3. When tightening limits for new scenarios, ensure the catalog version increments so analytics can detect changes.
