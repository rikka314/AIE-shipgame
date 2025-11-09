# -*- coding: utf-8 -*-
"""
测试交互式地图组件
"""
import sys
import tkinter as tk
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def test_interactive_map():
    """测试交互式地图组件"""
    from src.ui.interactive_map import InteractiveMap
    
    print("=" * 60)
    print("交互式地图组件测试（嵌入式 Canvas 版本）")
    print("=" * 60)
    
    # 创建测试窗口
    root = tk.Tk()
    root.title("交互式地图测试 - Canvas 嵌入版")
    root.geometry("1000x700")
    root.configure(bg="#0f172a")
    
    # 标题
    header = tk.Frame(root, bg="#1e293b", pady=10)
    header.pack(fill=tk.X)
    
    tk.Label(
        header,
        text="🗺️ 交互式地图组件测试（Canvas 嵌入版）",
        font=("SimHei", 16, "bold"),
        fg="#f1f5f9",
        bg="#1e293b"
    ).pack()
    
    tk.Label(
        header,
        text="直接嵌入主界面，使用原有虚拟坐标系统",
        font=("SimHei", 10),
        fg="#94a3b8",
        bg="#1e293b"
    ).pack()
    
    # 状态栏
    status_var = tk.StringVar(value="准备就绪")
    status_label = tk.Label(
        root,
        textvariable=status_var,
        font=("SimHei", 10),
        fg="#64748b",
        bg="#0f172a",
        anchor="w",
        padx=10,
        pady=5
    )
    status_label.pack(side=tk.BOTTOM, fill=tk.X)
    
    # 地图容器
    map_container = tk.Frame(root, bg="#020d1b")
    map_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
    
    # 回调函数
    def on_port_click(port_info):
        msg = f"港口点击: {port_info['name']} ({port_info.get('country', '未知')})"
        print(msg)
        status_var.set(msg)
        # 可以在这里打开港口详情窗口
    
    def on_ship_click(ship_info):
        msg = f"船只点击: {ship_info['name']} (所属: {ship_info.get('owner', '未知')})"
        print(msg)
        status_var.set(msg)
        # 可以在这里打开船只详情窗口
    
    # 创建地图
    print("\n[1/3] 创建交互式地图组件...")
    interactive_map = InteractiveMap(
        map_container,
        width=900,
        height=600,
        on_port_click=on_port_click,
        on_ship_click=on_ship_click
    )
    
    # 添加测试数据
    print("[2/3] 加载测试数据...")
    
    test_ports = [
        {"id": "shanghai", "name": "上海", "country": "中国", "type": 3, "x": 450, "y": 280, "is_owned": True, "description": "东方明珠"},
        {"id": "guangzhou", "name": "广州", "country": "中国", "type": 2, "x": 420, "y": 340, "is_owned": True, "description": "羊城"},
        {"id": "tokyo", "name": "东京", "country": "日本", "type": 3, "x": 620, "y": 250, "is_owned": False, "description": "日本首都"},
        {"id": "singapore", "name": "新加坡", "country": "新加坡", "type": 2, "x": 380, "y": 420, "is_owned": False, "description": "狮城"},
        {"id": "mumbai", "name": "孟买", "country": "印度", "type": 2, "x": 280, "y": 360, "is_owned": False, "description": "印度门户"},
        {"id": "dubai", "name": "迪拜", "country": "阿联酋", "type": 3, "x": 220, "y": 340, "is_owned": False, "description": "沙漠明珠"},
        {"id": "istanbul", "name": "伊斯坦布尔", "country": "土耳其", "type": 2, "x": 140, "y": 280, "is_owned": False, "description": "东西交汇"},
    ]
    
    test_ships = [
        {"id": "flagship", "name": "旗舰", "owner": "玩家", "owner_type": "player", "x": 450, "y": 280, "port_name": "上海", "status": "停泊"},
        {"id": "merchant1", "name": "商船-1", "owner": "玩家", "owner_type": "player", "x": 420, "y": 340, "port_name": "广州", "status": "停泊"},
        {"id": "npc1", "name": "东洋号", "owner": "日本商会", "owner_type": "npc", "x": 620, "y": 250, "port_name": "东京", "status": "停泊"},
        {"id": "npc2", "name": "印度之星", "owner": "印度商会", "owner_type": "npc", "x": 280, "y": 360, "port_name": "孟买", "status": "停泊"},
    ]
    
    interactive_map.set_ports(test_ports)
    interactive_map.set_ships(test_ships)
    interactive_map.set_tracked_ship("flagship")  # 追踪旗舰
    
    print(f"✓ 已加载 {len(test_ports)} 个港口和 {len(test_ships)} 艘船只")
    
    # 控制按钮
    print("[3/3] 添加测试控制...")
    
    control_frame = tk.Frame(header, bg="#1e293b")
    control_frame.pack(pady=10)
    
    def focus_shanghai():
        interactive_map.focus_on_port("shanghai")
        status_var.set("聚焦到: 上海")
    
    def focus_flagship():
        interactive_map.focus_on_ship("flagship", track=True)
        status_var.set("聚焦到: 旗舰")
    
    def clear_track():
        interactive_map.clear_tracked_ship()
        status_var.set("已清除追踪")
    
    tk.Button(
        control_frame,
        text="聚焦上海",
        command=focus_shanghai,
        bg="#3b82f6",
        fg="white",
        padx=10,
        pady=5
    ).pack(side=tk.LEFT, padx=5)
    
    tk.Button(
        control_frame,
        text="追踪旗舰",
        command=focus_flagship,
        bg="#10b981",
        fg="white",
        padx=10,
        pady=5
    ).pack(side=tk.LEFT, padx=5)
    
    tk.Button(
        control_frame,
        text="清除追踪",
        command=clear_track,
        bg="#f59e0b",
        fg="white",
        padx=10,
        pady=5
    ).pack(side=tk.LEFT, padx=5)
    
    print("\n" + "=" * 60)
    print("✓ 测试窗口已启动")
    print("  - 点击地图中的港口或船只标记")
    print("  - 使用顶部按钮测试聚焦功能")
    print("  - 关闭窗口结束测试")
    print("=" * 60 + "\n")
    
    # 启动主循环
    root.mainloop()

if __name__ == '__main__':
    try:
        test_interactive_map()
    except KeyboardInterrupt:
        print("\n\n测试中断")
    except Exception as e:
        print(f"\n✗ 测试失败: {e}")
        import traceback
        traceback.print_exc()
