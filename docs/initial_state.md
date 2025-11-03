# Initial State Catalog

This document explains how the campaign starting conditions (Section J) are stored.

## File layout

- src/config/init/initial_state.json — defines cash, fleets, research, market seeding, and difficulty presets.
- src/config/init/catalog.py — dataclasses (InitialStateConfig, StartingShip, DifficultyPreset, etc.) and the loader function.
- src/config/parameters/global_parameters.json — initial_state.* group toggles tutorial cargo and references the catalog.
- src/config/__init__.py — re-exports load_initial_state.

## Access example

`python
from src.config import load_initial_state

initial = load_initial_state()
print(initial.initial_cash, initial.debt_ratio_limit)
for ship in initial.iter_fleet():
    print(ship.ship_class, ship.quantity)
for preset in initial.iter_difficulties():
    print(preset.name, preset.cash_multiplier)
`

## Key values

- initial_cash = 300 C, debt_ratio_limit = 1.0 (matches Section A debt allowance).
- Home ports: ['P-SZX'].
- Workers/storage mirror the Section B baselines (SZX=6 workers/1000 VU, etc.).
- Fleet: one Light ship (S1) named "开拓者号" at Shenzhen.
- Starting goods: 20x G3 and 10x G2 at Shenzhen (toggle via initial_state.starting_goods_enabled).
- Research: Education level 1, others level 0; starting RP = 20.
- Market seed: references market catalog and port parameters, injects +/-5% noise, EMA warm-up 3 turns.
- Difficulty presets adjust cash, RP, fees, and (for hardcore) intel error.

## Extending

1. Add routes (e.g., starting contracts) by extending the JSON and dataclass.
2. Scenario authors can override difficulty presets or add new ones (ensure unique keys).
3. Record catalog ersion alongside save data or analytics for reproducibility.

