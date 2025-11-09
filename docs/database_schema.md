# ShipGame 数据库设计草案

> 目标：当前使用 MySQL 作为后端，记录游戏运行过程中所有可用于玩法逻辑与后续深度学习的数据，保证远程部署稳定并兼容 Python 训练流程。

- **数据库实例**：MySQL 数据库 `shipgame`（主机 `120.79.176.151`，账号 `ShipGame`）。
- **访问驱动**：PyMySQL（MySQL 8.x），保留原有结构并支持 CSV / Parquet 导出。
- **命名约定**：蛇形命名；所有时间统一使用 UTC ISO8601 字符串。
- **主键策略**：除桥表外均为自增整数 `id`。
- **外键策略**：InnoDB 外键约束 + 业务侧校验。

## 1. 总览

- **数据库文件**：`ShipGame.db`（位于 `C:/ShipGameData`，Windows 默认可写）。
- **引擎**：内置 `sqlite3`，便于部署且容易导出为 CSV/Parquet。
- **命名约定**：蛇形命名；所有时间统一使用 UTC ISO8601 字符串。
- **主键**：除桥表外均为自增整型 `id`。
- **外键策略**：逻辑层约束 + SQLite 外键约束（启用 `PRAGMA foreign_keys=ON`）。

## 2. 核心回合数据

| 表名 | 关键字段 | 说明 |
| --- | --- | --- |
| `turns` | `id`, `started_at`, `ended_at`, `status`, `notes` | 记录每个回合的起止时间、状态（planned/running/closed）与摘要，作为其它动态表的时间轴锚点。 |
| `actions` | `turn_id`, `action_type`, `payload`, `result` | 玩家在回合中排定的操作（建造、签单、调度等），`payload/result` 使用 JSON 存储参数与结算结果，便于重放。 |

## 3. 港口与工人

| 表名 | 关键字段 | 说明 |
| --- | --- | --- |
| `ports` | `name`, `type`, `country`, `pos_x`, `pos_y`, `description`, `base_storage`, `base_dock_slots` | 港口静态信息，`type`：1=基地，2=普通NPC，3=走私。 |
| `port_state` | `port_id`, `turn_id`, `warehouse_capacity`, `warehouse_used`, `worker_count`, `worker_efficiency`, `dock_slots`, `research_speed`, `income`, `expense` | 每回合港口动态指标，用于 UI“港口”面板和回放。 |
| `workers` | `port_id`, `name`, `base_efficiency`, `skill_level`, `status` | 工人基本信息；`status` 可为 idle/assigned/training。 |
| `worker_assignments` | `worker_id`, `project_id`, `turn_id`, `efficiency_multiplier` | 记录某回合工人参与的建造或研究任务，体现多工人效率加成。 |
| `projects` | `port_id`, `project_type`, `target_id`, `required_work`, `progress`, `status`, `started_turn`, `completed_turn` | 建造或升级任务（船坞、仓库、港口设施、船体等），与工人关联。 |

## 4. 贸易与仓储

| 表名 | 关键字段 | 说明 |
| --- | --- | --- |
| `goods` | `name`, `category`, `rarity`, `buy_gold`, `buy_diamond`, `sell_gold`, `sell_diamond`, `base_shelf_life` | 商品静态信息，`category` 区分普通/违禁等。 |
| `companies` | `port_id`, `name`, `goods_id`, `lead_time_min`, `lead_time_max`, `licensing_required` | 生产商品的公司，含签单提前期范围与是否需要许可。 |
| `orders` | `company_id`, `sign_port_id`, `storage_port_id`, `goods_id`, `quantity`, `price_gold`, `price_diamond`, `lead_time_turns`, `signed_turn_id`, `delivery_due_turn`, `delivered_turn`, `shelf_life_turns`, `status`, `permission_status` | 订单主表，覆盖签订港、存放港、价格、保质期、许可状态与履约节点。 |
| `order_events` | `order_id`, `turn_id`, `event_type`, `data` | 订单生命周期日志（申请许可、获批、入库、过期等），便于后续数据挖掘。 |
| `warehouse_inventory` | `port_id`, `goods_id`, `turn_id`, `quantity`, `expires_turn`, `source` | 仓库库存快照，`source` 区分订单/市场/贸易等。 |

## 5. 经济与市场

| 表名 | 关键字段 | 说明 |
| --- | --- | --- |
| `market_state` | `port_id`, `goods_id`, `turn_id`, `price_gold`, `price_diamond`, `demand`, `supply`, `world_stock` | 市场行情的真实数据，用于 UI“行情”面板与训练数据。 |
| `intel_reports` | `port_id`, `goods_id`, `turn_id`, `report_type`, `reported_value`, `error_rate`, `researched_level` | 情报与预测（调查/预测），保存偏差率以便后续校正模型。 |

## 6. 船只与航线

| 表名 | 关键字段 | 说明 |
| --- | --- | --- |
| `ship_classes` | `name`, `cargo_capacity`, `normal_limit`, `forbidden_limit`, `speed_per_turn`, `build_cost`, `research_level_required` | 船只模板。 |
| `ships` | `class_id`, `name`, `home_port_id`, `status`, `current_port_id`, `current_turn_id` | 船只实例，`status`：idle/loading/sailing/docked/out_of_service。 |
| `voyages` | `ship_id`, `origin_port_id`, `destination_port_id`, `planned_distance`, `distance_remaining`, `departed_turn`, `arrival_turn`, `status` | 航行记录，用于计算抵达时间和停靠费用。 |
| `ship_cargo` | `ship_id`, `goods_id`, `quantity`, `loaded_turn`, `expires_turn`, `source_order_id` | 船只当前货物及保质期。 |
| `port_docking_log` | `ship_id`, `port_id`, `turn_id`, `fee_paid`, `duration_turns` | 外港停靠记录，支撑经济数据与限制。 |

## 7. 研究与科技

| 表名 | 关键字段 | 说明 |
| --- | --- | --- |
| `research_topics` | `name`, `category`, `description`, `max_level` | 研究方向（工人效率、船速、研究速度、行情调查、预测等）。 |
| `research_queue` | `port_id`, `topic_id`, `status`, `progress_points`, `required_points`, `started_turn`, `completed_turn` | 当前研究项目与进度。 |
| `research_effects` | `topic_id`, `level`, `effect_type`, `value` | 研究等级对游戏数值的影响表，供实际结算读取。 |

## 8. 玩家与经济汇总

| 表名 | 关键字段 | 说明 |
| --- | --- | --- |
| `player_state` | `turn_id`, `gold`, `diamond`, `rank`, `reputation`, `research_points` | 玩家资源与军衔快照。 |
| `financial_transactions` | `turn_id`, `category`, `amount_gold`, `amount_diamond`, `counterparty`, `reference_type`, `reference_id` | 经济流水，区分交易、建造、研究、停靠等，便于审计与训练。 |

## 9. 深度学习友好设计

- **快照视图**：提供 `VIEW`（或 Python 层函数）输出按回合聚合的数据帧，如 `vw_port_summary`, `vw_market_summary`，方便直接载入 `pandas` 或 `PyTorch` 数据管线。
- **数据导出**：辅助函数 `export_table(table_name, format="parquet")`，便于在 Windows 上与常见 DL 框架对接。
- **Index 设计**：按高频筛选字段建立索引，如 `orders (company_id)`, `market_state (port_id, goods_id, turn_id)`，保障后续 AI 训练时的查询效率。
- **审计字段**：所有主表附带 `created_at`, `updated_at` 字段，支持数据追踪与增量训练。

## 10. 后续扩展

1. **事件系统**：可追加 `events` / `event_effects` 表记录随机事件对市场或港口的影响。
2. **人机对战**：新增 `agent_strategies`、`agent_actions` 表，记录 AI 决策轨迹，为强化学习提供状态-动作-奖励序列。
3. **实验数据隔离**：通过 `scenarios` 表隔离不同测试用例或平衡性实验，便于对比分析。

---

该设计满足文档所述各系统的数据持久化需求，并为 Windows 平台上的深度学习训练预留了数据抽取与扩展空间。后续实现将基于此 schema 构建数据库管理模块。
