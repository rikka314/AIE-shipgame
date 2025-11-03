"""Configuration package for ShipGame.

Provides structured access to gameplay parameters and world catalogues so
design tooling, analytics, and future ML agents share the same data.
"""

from .parameters import (
    ParameterDefinition,
    ParameterGroup,
    ParameterStore,
    load_default_global_parameters,
)
from .economy import (
    CompanyCatalog,
    CompanyDefinition,
    GoodsCatalog,
    GoodsDefinition,
    LeadTimeRule,
    MarketCatalog,
    MarketGoodsParameters,
    load_company_catalog,
    load_goods_catalog,
    load_market_catalog,
)
from .init import (
    DifficultyPreset,
    InitialStateConfig,
    MarketSeedConfig,
    StartingGoods,
    StartingShip,
    load_initial_state,
)
from .intel import (
    ForecastSettings,
    IntelCatalog,
    InvestigationSettings,
    SelectionRules,
    load_intel_catalog,
)
from .system import StabilityCatalog, load_stability_catalog
from .research import ResearchCatalog, ResearchTopicDef, load_research_catalog
from .ships import ShipCatalog, ShipClassDef, load_ship_catalog
from .world import (
    PortCatalog,
    PortEconomyConfig,
    PortEconomyProfile,
    PortRecord,
    load_default_port_catalog,
    load_port_economy_config,
)

__all__ = [
    "ParameterDefinition",
    "ParameterGroup",
    "ParameterStore",
    "GoodsCatalog",
    "GoodsDefinition",
    "LeadTimeRule",
    "MarketCatalog",
    "MarketGoodsParameters",
    "CompanyCatalog",
    "CompanyDefinition",
    "InitialStateConfig",
    "DifficultyPreset",
    "MarketSeedConfig",
    "StartingGoods",
    "StartingShip",
    "IntelCatalog",
    "InvestigationSettings",
    "ForecastSettings",
    "SelectionRules",
    "StabilityCatalog",
    "ResearchCatalog",
    "ResearchTopicDef",
    "ShipCatalog",
    "ShipClassDef",
    "PortCatalog",
    "PortEconomyConfig",
    "PortEconomyProfile",
    "PortRecord",
    "load_default_global_parameters",
    "load_goods_catalog",
    "load_company_catalog",
    "load_market_catalog",
    "load_initial_state",
    "load_intel_catalog",
    "load_stability_catalog",
    "load_research_catalog",
    "load_ship_catalog",
    "load_default_port_catalog",
    "load_port_economy_config",
]
