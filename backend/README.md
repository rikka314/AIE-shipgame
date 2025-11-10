# Backend (Flask)

Flask 应用为 Web 层提供基础 API 与模板渲染。

## Endpoints
- `GET /health` 健康检查
- `GET /api/ports` 港口列表（来源 `src/config/constants.py`）
- `GET /` 渲染首页模板 `frontend/templates/index.html`

## 开发运行
```powershell
python backend/app.py  # 开发模式 (debug=True)
```

或使用 gunicorn（生产/容器）
```powershell
gunicorn backend.app:app --bind 0.0.0.0:8000 --workers 2 --threads 4
```

## 目录结构
- `app.py` Flask 主入口
- 静态与模板：位于 `../frontend` 下

## 未来计划
- 增加回合推进、订单、研究等业务 API
- 集成 MySQL 持久层 (`src/database/db.py`)
- 引入简单身份认证 / 会话管理
