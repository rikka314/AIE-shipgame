![Shipgame · 远洋航季](.github/readme/banner.svg)

**[在线试玩《远洋航季》](https://rikka314.github.io/AIE-shipgame/)** · [桌面版启动](#桌面版启动) · [玩法设计](docs/gameplay_design.md) · [项目规划](PLANNING.md)

货物快到期了，远港的报价却更高。是就近卖出，还是多跑几回合？在这款回合制航海贸易游戏里，你要经营港口、签下订单，安排船队在变化的行情中赚取利润和声望。

网页版从 [gh-pages](https://github.com/rikka314/AIE-shipgame/tree/gh-pages) 独立发布。当前 `main` 分支保存 Python 与 Tkinter 桌面原型，下面的说明适用于桌面版。

## 一回合要做哪些决定

| 决策 | 需要权衡的条件 |
| --- | --- |
| [扩建港口](docs/construction_parameters.md) | 工人效率与协作、仓库容量、泊位数量共同决定建设进度和吞吐量。 |
| [采购货物](docs/market_catalog.md) | 对照各港口的供需和价格，算上交货提前期、跨港许可和保质期。 |
| [安排船期](docs/ships_catalog.md) | 船只按回合推进。靠港后可以就地出售，也可以把货物运回本港储存。 |
| [投入研究](docs/research_catalog.md) | 在提高工人效率、增强船只动力和获取市场情报之间分配预算。 |

同一回合可以安排多项指令。确认后统一结算，再根据新的库存、船期和行情调整计划。

## 桌面版启动

需要 Python 3.10 或以上、Tkinter 和独立的 MySQL 数据库。Windows、macOS 和 Linux 都需具备 Tk 支持。Python 依赖见 [requirements.txt](requirements.txt)。

> **先配置自己的测试数据库。** 请勿使用默认的远程数据库配置。初始化会写入数据，`--reset` 会清空已有表。请先确认连接的是你有权使用的独立测试库。

1. 设置 `SHIPGAME_DB_HOST`、`SHIPGAME_DB_PORT`、`SHIPGAME_DB_USER`、`SHIPGAME_DB_PASSWORD` 和 `SHIPGAME_DB_NAME`。需要调整字符集时再设置 `SHIPGAME_DB_CHARSET`。
2. 在仓库根目录安装依赖，首次运行时向空库写入港口、商品、公司、研究项目和初始行情。

   ```bash
   python -m pip install -r requirements.txt
   python scripts/init_database.py
   ```

3. 启动桌面版。也可以使用 `python -m src.main`。

   ```bash
   python run.py
   ```

<details>
<summary>数据导出与市场分析</summary>

[数据库模块](src/database/db.py) 可将行情表导出到当前工作目录，供后续分析或模型训练使用。导出为 Parquet 或 DataFrame 时还需要 pandas 等可选依赖。表结构见[数据库设计](docs/database_schema.md)。

```python
from src.database import DatabaseManager

db = DatabaseManager()
db.export_table("market_state", format="csv")
```

</details>

## 开发与协作

从 [run.py](run.py) 进入 [src/main.py](src/main.py)。[游戏逻辑](src/game/)负责数据模型、数据加载、引擎和动作队列，[界面](src/ui/)负责港口和航线交互，[saves/](saves/) 保存运行时存档。目录职责见[项目文件指南](docs/project_file_guide.md)。

课程成员可以在课内或群内讨论分工，查看[待办清单](TASKLIST.md)，也欢迎通过 [Issues](https://github.com/rikka314/AIE-shipgame/issues) 报告问题或提出建议。
