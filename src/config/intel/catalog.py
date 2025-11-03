from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, Optional


@dataclass(frozen=True)
class InvestigationSettings:
    distribution: str
    scale_ratio: float
    local_error_caps: tuple[float, ...]
    foreign_error_caps: tuple[float, ...]
    local_floor: float
    foreign_floor: float
    round_price_to: float
    max_queries_per_turn: int
    max_queries_per_port: int
    freshness_turns: int


@dataclass(frozen=True)
class ForecastSettings:
    frequency_turns: int
    window_levels: Dict[str, int]
    entries_per_batch: int
    noise_model: str
    forecast_error_caps: tuple[float, ...]
    error_floor: float
    display_round_price_to: float
    display_error_percent_digits: int


@dataclass(frozen=True)
class SelectionRules:
    min_entries_per_port: int
    reserved_categories: tuple[str, ...]
    random_shuffle_weight: float
    score_weights: Dict[str, float]


@dataclass(frozen=True)
class IntelCatalog:
    version: str
    updated_at: str
    description: str
    investigation: InvestigationSettings
    forecast: ForecastSettings
    selection_rules: SelectionRules
    notes: tuple[str, ...]
    source: Optional[Path] = None

    def iter_notes(self) -> Iterable[str]:
        return self.notes


def load_intel_catalog(path: Optional[Path] = None) -> IntelCatalog:
    target = path or Path(__file__).with_name("intel_catalog.json")
    with target.open("r", encoding="utf-8") as handle:
        raw = json.load(handle)

    investigation_raw = raw.get("investigation", {})
    forecast_raw = raw.get("forecast", {})
    selection_raw = raw.get("selection_rules", {})

    investigation = InvestigationSettings(
        distribution=investigation_raw.get("distribution", "truncated_laplace"),
        scale_ratio=float(investigation_raw.get("scale_ratio", 0.6)),
        local_error_caps=tuple(investigation_raw.get("local_error_caps", [])),
        foreign_error_caps=tuple(investigation_raw.get("foreign_error_caps", [])),
        local_floor=float(investigation_raw.get("local_floor", 0.0)),
        foreign_floor=float(investigation_raw.get("foreign_floor", 0.0)),
        round_price_to=float(investigation_raw.get("round_price_to", 0.1)),
        max_queries_per_turn=int(investigation_raw.get("max_queries_per_turn", 0)),
        max_queries_per_port=int(investigation_raw.get("max_queries_per_port", 0)),
        freshness_turns=int(investigation_raw.get("freshness_turns", 0)),
    )

    forecast = ForecastSettings(
        frequency_turns=int(forecast_raw.get("frequency_turns", 10)),
        window_levels=dict(forecast_raw.get("window_levels", {})),
        entries_per_batch=int(forecast_raw.get("entries_per_batch", 0)),
        noise_model=forecast_raw.get("noise_model", "ema_projection"),
        forecast_error_caps=tuple(forecast_raw.get("forecast_error_caps", [])),
        error_floor=float(forecast_raw.get("error_floor", 0.0)),
        display_round_price_to=float(forecast_raw.get("display_round_price_to", 0.1)),
        display_error_percent_digits=int(forecast_raw.get("display_error_percent_digits", 1)),
    )

    selection_rules = SelectionRules(
        min_entries_per_port=int(selection_raw.get("min_entries_per_port", 0)),
        reserved_categories=tuple(selection_raw.get("reserved_categories", [])),
        random_shuffle_weight=float(selection_raw.get("random_shuffle_weight", 0.0)),
        score_weights=dict(selection_raw.get("score_weights", {})),
    )

    return IntelCatalog(
        version=str(raw.get("version", "0.0.0")),
        updated_at=raw.get("updated_at", ""),
        description=raw.get("description", ""),
        investigation=investigation,
        forecast=forecast,
        selection_rules=selection_rules,
        notes=tuple(raw.get("notes", [])),
        source=target,
    )

