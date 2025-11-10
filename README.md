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

### 使用 Docker 一条命令启动（推荐）

1. 安装 Docker Desktop 并启用 WSL2（详见官网或系统设置）。
2. 在项目根目录复制环境变量样例：

  ```powershell
  Copy-Item .env.example .env
  # 编辑 .env 填写你的 MySQL 连接信息
  ```

3. 构建并启动（自动构建镜像）：

  ```powershell
  docker compose up -d --build
  ```

4. 访问：
  - http://localhost:8000/
  - http://localhost:8000/health
  - http://localhost:8000/api/ports

停止与清理：

```powershell
docker compose down
```

## 🗂️ 代码结构概览

```
shipgame/
├── run.py                   # 桌面版便捷入口（Tkinter Demo 保留）
├── requirements.txt         # 统一依赖（Flask + MySQL + 领域逻辑）
├── Dockerfile               # 容器化入口（gunicorn 启动 Flask）
├── .dockerignore            # 构建忽略规则
├── backend/                 # Web 后端（Flask）
│   ├── app.py               # Flask 应用主入口，注册蓝图与 CORS
│   ├── api/                 # 纯 API 层（REST）
│   │   ├── ports.py         # 港口查询接口 /api/ports
│   │   └── state.py         # 游戏状态占位 /api/state
│   ├── services/            # 领域服务适配层（组合/封装 src 下逻辑）
│   │   └── game_service.py  # 港口等数据适配模型
│   └── README.md            # 后端说明
├── frontend/                # Web 前端资源
│   ├── templates/           # Jinja2 模板（服务器端渲染入口）
│   │   └── index.html       # 首页（Bootstrap + Font Awesome）
│   └── static/              # 静态资源（CSS/配置）
│       ├── style.css        # 全局样式（深色主题）
│       └── config.json      # 前端特性开关占位
├── db/                      # 数据库附属与说明
│   └── README.md            # 连接环境变量说明
├── src/                     # 核心领域逻辑（原始结构保留）
│   ├── config/              # 常量、环境配置
│   ├── database/            # DatabaseManager / MySQL 访问
│   ├── game/                # 回合制引擎与游戏机制
│   ├── models/              # 数据模型（港口/船只/货物等）
│   └── ui/                  # Tkinter 桌面演示（后续可选迁移到 web）
└── CHANGELOG.md             # 更新日志（含架构演进记录）
```

### 🔧 分层说明
| 层级 | 目录 | 作用 |
|------|------|------|
| 展示层 | `frontend/` | 模板 + 静态资源，使用 Bootstrap 与原生 ES6 Fetch 调用后端 API |
| 接口层 | `backend/api/` | 面向前端的 REST 接口（JSON）|
| 服务层 | `backend/services/` | 将领域对象转换为接口可用的数据结构，组合数据库调用与模型逻辑 |
| 领域层 | `src/` | 原有游戏规则、模型与回合制处理，保持与桌面版兼容 |
| 基础设施 | `src/database/`, `db/` | 数据库访问与连接配置说明 |

### 🌐 演进策略
1. 保留桌面版 (Tkinter) 以方便回溯与功能对照。
2. 新增 Web 层逐步覆盖查询、回合推进、订单签订等功能。
3. 完成核心 API 后，可考虑拆分 "写操作" 与 "读操作"，便于后续缓存与性能优化。
4. 后续引入 docker-compose 提供 MySQL 一键启动能力。
5. 等价迁移完成后再决定是否归档/移除桌面 UI。 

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
