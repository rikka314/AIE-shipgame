# Economy Catalogs (Goods & Companies)

This file outlines where the Section D parameters live and how to consume them in code or external tooling.

## Files

- `src/config/economy/goods_catalog.json` – authoritative definition of each goods category (volume, shelf-life, order ranges, lead-time rules, port offsets).
- `src/config/economy/company_catalog.json` – per-port company roster mapping to goods ids with order scaling factors.
- `src/config/economy/market_catalog.json` – price curve parameters, demand/injection baselines, and per-port price biases for each goods category.
- `src/config/economy/catalogs.py` – dataclasses and loaders.
- `src/config/__init__.py` – re-exports the loaders for convenience.

## Access example

```python
from src.config import load_goods_catalog, load_company_catalog

goods_catalog = load_goods_catalog()
company_catalog = load_company_catalog()
market_catalog = load_market_catalog()

electronics = goods_catalog.get("G3")
print(electronics.volume_vu, electronics.order_quantity_max)

for company in company_catalog.iter_companies("P-SZX"):
    print(company.company_id, company.goods_id, company.order_scale)

market_entry = market_catalog.get("G3")
print(market_entry.base_price, market_entry.price_exponent, market_entry.player_impact_mu)
```

## Lead-time formula

All goods follow:

```
lead_time = clamp(
    ceil(base + scale * sqrt(quantity / qref)) + port_offset,
    min_turns,
    max_turns
)
```

- `port_offset` comes from the goods catalog (`port_lead_time_offsets`) and allows regional flavour.
- The clamp step ensures the final lead time stays within the declared bounds.

## Order scaling factors

- Each company has an `order_scale` applied to the goods category’s `[min, max]` range.
- Final quantity range = `round(order_scale * base_range)` with sensible clamping in gameplay code.
- Tags (e.g., `premium`, `express`, `contraband`) help downstream systems or ML agents cluster companies.

## Relationship with other configs

- Permit rules, prepay ratios, and penalties are defined in `src/config/parameters/global_parameters.json` under `orders.*`.
- Port-level storage/dock baselines remain in `src/config/world/port_parameters.json`.
- Price model behaviour and navigation constraints live in `src/config/parameters/global_parameters.json` under `market_system.*` (pricing toggles) and `navigation.*`.
- When adding new goods or companies, update both catalogs and consider revising pricing inputs in the forthcoming market parameter set.
