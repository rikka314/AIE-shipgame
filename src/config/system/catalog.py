from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional


@dataclass(frozen=True)
class PriceLimitConfig:
    global_multiplier_min: float
    global_multiplier_max: float
    single_step_change_limit: float
    ema_emergency_alpha: float
    ema_default_alpha: Dict[str, float]


@dataclass(frozen=True)
class SupplyDemandLimitConfig:
    demand_cap_multiplier: float
    supply_cap_multiplier: float
    max_cap_value: float
    injection_cap_multiplier: float
    injection_cap_fraction_of_demand: float
    beta_revert_supply: float
    beta_revert_demand: float
    beta_revert_supply_emergency: float


@dataclass(frozen=True)
class OrderLimitConfig:
    max_order_quantity_multiplier: float
    max_order_quantity_absolute: int
    max_orders_per_port: int
    max_orders_global: int
    permit_queue_per_port: int


@dataclass(frozen=True)
class CapacityLimitConfig:
    warehouse_cap_max: int
    workers_per_port_max: int
    workers_per_project_max: int
    build_parallel_base: int
    build_parallel_max: int
    research_slots_port_max: int
    research_slots_global_extra_max: int
    research_queue_max: int
    fleet_size_max: int


@dataclass(frozen=True)
class RouteTimeLimitConfig:
    route_length_max_du: int
    voyage_turn_limit: int
    lead_time_max: int
    permit_latency_max: int
    ship_speed_multiplier_cap: float


@dataclass(frozen=True)
class EmergencyControlConfig:
    price_step_clamp_weight: float
    protective_injection_threshold_turns: int
    protective_price_ceiling_turns: int
    protective_injection_multiplier: float
    protective_injection_min_demand_multiplier: float
    forecast_error_recovery_multiplier: float
    forecast_volatility_reduction: float
    negative_inventory_reset: bool


@dataclass(frozen=True)
class TransactionLimitConfig:
    max_transactions_per_turn: int
    noise_sigma_cap: float
    seed_mode: str


@dataclass(frozen=True)
class UIRoundingConfig:
    currency: float
    internal_precision: int
    ui_precision: int
    error_percent_precision: int


@dataclass(frozen=True)
class StabilityCatalog:
    version: str
    updated_at: str
    description: str
    price_limits: PriceLimitConfig
    supply_demand_limits: SupplyDemandLimitConfig
    order_limits: OrderLimitConfig
    capacity_limits: CapacityLimitConfig
    route_time_limits: RouteTimeLimitConfig
    emergency_controls: EmergencyControlConfig
    transaction_limits: TransactionLimitConfig
    ui_rounding: UIRoundingConfig
    notes: tuple[str, ...]
    source: Optional[Path] = None


def load_stability_catalog(path: Optional[Path] = None) -> StabilityCatalog:
    target = path or Path(__file__).with_name("stability_catalog.json")
    with target.open("r", encoding="utf-8") as handle:
        raw = json.load(handle)

    price_limits = PriceLimitConfig(
        global_multiplier_min=float(raw["price_limits"]["global_multiplier_min"]),
        global_multiplier_max=float(raw["price_limits"]["global_multiplier_max"]),
        single_step_change_limit=float(raw["price_limits"]["single_step_change_limit"]),
        ema_emergency_alpha=float(raw["price_limits"]["ema_emergency_alpha"]),
        ema_default_alpha={k: float(v) for k, v in raw["price_limits"]["ema_default_alpha"].items()},
    )

    supply_demand_limits = SupplyDemandLimitConfig(
        demand_cap_multiplier=float(raw["supply_demand_limits"]["demand_cap_multiplier"]),
        supply_cap_multiplier=float(raw["supply_demand_limits"]["supply_cap_multiplier"]),
        max_cap_value=float(raw["supply_demand_limits"]["max_cap_value"]),
        injection_cap_multiplier=float(raw["supply_demand_limits"]["injection_cap_multiplier"]),
        injection_cap_fraction_of_demand=float(raw["supply_demand_limits"]["injection_cap_fraction_of_demand"]),
        beta_revert_supply=float(raw["supply_demand_limits"]["beta_revert_supply"]),
        beta_revert_demand=float(raw["supply_demand_limits"]["beta_revert_demand"]),
        beta_revert_supply_emergency=float(raw["supply_demand_limits"]["beta_revert_supply_emergency"]),
    )

    order_limits = OrderLimitConfig(
        max_order_quantity_multiplier=float(raw["order_limits"]["max_order_quantity_multiplier"]),
        max_order_quantity_absolute=int(raw["order_limits"]["max_order_quantity_absolute"]),
        max_orders_per_port=int(raw["order_limits"]["max_orders_per_port"]),
        max_orders_global=int(raw["order_limits"]["max_orders_global"]),
        permit_queue_per_port=int(raw["order_limits"]["permit_queue_per_port"]),
    )

    capacity_limits = CapacityLimitConfig(
        warehouse_cap_max=int(raw["capacity_limits"]["warehouse_cap_max"]),
        workers_per_port_max=int(raw["capacity_limits"]["workers_per_port_max"]),
        workers_per_project_max=int(raw["capacity_limits"]["workers_per_project_max"]),
        build_parallel_base=int(raw["capacity_limits"]["build_parallel_base"]),
        build_parallel_max=int(raw["capacity_limits"]["build_parallel_max"]),
        research_slots_port_max=int(raw["capacity_limits"]["research_slots_port_max"]),
        research_slots_global_extra_max=int(raw["capacity_limits"]["research_slots_global_extra_max"]),
        research_queue_max=int(raw["capacity_limits"]["research_queue_max"]),
        fleet_size_max=int(raw["capacity_limits"]["fleet_size_max"]),
    )

    route_time_limits = RouteTimeLimitConfig(
        route_length_max_du=int(raw["route_time_limits"]["route_length_max_du"]),
        voyage_turn_limit=int(raw["route_time_limits"]["voyage_turn_limit"]),
        lead_time_max=int(raw["route_time_limits"]["lead_time_max"]),
        permit_latency_max=int(raw["route_time_limits"]["permit_latency_max"]),
        ship_speed_multiplier_cap=float(raw["route_time_limits"]["ship_speed_multiplier_cap"]),
    )

    emergency_controls = EmergencyControlConfig(
        price_step_clamp_weight=float(raw["emergency_controls"]["price_step_clamp_weight"]),
        protective_injection_threshold_turns=int(raw["emergency_controls"]["protective_injection_threshold_turns"]),
        protective_price_ceiling_turns=int(raw["emergency_controls"]["protective_price_ceiling_turns"]),
        protective_injection_multiplier=float(raw["emergency_controls"]["protective_injection_multiplier"]),
        protective_injection_min_demand_multiplier=float(
            raw["emergency_controls"]["protective_injection_min_demand_multiplier"]
        ),
        forecast_error_recovery_multiplier=float(raw["emergency_controls"]["forecast_error_recovery_multiplier"]),
        forecast_volatility_reduction=float(raw["emergency_controls"]["forecast_volatility_reduction"]),
        negative_inventory_reset=bool(raw["emergency_controls"]["negative_inventory_reset"]),
    )

    transaction_limits = TransactionLimitConfig(
        max_transactions_per_turn=int(raw["transaction_limits"]["max_transactions_per_turn"]),
        noise_sigma_cap=float(raw["transaction_limits"]["noise_sigma_cap"]),
        seed_mode=str(raw["transaction_limits"]["seed_mode"]),
    )

    ui_rounding = UIRoundingConfig(
        currency=float(raw["ui_rounding"]["currency"]),
        internal_precision=int(raw["ui_rounding"]["internal_precision"]),
        ui_precision=int(raw["ui_rounding"]["ui_precision"]),
        error_percent_precision=int(raw["ui_rounding"]["error_percent_precision"]),
    )

    return StabilityCatalog(
        version=str(raw.get("version", "0.0.0")),
        updated_at=raw.get("updated_at", ""),
        description=raw.get("description", ""),
        price_limits=price_limits,
        supply_demand_limits=supply_demand_limits,
        order_limits=order_limits,
        capacity_limits=capacity_limits,
        route_time_limits=route_time_limits,
        emergency_controls=emergency_controls,
        transaction_limits=transaction_limits,
        ui_rounding=ui_rounding,
        notes=tuple(raw.get("notes", [])),
        source=target,
    )

