# -*- coding: utf-8 -*-
"""
独立的世界地图查看器
使用 pywebview 在独立进程中显示地图，避免与 Tkinter 的 COM 线程冲突
"""
import sys
import os
from pathlib import Path

def main():
    """启动地图查看器"""
    if len(sys.argv) < 2:
        print("用法: python map_viewer.py <html_file_path>")
        sys.exit(1)
    
    html_path = Path(sys.argv[1])
    
    if not html_path.exists():
        print(f"错误：地图文件不存在: {html_path}")
        sys.exit(1)
    
    try:
        # Windows 上需要初始化 COM 为 STA 模式
        if sys.platform == 'win32':
            import pythoncom
            # STA 模式 (Single-Threaded Apartment)
            pythoncom.CoInitialize()
        
        # 使用 pywebview（推荐方案）
        import webview
        
        print(f"[MapViewer] 正在加载地图: {html_path}")
        
        window = webview.create_window(
            '世界地图 (可交互)',
            str(html_path),
            width=1200,
            height=800,
            resizable=True,
            # 不设置 frameless，保留标题栏和控制按钮
        )
        
        # 启动 webview（阻塞直到窗口关闭）
        webview.start(
            debug=False,  # 设为 True 可打开开发者工具
            # Windows 上会自动选择 EdgeChrome 引擎
        )
        
        print("[MapViewer] 地图窗口已关闭")
            
    except ImportError as e:
        print(f"[MapViewer] pywebview 未安装或初始化失败: {e}")
        print("[MapViewer] 正在使用系统浏览器打开...")
        
        # 降级方案：用系统浏览器打开
        import webbrowser
        webbrowser.open(html_path.as_uri())
        
    except Exception as e:
        print(f"[MapViewer] 启动失败: {e}")
        import traceback
        traceback.print_exc()
        
        # 最后的降级方案：用系统浏览器打开
        try:
            import webbrowser
            print("[MapViewer] 尝试使用系统浏览器...")
            webbrowser.open(html_path.as_uri())
        except:
            print("[MapViewer] 所有方案均失败")
    
    finally:
        # 清理 COM
        if sys.platform == 'win32':
            try:
                import pythoncom
                pythoncom.CoUninitialize()
            except:
                pass

if __name__ == '__main__':
    main()
