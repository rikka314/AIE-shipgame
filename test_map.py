# -*- coding: utf-8 -*-
"""
快速测试地图查看器
"""
import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def test_map_viewer():
    """测试地图查看器是否正常工作"""
    from src.config.world import PORT_LATLON_PATH, load_port_latlon, DEFAULT_PORT_LATLON
    import folium
    
    print("=" * 60)
    print("世界地图查看器测试")
    print("=" * 60)
    
    # 1. 加载港口坐标数据
    print("\n[1/4] 加载港口坐标数据...")
    port_latlon = load_port_latlon(PORT_LATLON_PATH) or DEFAULT_PORT_LATLON.copy()
    print(f"✓ 已加载 {len(port_latlon)} 个港口坐标")
    
    # 2. 生成测试地图
    print("\n[2/4] 生成测试地图 HTML...")
    test_map = folium.Map(
        location=[30, 115],  # 中国中部
        zoom_start=4,
        tiles='OpenStreetMap'
    )
    
    # 添加港口标记
    for port_name, (lat, lon) in port_latlon.items():
        folium.Marker(
            location=[lat, lon],
            popup=f"<b>{port_name}</b>",
            tooltip=port_name,
            icon=folium.Icon(color='blue', icon='info-sign')
        ).add_to(test_map)
    
    # 保存到临时文件
    test_html = project_root / "test_world_map.html"
    test_map.save(str(test_html))
    print(f"✓ 地图已保存到: {test_html}")
    
    # 3. 测试独立查看器
    print("\n[3/4] 启动独立地图查看器...")
    print("    (应该会打开一个新窗口)")
    
    import subprocess
    viewer_script = project_root / "src" / "ui" / "map_viewer.py"
    
    if not viewer_script.exists():
        print(f"✗ 错误：查看器脚本不存在: {viewer_script}")
        return False
    
    try:
        # 启动查看器进程
        process = subprocess.Popen(
            [sys.executable, str(viewer_script), str(test_html)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        print(f"✓ 查看器进程已启动 (PID: {process.pid})")
        print("    请检查是否出现地图窗口...")
        print("    关闭地图窗口后，测试将继续...")
        
        # 等待进程结束
        stdout, stderr = process.communicate()
        
        if stdout:
            print(f"\n    [查看器输出]\n{stdout}")
        if stderr:
            print(f"\n    [查看器错误]\n{stderr}")
        
        if process.returncode == 0:
            print("✓ 查看器正常退出")
        else:
            print(f"⚠ 查看器退出码: {process.returncode}")
        
    except Exception as e:
        print(f"✗ 启动失败: {e}")
        return False
    
    # 4. 检查依赖
    print("\n[4/4] 检查依赖包...")
    
    deps_ok = True
    
    try:
        import webview
        print(f"✓ pywebview {webview.__version__}")
    except ImportError:
        print("✗ pywebview 未安装 (pip install pywebview)")
        deps_ok = False
    
    try:
        import win32com
        print("✓ pywin32 (Windows COM 支持)")
    except ImportError:
        if sys.platform == 'win32':
            print("⚠ pywin32 未安装 (pip install pywin32)")
            deps_ok = False
        else:
            print("- pywin32 (非 Windows 平台)")
    
    try:
        import folium
        print(f"✓ folium {folium.__version__}")
    except ImportError:
        print("✗ folium 未安装 (pip install folium)")
        deps_ok = False
    
    # 总结
    print("\n" + "=" * 60)
    if deps_ok:
        print("✓ 测试完成！所有依赖正常")
        print("\n提示：")
        print("  - 如果看到了地图窗口 → 修复成功！")
        print("  - 如果自动打开了浏览器 → 降级方案生效")
        print("  - 如果什么都没发生 → 请检查错误日志")
    else:
        print("⚠ 部分依赖缺失，请先安装")
        print("\n运行: pip install -r requirements.txt")
    print("=" * 60)
    
    return deps_ok

if __name__ == '__main__':
    try:
        test_map_viewer()
    except KeyboardInterrupt:
        print("\n\n测试中断")
    except Exception as e:
        print(f"\n✗ 测试失败: {e}")
        import traceback
        traceback.print_exc()
