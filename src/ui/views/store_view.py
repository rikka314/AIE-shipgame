"""商店视图。负责显示和管理商店界面。

提供以下功能：
1. 商品列表显示
2. 购买和出售操作
3. 价格和库存管理
4. 交易历史记录
"""

import tkinter as tk
from tkinter import ttk
from typing import Dict, Any, List, Optional, Callable

from .base_view import BaseView

class StoreView(BaseView):
    """商店视图"""
    
    def __init__(self, parent: tk.Widget, **kwargs: Any) -> None:
        """初始化商店视图
        
        Args:
            parent: 父级窗口部件
            **kwargs: 额外参数，可包含：
                - store_data: 商店数据
                - player_data: 玩家数据
                - on_buy: 购买回调
                - on_sell: 出售回调
        """
        super().__init__(parent, title="🏪 商店")
        
        self.store_data = kwargs.get("store_data", [])
        self.player_data = kwargs.get("player_data", {})
        self.on_buy = kwargs.get("on_buy")
        self.on_sell = kwargs.get("on_sell")
        
        # 添加工具栏按钮
        self.add_toolbar_button(
            "🔄 刷新",
            command=self.refresh_view,
            primary=False
        )
        
        self._init_player_info()
        self._init_store_view()
    
    def _init_player_info(self) -> None:
        """初始化玩家信息显示"""
        info_frame = self.create_section("👤 玩家状态")
        
        # 创建信息面板
        panel = tk.Frame(info_frame, bg="#1e293b")
        panel.pack(fill=tk.X, padx=16, pady=8)
        
        # 显示金币和背包容量
        info_items = [
            ("💰 金币", self.player_data.get("gold", 0)),
            ("🎒 背包", f"{self.player_data.get('cargo_used', 0)}/{self.player_data.get('cargo_capacity', 0)}")
        ]
        
        for label, value in info_items:
            box = tk.Frame(panel, bg="#1e293b", padx=16, pady=8)
            box.pack(side=tk.LEFT, padx=(0, 20))
            
            tk.Label(
                box,
                text=label,
                font=("SimHei", 10),
                fg="#94a3b8",
                bg="#1e293b"
            ).pack()
            
            tk.Label(
                box,
                text=str(value),
                font=("SimHei", 14, "bold"),
                fg="#38bdf8",
                bg="#1e293b"
            ).pack()
    
    def _init_store_view(self) -> None:
        """初始化商店界面"""
        store_frame = self.create_section("🛍️ 商品列表")
        
        # 创建商品列表
        columns = ("name", "buy_price", "sell_price", "stock", "owned")
        self.store_tree = ttk.Treeview(
            store_frame,
            columns=columns,
            show="headings",
            height=10
        )
        
        # 设置列标题
        headers = {
            "name": "商品",
            "buy_price": "购买价",
            "sell_price": "出售价",
            "stock": "库存",
            "owned": "持有"
        }
        
        for col, heading in headers.items():
            self.store_tree.heading(col, text=heading)
            width = 150 if col == "name" else 100
            self.store_tree.column(col, width=width, anchor="center")
        
        # 添加滚动条
        scrollbar = ttk.Scrollbar(
            store_frame,
            orient=tk.VERTICAL,
            command=self.store_tree.yview
        )
        self.store_tree.configure(yscrollcommand=scrollbar.set)
        
        # 布局
        self.store_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 添加操作按钮
        btn_frame = ttk.Frame(store_frame)
        btn_frame.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Button(
            btn_frame,
            text="购买",
            command=self._handle_buy
        ).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(
            btn_frame,
            text="出售",
            command=self._handle_sell
        ).pack(side=tk.LEFT, padx=5)
        
        # 数量选择器
        self.amount_var = tk.StringVar(value="1")
        ttk.Label(btn_frame, text="数量:").pack(side=tk.LEFT, padx=5)
        ttk.Spinbox(
            btn_frame,
            from_=1,
            to=100,
            width=5,
            textvariable=self.amount_var
        ).pack(side=tk.LEFT, padx=5)
        
        # 填充数据
        self._populate_store_list()
    
    def _populate_store_list(self) -> None:
        """填充商店列表"""
        # 清空现有数据
        for item in self.store_tree.get_children():
            self.store_tree.delete(item)
        
        # 添加新数据
        inventory = self.player_data.get("inventory", {})
        
        for item in self.store_data:
            values = (
                item["name"],
                f"{item['buy_price']:,}",
                f"{item['sell_price']:,}",
                str(item.get("stock", "∞")),
                str(inventory.get(item["id"], 0))
            )
            
            self.store_tree.insert("", tk.END, iid=item["id"], values=values)
    
    def _get_selected_item(self) -> Optional[Dict[str, Any]]:
        """获取选中的商品
        
        Returns:
            选中的商品数据，如果未选中则返回None
        """
        selection = self.store_tree.selection()
        if not selection:
            return None
            
        item_id = selection[0]
        return next(
            (item for item in self.store_data if item["id"] == item_id),
            None
        )
    
    def _handle_buy(self) -> None:
        """处理购买操作"""
        item = self._get_selected_item()
        if not item:
            return
            
        try:
            amount = int(self.amount_var.get())
        except ValueError:
            amount = 1
            
        if self.on_buy:
            self.on_buy(item["id"], amount)
    
    def _handle_sell(self) -> None:
        """处理出售操作"""
        item = self._get_selected_item()
        if not item:
            return
            
        try:
            amount = int(self.amount_var.get())
        except ValueError:
            amount = 1
            
        if self.on_sell:
            self.on_sell(item["id"], amount)
    
    def refresh_view(self) -> None:
        """刷新视图"""
        self._init_player_info()
        self._populate_store_list()
    
    def update_data(self,
                   store_data: Optional[List[Dict[str, Any]]] = None,
                   player_data: Optional[Dict[str, Any]] = None) -> None:
        """更新商店数据
        
        Args:
            store_data: 新的商店数据
            player_data: 新的玩家数据
        """
        if store_data is not None:
            self.store_data = store_data
        if player_data is not None:
            self.player_data = player_data
            
        self.refresh_view()