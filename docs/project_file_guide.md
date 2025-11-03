# 项目文件使用说明

面向首次参与项目的同学，下面介绍仓库中各目录与文件的用途、典型操作方式，以及需要注意的事项。建议在开发前通读一遍，明确自己要修改的模块所处位置。

## 1. 目录总览

```text
shipgame/
├── README.md                # 项目介绍与快速上手
├── PLANNING.md              # 长期规划
├── TASKLIST.md              # 当前任务清单
├── requirements.txt         # Python 依赖（目前仅标准库）
├── run.py                   # 本地启动 Demo 的入口
├── ShipGame.spec            # Windows 打包配置（PyInstaller）
├── ShipGame_mac.spec        # macOS 打包配置（PyInstaller）
├── assets/                  # UI 所需的图片、图标等静态资源
├── docs/                    # 设计文档与数据字典
├── saves/                   # 运行时生成的存档（默认忽略，仓库仅保留 .gitkeep 占位）
├── scripts/                 # 运维脚本与辅助工具（如数据库初始化）
└── src/                     # 核心源码
    ├── config/              # 各类配置、初始数据与参数
    ├── database/            # SQLite 管理与导出工具
    ├── game/                # 回合制核心逻辑（引擎、动作、数据模型）
    ├── models/              # 旧版 Demo 中的简单业务对象
    ├── services/            # 存档、对象生成等服务层
    └── ui/                  # Tkinter 图形界面
```

> 提示：`build/`、`dist/`、`__pycache__/`、二进制安装包等临时产物会被忽略，不再提交到 GitHub，需要时请本地重新生成。

## 2. 根目录关键文件

- `README.md`：阅读顺序推荐第一篇，包含项目背景、核心特色、运行方法和数据库初始化说明。
- `PLANNING.md` / `TASKLIST.md`：分别记录设计展望与短期任务，领任务或更新进度时请同步维护。
- `requirements.txt`：后续如果引入第三方依赖，请在此声明。
- `run.py`：Tkinter Demo 的脚本入口，等价于 `python -m src.main`。
- `ShipGame.spec` / `ShipGame_mac.spec`：使用 PyInstaller 打包 Windows / macOS 客户端时引用的配置文件，保存了入口脚本、图标等信息。
- `共创参数清单_v0.1.md`、`机制草案_v0.1.md`、`游戏数据与机制.md`：早期设计文档，作为背景材料保留。

## 3. 运行与数据目录

- `saves/`：存档目录。仓库仅包含一个 `.gitkeep` 占位文件以保证目录存在。  
  - 实际运行时会在该目录生成玩家自定义存档（JSON）。  
  - Git 忽略了 `saves/` 内的其他文件，避免将个人存档提交到远端。
- 本地数据库：脚本会在
  - Windows：`C:/ShipGameData/ShipGame.db`
  - macOS/Linux：`~/ShipGameData/ShipGame.db`
  自动创建并写入基础数据。该目录不在仓库中，需要时运行 `python scripts/init_database.py --reset` 重新初始化。

## 4. docs/ 设计文档

`docs/` 内整理了每个系统的设计稿与数据字典，适合作为策划与程序之间的对照表：

- `docs/gameplay_design.md`：新版玩法整体说明。
- `docs/database_schema.md`：数据库表结构、字段解释。
- `docs/*.md`（economy / market / ships / intel / research 等）：对应 `src/config` 中 JSON 的文字说明，便于理解数据格式。
- `docs/ui_design_overview.md` 与 `docs/ui_development_tasks.md`：界面原型与开发任务拆分。

如果需要新增文档，请在该目录下创建，并在 `README.md` 或本指南中补充链接。

## 5. scripts/ 运维脚本

- `scripts/init_database.py`：初始化或重置 SQLite 数据库，填充港口、货物、公司、研究等基础数据。  
  - 常用命令：`python scripts/init_database.py --reset`
- `scripts/__init__.py`：占位文件，使 `scripts` 成为可导入的包（留给后续扩展）。

建议将后续的维护脚本（如数据导出、批量生成工具）统一放入此目录。

## 6. src/ 核心源码

### 6.1 `src/main.py`

Tkinter 程序的入口模块，负责创建 `GameGUI` 实例。`run.py` 会直接调用它。

### 6.2 `src/config/`

统一管理所有游戏配置、初始数据与常量，按模块拆分：

- `constants.py`：全局常量（初始金币、默认英雄、存档路径等）。
- `__init__.py`：对外暴露各子模块的加载函数，便于外部统一导入。
- `economy/`：经济相关的目录、JSON 数据与加载逻辑。
- `init/`：初始状态（难度预设、起始物资、初始船只等）。
- `intel/`：情报系统设定。
- `parameters/`：`global_parameters.json` 与参数仓库工具 `ParameterStore`，用于策划调整数值。
- `research/`：研究主题与效果。
- `ships/`：船只类型、属性等配置。
- `system/`：系统稳定性、治安等宏观指标。
- `world/`：港口目录、港口参数。

> 编辑配置时，务必同步更新对应的 JSON 与说明文档，确保数据与设计保持一致。

### 6.3 `src/database/`

- `db.py`：封装 SQLite 连接、建表语句（DDL）、数据导入导出工具（如 `DatabaseManager.export_table`）。  
- `__init__.py`：导出 `DatabaseManager`、`SCHEMA_VERSION` 等常量。

### 6.4 `src/game/`

新版数据驱动玩法的核心：

- `models.py`：定义商品、港口、订单、工人、项目、船只等数据模型。
- `actions.py`：描述一回合内可执行的动作与调度逻辑。
- `engine.py`：回合推进、订单履约、研究与建造等结算流程。
- `data_loader.py`：从配置或数据库加载模型所需数据。
- `__init__.py`：对外导出常用入口。

### 6.5 `src/services/`

- `generators.py`：创建初始玩家状态、默认港口与船只等工具。
- `persistence.py`（旧 Demo 中使用）：提供存档读取、保存、列出现有存档等逻辑。

### 6.6 `src/models/`

在早期 Demo 中使用的轻量级数据类（`Cargo`、`Port`、`Ship`等）。后续如果全部迁移到 `src/game/models.py`，可视情况合并或淘汰。

### 6.7 `src/ui/`

- `app.py`：Tkinter 主界面，负责渲染港口列表、订单管理、研究界面等。
- `map_canvas.py`：自定义的可拖拽、缩放的世界地图画布组件。
- 该目录还可以放置未来的弹窗、组件等 UI 模块。

### 6.8 其他模块

- `src/services/persistence.py` 等旧文件当前主要服务于 Demo，需要改造或替换时请在任务列表中标记。

## 7. 新成员协作建议

1. **环境准备**：`python run.py` 可直接启动 Demo，若提示数据库缺失，先执行 `python scripts/init_database.py --reset`。
2. **编辑配置**：修改 `src/config` 中的 JSON 后，优先编写小脚本或单元测试验证格式，再运行 Demo 观察效果。
3. **提交规范**：临时文件、构建产物不进入仓库；已在 `.gitignore` 中统一忽略，如需共享成果请提交源码或文档。
4. **文档同步**：功能开发完成后，请在 `docs/` 增补说明，或更新本指南中的相关条目，便于后续成员查阅。

如对目录归属或开发流程有疑问，可在项目群或 GitHub Issues 中留言讨论。
