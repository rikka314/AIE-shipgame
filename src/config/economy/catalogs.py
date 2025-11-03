from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, Optional


@dataclass(frozen=True)
class LeadTimeRule:
    base: float
    scale: float
    qref: float
    min_turns: int
    max_turns: int


@dataclass(frozen=True)
class GoodsDefinition:
    goods_id: str
    slug: str
    names: Dict[str, str]
    classification: str
    requires_permit: bool
    volume_vu: float
    base_shelf_life: int
    order_quantity_min: int
    order_quantity_max: int
    lead_time_rule: LeadTimeRule
    port_lead_time_offsets: Dict[str, int]
    tags: tuple[str, ...]
    metadata: Dict[str, Any]


@dataclass(frozen=True)
class GoodsCatalog:
    version: str
    updated_at: str
    description: str
    lead_time_formula: str
    goods: Dict[str, GoodsDefinition]
    source: Optional[Path] = None

    def iter_goods(self) -> Iterable[GoodsDefinition]:
        return self.goods.values()

    def get(self, goods_id: str) -> GoodsDefinition:
        try:
            return self.goods[goods_id]
        except KeyError as exc:
            raise KeyError(f"Goods '{goods_id}' not found in catalog.") from exc


@dataclass(frozen=True)
class CompanyDefinition:
    company_id: str
    name: str
    port_id: str
    goods_id: str
    requires_permit: bool
    order_scale: float
    tags: tuple[str, ...]
    notes: Optional[str]


@dataclass(frozen=True)
class CompanyCatalog:
    version: str
    updated_at: str
    description: str
    companies_by_port: Dict[str, Dict[str, CompanyDefinition]]
    source: Optional[Path] = None

    def iter_ports(self) -> Iterable[str]:
        return self.companies_by_port.keys()

    def iter_companies(self, port_id: str) -> Iterable[CompanyDefinition]:
        return self.companies_by_port.get(port_id, {}).values()

    def get(self, port_id: str, company_id: str) -> CompanyDefinition:
        try:
            return self.companies_by_port[port_id][company_id]
        except KeyError as exc:
            raise KeyError(f"Company '{company_id}' not found for port '{port_id}'.") from exc


def load_goods_catalog(path: Optional[Path] = None) -> GoodsCatalog:
    target = path or Path(__file__).with_name("goods_catalog.json")
    with target.open("r", encoding="utf-8") as handle:
        raw = json.load(handle)
    version = str(raw.get("version", "0.0.0"))
    updated_at = raw.get("updated_at", "")
    description = raw.get("description", "")
    formula = raw.get("lead_time_formula", "")

    goods_payload = raw.get("goods", [])
    goods: Dict[str, GoodsDefinition] = {}
    for entry in goods_payload:
        goods_id = entry["id"]
        rule = entry.get("lead_time_rule", {})
        lead_time = LeadTimeRule(
            base=float(rule.get("base", 0.0)),
            scale=float(rule.get("scale", 0.0)),
            qref=float(rule.get("qref", 1.0)),
            min_turns=int(rule.get("min_turns", 0)),
            max_turns=int(rule.get("max_turns", 0)),
        )
        definition = GoodsDefinition(
            goods_id=goods_id,
            slug=entry.get("slug", goods_id.lower()),
            names=dict(entry.get("name", {})),
            classification=entry.get("classification", "legal"),
            requires_permit=bool(entry.get("requires_permit", False)),
            volume_vu=float(entry.get("volume_vu", 0.0)),
            base_shelf_life=int(entry.get("base_shelf_life", 0)),
            order_quantity_min=int(entry.get("order_quantity", {}).get("min", 0)),
            order_quantity_max=int(entry.get("order_quantity", {}).get("max", 0)),
            lead_time_rule=lead_time,
            port_lead_time_offsets={
                port_id: int(offset)
                for port_id, offset in entry.get("port_lead_time_offsets", {}).items()
            },
            tags=tuple(entry.get("tags", [])),
            metadata=dict(entry.get("metadata", {})),
        )
        goods[goods_id] = definition

    return GoodsCatalog(
        version=version,
        updated_at=updated_at,
        description=description,
        lead_time_formula=formula,
        goods=goods,
        source=target,
    )


def load_company_catalog(path: Optional[Path] = None) -> CompanyCatalog:
    target = path or Path(__file__).with_name("company_catalog.json")
    with target.open("r", encoding="utf-8") as handle:
        raw = json.load(handle)
    version = str(raw.get("version", "0.0.0"))
    updated_at = raw.get("updated_at", "")
    description = raw.get("description", "")

    ports_payload = raw.get("ports", [])
    companies_by_port: Dict[str, Dict[str, CompanyDefinition]] = {}
    for port_entry in ports_payload:
        port_id = port_entry["port_id"]
        port_companies: Dict[str, CompanyDefinition] = {}
        for company in port_entry.get("companies", []):
            company_id = company["id"]
            definition = CompanyDefinition(
                company_id=company_id,
                name=company.get("name", company_id),
                port_id=port_id,
                goods_id=company.get("goods_id"),
                requires_permit=bool(company.get("requires_permit", False)),
                order_scale=float(company.get("order_scale", 1.0)),
                tags=tuple(company.get("tags", [])),
                notes=company.get("notes"),
            )
            port_companies[company_id] = definition
        companies_by_port[port_id] = port_companies

    return CompanyCatalog(
        version=version,
        updated_at=updated_at,
        description=description,
        companies_by_port=companies_by_port,
        source=target,
    )


@dataclass(frozen=True)
class MarketGoodsParameters:
    goods_id: str
    base_price: float
    price_exponent: float
    smoothing_alpha: float
    price_bounds: Dict[str, float]
    demand_baseline: float
    injection_baseline: float
    injection_feedback: float
    demand_elasticity: float
    seasonality: Dict[str, float]
    stochastic_noise: Dict[str, Any]
    player_impact_mu: float
    supply_floor: float
    demand_floor: float
    tags: tuple[str, ...]
    notes: Optional[str]


@dataclass(frozen=True)
class MarketCatalog:
    version: str
    updated_at: str
    description: str
    pricing_model: Dict[str, Any]
    goods: Dict[str, MarketGoodsParameters]
    port_price_bias: Dict[str, Any]
    source: Optional[Path] = None

    def iter_goods(self) -> Iterable[MarketGoodsParameters]:
        return self.goods.values()

    def get(self, goods_id: str) -> MarketGoodsParameters:
        try:
            return self.goods[goods_id]
        except KeyError as exc:
            raise KeyError(f"Market parameters for goods '{goods_id}' not found.") from exc


def load_market_catalog(path: Optional[Path] = None) -> MarketCatalog:
    target = path or Path(__file__).with_name("market_catalog.json")
    with target.open("r", encoding="utf-8") as handle:
        raw = json.load(handle)

    version = str(raw.get("version", "0.0.0"))
    updated_at = raw.get("updated_at", "")
    description = raw.get("description", "")
    pricing_model = dict(raw.get("pricing_model", {}))

    goods_payload = raw.get("goods", [])
    goods: Dict[str, MarketGoodsParameters] = {}
    for entry in goods_payload:
        goods_id = entry["goods_id"]
        goods[goods_id] = MarketGoodsParameters(
            goods_id=goods_id,
            base_price=float(entry.get("base_price", 0.0)),
            price_exponent=float(entry.get("price_exponent", 1.0)),
            smoothing_alpha=float(entry.get("smoothing_alpha", 0.0)),
            price_bounds=dict(entry.get("price_bounds", {})),
            demand_baseline=float(entry.get("demand_baseline", 0.0)),
            injection_baseline=float(entry.get("injection_baseline", 0.0)),
            injection_feedback=float(entry.get("injection_feedback", 0.0)),
            demand_elasticity=float(entry.get("demand_elasticity", 0.0)),
            seasonality=dict(entry.get("seasonality", {})),
            stochastic_noise=dict(entry.get("stochastic_noise", {})),
            player_impact_mu=float(entry.get("player_impact_mu", 0.0)),
            supply_floor=float(entry.get("supply_floor", 0.0)),
            demand_floor=float(entry.get("demand_floor", 0.0)),
            tags=tuple(entry.get("tags", [])),
            notes=entry.get("notes"),
        )

    port_price_bias = dict(raw.get("port_price_bias", {}))

    return MarketCatalog(
        version=version,
        updated_at=updated_at,
        description=description,
        pricing_model=pricing_model,
        goods=goods,
        port_price_bias=port_price_bias,
        source=target,
    )
