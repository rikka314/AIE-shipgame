"""游戏状态管理。负责管理和维护游戏的各种状态数据。

主要职责：
1. 管理游戏数据（金币、回合等）
2. 处理回合结算
3. 生成地图和其他视图需要的数据
4. 保存和加载游戏状态
"""

import json
from pathlib import Path
from typing import Dict, Any, List, Optional
import folium
from folium.plugins import MarkerCluster

from ..config.constants import DEFAULT_SAVE_NAME, PORT_CONFIG, SAVE_DIR
from ..config.parameters import load_default_global_parameters
from ..config.world import DEFAULT_PORT_LATLON, PORT_LATLON_PATH, load_port_latlon
from ..models.port import Port
from ..models.ship import Ship
from ..services.generators import create_player_state, create_ports, create_ship
from ..services.persistence import (
    delete_save,
    list_saved_games,
    load_game_state,
    save_exists,
    save_game_state,
)

class GameState:
    """游戏状态管理类"""
    
    def __init__(self) -> None:
        """初始化游戏状态"""
        # 基础数据
        self.current_save: Optional[str] = None
        self.selected_mode: str = "单人冒险"
        self.hero_index: int = 0
        self.is_new_save: bool = False
        
        # 加载参数
        self.param_store = load_default_global_parameters()
        self.current_save_data: Dict[str, Any] = {}
        
        # 港口数据
        self.port_latlon_file = PORT_LATLON_PATH
        self.port_latlon = load_port_latlon(self.port_latlon_file) or DEFAULT_PORT_LATLON.copy()
        self.ports = create_ports()
        
        # 玩家数据
        self.ship = create_ship(self.ports[0])
        self.selected_start_port: Optional[Port] = self.ship.current_port
        self.player_data = create_player_state()
        self._init_player_data()
        
        # 航线数据
        self.ship_route: Dict[str, Any] = {"status": "idle"}
        
        # 港口数据
        self.owned_port_names: set[str] = set()
        self._update_owned_ports(self.ship.current_port)
        
        # AI舰队数据
        self.ai_fleets: List[Dict[str, Any]] = []
        
    def _init_player_data(self) -> None:
        """初始化玩家数据"""
        self.player_data.setdefault("rp", 120)
        self.player_data.setdefault("research_point", self.player_data["rp"])
        self.player_data.setdefault("sail_speed", 14.0)
        self.player_data.setdefault("gold", 500)
        self.player_data.setdefault("diamond", 0)
        self.player_data.setdefault("round", 1)
        
    def get_status_info(self) -> Dict[str, Any]:
        """获取状态信息
        
        Returns:
            包含当前游戏状态信息的字典
        """
        return {
            "round": self.player_data.get("round", 1),
            "gold": self.player_data.get("gold", 0),
            "diamond": self.player_data.get("diamond", 0),
            "rp": self.player_data.get("rp", 0),
            "current_port": self.ship.current_port.name if self.ship.current_port else "航行中"
        }
        
    def get_port_data(self) -> List[Dict[str, Any]]:
        """获取港口数据
        
        Returns:
            港口数据列表
        """
        return [
            {
                "id": port.name,
                "name": port.name,
                "country": port.country,
                "type": port.type,
                "pos": port.pos,
                "is_owned": port.name in self.owned_port_names,
                "description": port.desc
            }
            for port in self.ports
        ]
        
    def get_ship_data(self) -> List[Dict[str, Any]]:
        """获取船只数据
        
        Returns:
            船只数据列表
        """
        ships = []
        
        # 添加玩家的船
        if self.ship.current_port:
            ships.append({
                "id": "player-flagship",
                "name": self.selected_mode or "旗舰",
                "owner": self.selected_mode or "玩家",
                "owner_type": "player",
                "pos": self.ship.current_port.pos,
                "port_name": self.ship.current_port.name,
                "status": "停泊",
            })
        
        # 添加AI舰队
        ships.extend(self.ai_fleets)
        
        return ships
        
    def get_fleet_data(self) -> List[Dict[str, Any]]:
        """获取舰队数据
        
        Returns:
            舰队数据列表
        """
        fleet = []
        
        # 添加玩家的船
        if self.ship:
            status = "在航" if self.ship_route.get("status") == "locked" else "在港"
            location = (
                f"前往 {self.ship_route.get('destination')}"
                if self.ship_route.get("status") == "locked"
                else (self.ship.current_port.name if self.ship.current_port else "航行中")
            )
            
            route_desc = (
                f"{self.ship_route.get('origin')} → {self.ship_route.get('destination')} "
                f"(剩余 {self.ship_route.get('eta', 0)} 回合)"
                if self.ship_route.get("status") == "locked"
                else "-"
            )
            
            fleet.append({
                "id": "player-flagship",
                "name": self.selected_mode or "旗舰",
                "status": status,
                "location": location,
                "route": route_desc,
                "cargo": {
                    "total": len(self.ship.current_cargo),
                    "capacity": 100  # TODO: 从配置中读取
                }
            })
        
        # 添加AI舰队数据
        fleet.extend(self.ai_fleets)
        
        return fleet
        
    def simulate_turn(self) -> Dict[str, Any]:
        """模拟回合结算
        
        Returns:
            回合结算数据
        """
        # TODO: 实现完整的回合结算逻辑
        summary = {
            "round": self.player_data["round"],
            "gold_change": 0,
            "events": []
        }
        
        # 处理航行中的船只
        if self.ship_route.get("status") == "locked":
            eta = self.ship_route.get("eta", 0) - 1
            if eta <= 0:
                # 船只到达目的地
                dest_name = self.ship_route.get("destination")
                dest_port = next((p for p in self.ports if p.name == dest_name), None)
                if dest_port:
                    self.ship.current_port = dest_port
                    summary["events"].append({
                        "type": "arrival",
                        "ship": "旗舰",
                        "port": dest_name
                    })
                self.ship_route = {"status": "idle"}
            else:
                self.ship_route["eta"] = eta
        
        # 增加回合数
        self.player_data["round"] += 1
        
        return summary
        
    def apply_turn_results(self, summary: Dict[str, Any]) -> None:
        """应用回合结算结果
        
        Args:
            summary: 回合结算数据
        """
        # 更新金币
        self.player_data["gold"] += summary.get("gold_change", 0)
        
        # 处理其他效果
        # TODO: 实现其他效果的处理
        
    def generate_world_map(self) -> Path:
        """生成世界地图HTML文件
        
        Returns:
            生成的地图HTML文件路径
        """
        try:
            # 确保有最新的港口坐标数据
            self.port_latlon = load_port_latlon(self.port_latlon_file) or DEFAULT_PORT_LATLON.copy()
            latlon_map = {**DEFAULT_PORT_LATLON, **self.port_latlon}
            
            # 创建地图
            world_map = folium.Map(location=[20, 0], zoom_start=2, tiles="OpenStreetMap")
            cluster = MarkerCluster().add_to(world_map)
            
            # 设置不同类型港口的颜色
            type_color = {1: "red", 2: "orange", 3: "purple"}
            known_ports = {str(cfg.get("name") or ""): cfg for cfg in PORT_CONFIG}
            
            # 添加港口标记
            for name, latlon in sorted(latlon_map.items(), key=lambda item: item[0]):
                if not latlon:
                    continue
                    
                lat, lon = latlon
                meta = known_ports.get(name, {})
                country = meta.get("country") or "未设定"
                desc = meta.get("desc") or "通过坐标文件新增的港口。"
                ptype = int(meta.get("type") or 2)
                
                popup_html = (
                    f"<b>{name}</b><br/>"
                    f"国家/备注：{country}<br/>"
                    f"类型：{ptype}<br/>"
                    f"{desc}"
                )
                
                folium.Marker(
                    location=[lat, lon],
                    popup=folium.Popup(popup_html, max_width=280),
                    icon=folium.Icon(
                        color=type_color.get(ptype, "blue"),
                        icon="anchor",
                        prefix="fa"
                    ),
                ).add_to(cluster)
            
            # 保存地图
            map_path = SAVE_DIR / "world_ports_map.html"
            world_map.save(str(map_path))
            return map_path
            
        except Exception as e:
            raise Exception(f"生成世界地图失败：{str(e)}")
            
    def save_game(self) -> None:
        """保存当前游戏状态"""
        # TODO: 实现保存功能
        pass
        
    def load_game(self, save_name: str) -> None:
        """加载游戏存档
        
        Args:
            save_name: 存档名称
        """
        # TODO: 实现加载功能
        pass