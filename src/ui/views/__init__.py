"""视图模块导出文件。

导出所有可用的视图类，方便其他模块导入使用。
"""

from .base_view import BaseView
from .world_map_view import WorldMapView
from .fleet_manager_view import FleetManagerView

# TODO: 添加其他视图类的导出
# from .route_planner_view import RoutePlannerView
# from .cargo_view import CargoView
# from .trade_view import TradeView
# from .market_view import MarketView
# from .research_view import ResearchView
# from .build_view import BuildView
# from .ports_view import PortsView
# from .system_view import SystemView

__all__ = [
    'BaseView',
    'WorldMapView',
    'FleetManagerView',
    # TODO: 添加其他视图类
]