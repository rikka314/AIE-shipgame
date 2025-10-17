# 航海贸易游戏 Demo

一个使用 Tkinter 实现的港口贸易模拟 Demo。重构后项目按照模块职责进行划分，便于后续讨论与扩展。

## 目录结构

```
shipgame/
├── run.py                # 入口脚本（便捷执行）
├── requirements.txt      # 依赖说明
├── saves/                # 运行时自动生成的存档目录
└── src/
    ├── config/           # ConfigLayer：常量与初始配置
    │   └── constants.py
    ├── models/           # DomainModels：核心业务对象
    │   ├── cargo.py
    │   ├── port.py
    │   └── ship.py
    ├── services/         # GameServices：存档与初始化逻辑
    │   ├── generators.py
    │   └── persistence.py
    ├── ui/               # UIRoot / UIDialogs：Tk 主界面及交互
    │   └── app.py
    └── main.py           # EntryPoint：启动 Tk 应用
```

## 环境要求

- Python 3.10+
- 操作系统需支持 Tkinter（Windows/macOS/Linux 均可，若缺失请先安装系统自带的 Tk）

`requirements.txt` 没有列出额外三方包，标准库已满足运行需求。

## 运行方式

在项目根目录执行：

```bash
python run.py
# 或
python -m src.main
```

首次运行时会自动创建 `saves/` 目录，并将自定义存档列表保存到 `saves/custom_saves.json`。

## 游戏简介

- 从「存档选择 → 模式选择 → 英雄选择 → 主界面」逐步进入游戏。
- 主界面展示当前港口位置、资金、军衔等状态，可进入交易所进行买卖。
- 普通货物（金币结算）与违禁货物（钻石结算）分别受船舱上限限制：普通 3 件、违禁 1 件。
- 存档功能会将当前状态保存为 `saves/<存档名>.json`，支持删除自定义存档。

如需扩展功能，可按上方模块分区（ConfigLayer / DomainModels / GameServices / UIRoot / UIDialogs / EntryPoint）讨论与定位。
