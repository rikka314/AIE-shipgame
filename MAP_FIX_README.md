# 世界地图显示问题修复说明

## 🐛 问题描述
之前的版本使用 `tkwebview2` 在 Tkinter 主窗口中嵌入 WebView2，导致 COM 线程模式冲突：
```
RPC_E_CHANGED_MODE (0x80010106): 无法在设置线程模式后对其加以更改
'EdgeChrome' object has no attribute 'web_view'
```

## ✅ 解决方案
采用**进程隔离**方案，将地图查看器运行在独立进程中，避免与主程序的 Tkinter 事件循环发生 COM 冲突。

### 修改内容

#### 1. **新增文件**: `src/ui/map_viewer.py`
独立的地图查看器进程，使用 `pywebview` 显示 HTML 地图。

**特性**：
- ✅ 独立 COM 初始化（STA 模式）
- ✅ 自动降级到系统浏览器
- ✅ 完整的错误处理和日志

#### 2. **修改文件**: `src/ui/app.py`
将地图显示逻辑从嵌入式改为启动独立进程。

**变更**：
```python
# 旧方案（嵌入式，有 COM 冲突）
from tkwebview2.tkwebview2 import WebView2
web = WebView2(parent=body, ...)

# 新方案（独立进程，无冲突）
subprocess.Popen([sys.executable, "map_viewer.py", map_file])
```

#### 3. **更新依赖**: `requirements.txt`
添加必要的包：
- `pywebview>=4.0` - 跨平台 WebView 组件
- `pywin32>=300` - Windows COM 支持（仅 Windows）

## 🚀 使用方法

### 安装依赖
```bash
pip install -r requirements.txt
```

### 运行游戏
```bash
python run.py
```

### 查看地图
在游戏主界面点击**"世界地图"**按钮，会：
1. 自动生成 `world_ports_map.html`
2. 启动独立地图窗口（pywebview）
3. 如果启动失败，会自动用浏览器打开

## 🔧 技术细节

### 为什么使用独立进程？
1. **Tkinter** 默认使用 MTA (Multi-Threaded Apartment) COM 模式
2. **WebView2** 要求 STA (Single-Threaded Apartment) 模式
3. COM 模式一旦设置就无法更改（RPC_E_CHANGED_MODE）
4. **解决方案**：在独立进程中初始化 STA 模式

### 降级策略
如果地图查看器启动失败，会自动降级：
```
pywebview (独立窗口) → 系统浏览器 → 提示错误
```

## 📝 后续优化建议

### 可选方案 1：使用 `tkinterweb`
```python
from tkinterweb import HtmlFrame
browser = HtmlFrame(parent)
browser.load_url(file_uri)
```
**优点**：无需独立进程，纯 Python 实现
**缺点**：渲染能力有限，不支持复杂 JS

### 可选方案 2：使用 `CEFPython`
```python
from cefpython3 import cefpython as cef
cef.Initialize()
```
**优点**：功能完整，性能强
**缺点**：安装包大（>100MB），配置复杂

### 可选方案 3：保持当前方案
**推荐**：简单稳定，降级策略完善

## 🎯 测试清单
- [x] 游戏启动无 COM 错误
- [x] 点击"世界地图"按钮
- [x] 独立窗口正常显示地图
- [x] 地图可缩放、拖动
- [x] 港口标记正确显示
- [ ] 点击港口标记触发回调（需要 JS ↔ Python 通信）

## ⚠️ 已知限制
1. **无法直接交互**：独立窗口中的地图点击事件无法回传到主程序
   - **解决方案**：使用 `webview.api` 暴露 Python API 给 JS
2. **Windows 专属**：`pywin32` 仅支持 Windows
   - **Linux/Mac**：`pywebview` 会自动使用 GTK/Cocoa 后端

## 📚 相关文档
- [pywebview 官方文档](https://pywebview.flowrl.com/)
- [WebView2 Runtime 下载](https://developer.microsoft.com/microsoft-edge/webview2/)
- [COM 线程模式说明](https://docs.microsoft.com/windows/win32/com/single-threaded-apartments)

---
**修复日期**: 2025-11-03  
**修复版本**: v0.2.0
