from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, Optional, Tuple


@dataclass(frozen=True)
class StartingShip:
    ship_class: str
    quantity: int
    name: Optional[str]
    home_port: str


@dataclass(frozen=True)
class StartingGoods:
    port: str
    goods_id: str
    quantity: int
    shelf_life: str


@dataclass(frozen=True)
class DifficultyPreset:
    name: str
    cash_multiplier: float
    starting_research_levels: Dict[str, int]
    starting_research_points: int
    fee_multipliers: Dict[str, float]
    intel_adjustments: Dict[str, Any]


@dataclass(frozen=True)
class MarketSeedConfig:
    price_bias_reference: str
    port_multipliers_reference: str
    apply_noise: Dict[str, Any]
    ema_warmup_turns: int


@dataclass(frozen=True)
class InitialStateConfig:
    version: str
    updated_at: str
    description: str
    initial_cash: float
    debt_ratio_limit: float
    home_ports: Tuple[str, ...]
    workers: Dict[str, int]
    storage_capacity: Dict[str, int]
    fleet: Tuple[StartingShip, ...]
    starting_goods: Tuple[StartingGoods, ...]
    research_levels: Dict[str, int]
    starting_research_points: int
    market_seed: MarketSeedConfig
    difficulty_presets: Dict[str, DifficultyPreset]
    notes: Tuple[str, ...]
    source: Optional[Path] = None

    def iter_fleet(self) -> Iterable[StartingShip]:
        return self.fleet

    def iter_goods(self) -> Iterable[StartingGoods]:
        return self.starting_goods

    def iter_difficulties(self) -> Iterable[DifficultyPreset]:
        return self.difficulty_presets.values()


def load_initial_state(path: Optional[Path] = None) -> InitialStateConfig:
    target = path or Path(__file__).with_name("initial_state.json")
    with target.open("r", encoding="utf-8") as handle:
        raw = json.load(handle)

    fleet = tuple(
        StartingShip(
            ship_class=ship["ship_class"],
            quantity=int(ship.get("quantity", 1)),
            name=ship.get("name"),
            home_port=ship.get("home_port", ""),
        )
        for ship in raw.get("fleet", [])
    )

    goods = tuple(
        StartingGoods(
            port=item["port"],
            goods_id=item["goods_id"],
            quantity=int(item.get("quantity", 0)),
            shelf_life=item.get("shelf_life", "base"),
        )
        for item in raw.get("starting_goods", [])
    )

    market_seed_raw = raw.get("market_seed", {})
    market_seed = MarketSeedConfig(
        price_bias_reference=market_seed_raw.get("price_bias_reference", ""),
        port_multipliers_reference=market_seed_raw.get("port_multipliers_reference", ""),
        apply_noise=dict(market_seed_raw.get("apply_noise", {})),
        ema_warmup_turns=int(market_seed_raw.get("ema_warmup_turns", 0)),
    )

    difficulties: Dict[str, DifficultyPreset] = {}
    for name, preset in raw.get("difficulty_presets", {}).items():
        difficulties[name] = DifficultyPreset(
            name=name,
            cash_multiplier=float(preset.get("cash_multiplier", 1.0)),
            starting_research_levels={
                topic: int(level) for topic, level in preset.get("starting_research_levels", {}).items()
            },
            starting_research_points=int(preset.get("starting_research_points", 0)),
            fee_multipliers={key: float(val) for key, val in preset.get("fee_multipliers", {}).items()},
            intel_adjustments=dict(preset.get("intel_adjustments", {})),
        )

    return InitialStateConfig(
        version=str(raw.get("version", "0.0.0")),
        updated_at=raw.get("updated_at", ""),
        description=raw.get("description", ""),
        initial_cash=float(raw.get("initial_cash", 0.0)),
        debt_ratio_limit=float(raw.get("debt_ratio_limit", 0.0)),
        home_ports=tuple(raw.get("home_ports", [])),
        workers={port: int(count) for port, count in raw.get("workers", {}).items()},
        storage_capacity={port: int(cap) for port, cap in raw.get("storage_capacity", {}).items()},
        fleet=fleet,
        starting_goods=goods,
        research_levels={topic: int(level) for topic, level in raw.get("research_levels", {}).items()},
        starting_research_points=int(raw.get("starting_research_points", 0)),
        market_seed=market_seed,
        difficulty_presets=difficulties,
        notes=tuple(raw.get("notes", [])),
        source=target,
    )

