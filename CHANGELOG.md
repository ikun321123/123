# Changelog

## [0.1.0.1] - 2026-05-09

### Fixed
- 现在后端提供 `GET /health`，本地服务和健康检查工具可以正确确认服务存活。
- 现在 `backend/tests/smoke_check.py` 会推进异步编排流程，再校验最终完成态，避免把 `pending` 误判为失败。

