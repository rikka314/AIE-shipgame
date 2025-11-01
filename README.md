# 航海贸易游戏

一个围绕航线规划与动态经济的策略贸易游戏。玩家需要在世界各港口之间买进卖出、规划最优航线并与其他商队互动，目标是在有限回合内积累最高财富与声望。

> 若想了解完整的设计蓝图，请查看 [PLANNING.md](./PLANNING.md)；当前待办任务追踪可见 [TASKLIST.md](./TASKLIST.md)。

## 🎮 核心特色

- **航线规划**：绘制连接港口的贸易路线，规则要求航线不能互相交叉。
- **动态经济**：港口商品价格随供需波动，考验玩家对时机的把握。
- **多身份玩法**：可以扮演商人或海盗，通过贸易、信息差或战斗获取利益。
- **活跃世界**：NPC 商船会自主行动，随机事件（繁荣/萧条等）会改变全局市场。

## 🚀 快速体验 Demo

当前仓库内包含一个 Tkinter 版本的 Demo，用于验证核心循环与界面流程。

### 环境要求

- Python 3.10+
- 操作系统需支持 Tkinter（Windows/macOS/Linux；若提示缺失，请先安装系统自带 Tk）

### 启动方式

在项目根目录执行：

```bash
python run.py
# 或
python -m src.main
```

首次运行时会自动创建 `saves/` 目录，玩家自定义存档列表会记录在 `saves/custom_saves.json`。

### macOS 打包 (DMG)

需要先安装 PyInstaller：

```bash
pip install --user pyinstaller
```

然后执行打包脚本：

```bash
scripts/build_mac_dmg.sh
```

脚本会在 `dist/ShipGame-mac.dmg` 生成可在 macOS 上安装的镜像，同时中间产物位于 `build/mac/` 与 `dist/mac/`。

## 🗂️ 代码结构概览

```
shipgame/
├── run.py                # 入口脚本（便捷执行）
├── requirements.txt      # 依赖说明（目前仅标准库）
├── saves/                # 运行时生成的存档目录
└── src/
    ├── config/           # ConfigLayer：常量与默认配置
    │   └── constants.py
    ├── models/           # DomainModels：货物/港口/船只等业务对象
    │   ├── cargo.py
    │   ├── port.py
    │   └── ship.py
    ├── services/         # GameServices：初始化与存档工具
    │   ├── generators.py
    │   └── persistence.py
    ├── ui/               # UIRoot / UIDialogs：Tk 主界面与交互
    │   └── app.py
    └── main.py           # EntryPoint：启动 Tk 应用
```

资源建议：
- 美术或图标可放在 `assets/`（例如 `assets/icons/`）。
- 后续航线绘制模块可在 `src/ui/` 下扩展新的界面组件并由 `GameGUI.show_route_planner()` 调用。

## 🤝 如何参与

- 课程内讨论或在群内沟通需求与分工。
- 在 GitHub Issues 中提交 Bug/功能请求，或领取现有任务。
- 设计文档、长期规划请参阅 [PLANNING.md](./PLANNING.md)。

## 📬 联系方式

- Bug 反馈与功能建议：请通过 [Issues](https://github.com/rikka314/AIE-shipgame/issues) 提交。
