# Market Catalog & Pricing Model

This note describes how the Section F market parameters are stored and how the pricing model is meant to be consumed.

## Files

- `src/config/economy/market_catalog.json` – baseline price, elasticity, demand, and noise settings for each goods id plus per-port price biases.
- `src/config/economy/catalogs.py` – exposes `MarketCatalog` and `MarketGoodsParameters`.
- `src/config/parameters/global_parameters.json` – `market_system.*` (pricing toggles) and `navigation.*` for related global behaviour.

## Access example

```python
from src.config import load_market_catalog

market = load_market_catalog()
grain = market.get("G1")

print(grain.base_price, grain.price_exponent)
print(market.pricing_model["formula"])
print(market.port_price_bias.get("P-SZX", {}).get("G3", market.port_price_bias.get("default", 1.0)))
```

## Pricing summary

- Raw price: `p_raw = p0 * (S / D) ** (-k)`
- Smoothed price: `p_hat = alpha * p_raw + (1 - alpha) * p_hat_prev`
- Clipped to min/max multipliers relative to `p0`
- Player sales influence only next-turn supply: `S_{t+1} += mu * q_player`

Every goods entry records:

- `base_price` (`p0`) and `price_exponent` (`k`)
- `smoothing_alpha` for exponential moving average
- `price_bounds` multipliers (`min_multiplier`, `max_multiplier`)
- Demand/injection baselines plus feedback coefficient `injection_feedback`
- `demand_elasticity`, `seasonality`, and `stochastic_noise`
- `player_impact_mu`, `supply_floor`, `demand_floor`

Port-specific price bias is multiplicative on `base_price` (default 1.0 if unspecified). Legal/contraband supply multipliers continue to live in `src/config/world/port_parameters.json`.

## Extending / balancing tips

1. Add new goods entries aligned with `goods_catalog.json`; reuse the same goods id.
2. Keep `smoothing_alpha` within `[0, 1]` to maintain EMA semantics.
3. Ensure `min_multiplier <= max_multiplier`; consider adding validation when integrating.
4. When adjusting price curves, also revisit goods’ `order_quantity` ranges and company scaling factors.
5. Scenario variants can override `market_catalog.json` or layer additional bias files – store version tags to keep saves reproducible.

