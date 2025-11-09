# 航海贸易策略 Demo

基于“游戏数据与机制”文档重新实现的回合制贸易模拟 Demo。玩家需在世界港口间建造、签单、调度船队，并根据市场供需动态调整策略，最终积累财富与声望。

> 若想了解完整的设计蓝图，请查看 [PLANNING.md](./PLANNING.md)；当前待办任务追踪可见 [TASKLIST.md](./TASKLIST.md)。

## 🎮 核心特色

- **指令排程**：每回合可同时安排建设/研究、签订订单、船队调度等操作，统一结算。
- **港口管理**：工人效率、多工人协作、仓库容量、泊位数量等都会影响建造与存储。
- **贸易系统**：不同公司提供各类货物，订单存在提前期与跨港许可，货物具备保质期。
- **动态市场**：各港口市场独立运行，供需波动直接影响价格，可作为 AI 训练数据。
- **航运与销售**：船只按每回合航速推进，抵达后可自动就地出售或运回本港储存。
- **研究加成**：研究“工人效率”“船只动力”“行情调查”等科技解锁长期收益。

## 🚀 快速体验 Demo

仓库内提供一个 Tkinter Demo，用于展示完整的回合制核心循环与 UI 流程。

### 环境要求

- Python 3.10+
- 操作系统需支持 Tkinter（Windows/macOS/Linux；若提示缺失，请先安装系统自带 Tk）
- 核心运行仅依赖标准库；若需将数据库导出为 Parquet/DataFrame，可自行安装 `pandas`

### 启动方式

1. 初始化数据库（首次运行或需要重置时）：

   ```bash
   python scripts/init_database.py --reset
   ```

2. 启动 Demo（Windows/macOS/Linux 均可）：

   ```bash
   python run.py
   # 或
   python -m src.main
   ```

  Running the script seeds the remote MySQL database (shipgame@120.79.176.151) with baseline ports, goods, companies, research topics, and starter market data.

## 🗂️ 代码结构概览

```
shipgame/
├── run.py                # 入口脚本（便捷执行）
├── requirements.txt      # Dependencies (now includes PyMySQL)
├── saves/                # 运行时生成的存档目录
└── src/
    ├── config/           # 基础常量与路径定义
    │   └── constants.py
    ├── database/         # MySQL manager and export helpers
    │   ├── __init__.py
    │   └── db.py
    ├── game/             # 新版核心逻辑（数据模型、引擎、动作队列）
    │   ├── __init__.py
    │   ├── actions.py
    │   ├── data_loader.py
    │   ├── engine.py
    │   └── models.py
    ├── ui/               # Tkinter Demo
    │   ├── app.py           # UI主程序入口
    │   ├── components/      # 可重用UI组件
    │   │   ├── status_bar.py   # 状态栏组件
    │   │   ├── sidebar.py      # 侧边栏导航组件
    │   │   ├── map_panel.py    # 地图显示面板
    │   │   └── content_area.py # 主内容区域组件
    │   ├── views/          # 功能视图模块
    │   │   ├── fleet_manager.py # 船队管理视图
    │   │   └── route_planner.py # 航线规划视图
    │   └── windows/        # 窗口管理
    │       └── main_window.py   # 主窗口实现
    └── main.py           # Tk 应用入口
```

资源建议：
- 美术或图标可放在 `assets/`（例如 `assets/icons/`）。
- 后续航线绘制模块可在 `src/ui/` 下扩展新的界面组件并由 `GameGUI.show_route_planner()` 调用。

## 🤝 如何参与

- 课程内讨论或在群内沟通需求与分工。
- 在 GitHub Issues 中提交 Bug/功能请求，或领取现有任务。
- 设计文档、长期规划请参阅 [PLANNING.md](./PLANNING.md)。
- 项目目录与文件职责说明请阅读 [docs/project_file_guide.md](./docs/project_file_guide.md)。
- 新版玩法架构说明详见 [docs/gameplay_design.md](./docs/gameplay_design.md)。

## 📦 数据库初始化与数据科学支持

- 设计详情参考 [docs/database_schema.md](./docs/database_schema.md)。
- 首次运行或需要重建数据库时执行：

  ```bash
  python scripts/init_database.py --reset
  ```

  Running the script seeds the remote MySQL database (shipgame@120.79.176.151) with baseline ports, goods, companies, research topics, and starter market data.

- 需要导出指定数据表供深度学习使用时，可在代码中创建 `DatabaseManager` 实例并调用 `export_table`，例如：

  ```python
  from src.database import DatabaseManager

  db = DatabaseManager()
  db.export_table("market_state", format="csv")  # 或 format="parquet"（需 pandas）
  ```

  导出文件默认与数据库文件同目录，方便直接在 Windows 平台的训练环境中加载。

## 📬 联系方式

- Bug 反馈与功能建议：请通过 [Issues](https://github.com/rikka314/AIE-shipgame/issues) 提交。
