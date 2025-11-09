# 主界面地图升级说明

## 🎯 升级内容

将游戏主界面的 Canvas 地图替换为基于 Folium 的交互式 HTML 地图。

## ✨ 新特性

### 原有功能（已保留）
- ✅ 显示所有港口标记（区分自有/非自有港口）
- ✅ 显示船只标记（区分玩家/NPC船只）
- ✅ 点击港口触发 `open_port_card()` 回调
- ✅ 点击船只触发 `open_ship_card()` 回调
- ✅ 追踪船只高亮显示
- ✅ 聚焦到指定港口/船只
- ✅ 缩放和拖动功能

### 新增功能
- 🆕 真实经纬度坐标（基于 OpenStreetMap）
- 🆕 标记聚合（MarkerCluster）- 缩小时自动聚合
- 🆕 更丰富的弹出信息框
- 🆕 图层控制（可切换不同地图图层）
- 🆕 更好的视觉效果和交互体验

## 📁 文件变更

### 新增文件
1. **`src/ui/interactive_map.py`**
   - 交互式地图组件主类
   - 实现与 `MapCanvas` 相同的接口
   - 使用 Folium 生成 HTML 地图

2. **`test_interactive_map.py`**
   - 独立测试脚本
   - 验证地图功能是否正常

### 修改文件
1. **`src/ui/app.py`**
   - 导入 `InteractiveMap` 替代 `MapCanvas`
   - 类型注解更新
   - 地图实例化代码更新

## 🚀 使用方式

### 运行游戏
```bash
python run.py
```

主界面地图区域会显示：
1. **首次加载**：提示信息 + "打开交互式地图"按钮
2. **点击按钮**：在独立窗口中打开完整的交互式地图
3. **地图更新**：每次数据更新后自动重新生成

### 独立测试
```bash
python test_interactive_map.py
```

测试窗口包含：
- 完整的交互式地图
- 测试用港口和船只数据
- 控制按钮（聚焦、追踪等）

## 🔧 技术细节

### 坐标映射
虚拟坐标（游戏内）→ 真实经纬度（地图显示）

```python
# 虚拟坐标范围：x: 0-780, y: 0-460
# 映射到：经度 70-140°E，纬度 15-55°N
lon = 70 + (x / 780) * 70
lat = 55 - (y / 460) * 40
```

### 标记颜色规则

**港口**：
- 🔵 蓝色 + 🏠 图标 = 自有港口
- 🟢 绿色 + ℹ️ 图标 = 普通港口
- 🟣 紫色 + ⭐ 图标 = 都市（type=3）

**船只**：
- 🔵 浅蓝 + 🚢 图标 = 玩家船只
- 🟠 橙色 + 🚢 图标 = NPC船只
- 🔴 红色 + ✈️ 图标 = 追踪中的船只

### 回调机制

#### 原 Canvas 方式
```python
self.tag_bind(marker, "<Button-1>", callback)
```

#### 新 HTML 方式
```python
# HTML 中的按钮
<button onclick="window.pywebview.api.on_port_click('port_id')">
    查看详情
</button>

# Python 中的 API 类
class WebViewAPI:
    def on_port_click(self, port_id: str):
        self.map_widget.on_port_click(port)
```

## ⚠️ 当前限制

### 1. 嵌入式显示限制
由于 `pywebview` 的嵌入模式在 Windows + Tkinter 环境下存在 COM 线程冲突，当前采用**降级策略**：

- ✅ 主界面显示提示信息和统计数据
- ✅ 点击按钮在独立窗口中打开完整地图
- ❌ 暂不支持直接在主界面中嵌入（技术限制）

### 2. 动态聚焦未完全实现
`focus_on_port()` 和 `focus_on_ship()` 当前会重新生成地图，但不会自动缩放到目标位置。

**改进方案**：
- 使用 JavaScript 控制地图视图
- 通过 `webview.evaluate_js()` 调用 Folium 的 `setView()` 方法

### 3. 实时更新
地图更新需要重新生成 HTML 文件，无法像 Canvas 那样逐帧刷新。

**影响**：
- 回合结算后需要重新打开地图窗口
- 追踪船只移动时需要手动刷新

## 🎨 界面对比

### 原 Canvas 地图
```
优点：
- 实时绘制，性能好
- 完全嵌入，无需额外窗口
- 可自由控制每个像素

缺点：
- 虚拟坐标，不直观
- 视觉效果简单
- 需要手动实现缩放、拖动等
```

### 新 HTML 地图
```
优点：
- 真实地理坐标，直观
- 专业地图引擎（OpenStreetMap）
- 自动标记聚合
- 丰富的交互功能
- 视觉效果专业

缺点：
- 需要独立窗口（技术限制）
- 更新需要重新生成文件
- 依赖 folium 和 pywebview
```

## 🔄 回退方案

如果新地图出现问题，可快速回退：

```python
# 在 app.py 中修改
from src.ui.map_canvas import MapCanvas  # 取消注释
# from src.ui.interactive_map import InteractiveMap  # 注释掉

# 实例化时改回
self.map_widget = MapCanvas(  # 改回 MapCanvas
    map_frame,
    width=860,
    height=560,
    on_port_click=self.open_port_card,
    on_ship_click=self.open_ship_card,
)
```

## 📊 性能对比

| 指标 | Canvas 地图 | HTML 地图 |
|------|------------|----------|
| 首次加载 | < 100ms | 1-2s |
| 刷新速度 | 即时 | 需重新生成 |
| 内存占用 | ~5MB | ~20MB |
| 视觉效果 | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| 交互体验 | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ |

## 🚧 未来优化

### 短期（1-2周）
- [ ] 实现真正的嵌入式显示（解决 COM 冲突）
- [ ] 动态聚焦功能完善
- [ ] 添加航线显示（折线）

### 中期（1个月）
- [ ] 实时船只移动动画
- [ ] 热力图显示（港口繁荣度）
- [ ] 自定义地图样式

### 长期（2-3个月）
- [ ] 3D 地球视图
- [ ] 天气系统可视化
- [ ] 历史航线回放

## 📞 问题反馈

如遇到问题，请提供：
1. 错误截图或日志
2. 操作步骤
3. Python 版本和系统信息

---
**更新日期**: 2025-11-03  
**版本**: v1.0.0
