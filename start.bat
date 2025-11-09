@echo off
echo ============================================================
echo   航海贸易游戏 - 快速启动
echo ============================================================
echo.
echo [1] 启动游戏（新交互式地图）
echo [2] 测试交互式地图组件
echo [3] 测试独立地图查看器
echo [4] 退出
echo.
set /p choice=请选择 (1-4): 

if "%choice%"=="1" goto game
if "%choice%"=="2" goto test_map
if "%choice%"=="3" goto test_viewer
if "%choice%"=="4" goto end

:game
echo.
echo 正在启动游戏...
python run.py
goto end

:test_map
echo.
echo 正在测试交互式地图组件...
python test_interactive_map.py
goto end

:test_viewer
echo.
echo 正在生成测试地图...
python -c "from pathlib import Path; import folium; m=folium.Map([30,115],zoom_start=4); folium.Marker([31.2,121.5],popup='上海').add_to(m); m.save('test_viewer_map.html'); print('✓ 地图已生成: test_viewer_map.html')"
echo.
echo 正在启动地图查看器...
python src/ui/map_viewer.py test_viewer_map.html
goto end

:end
echo.
pause
