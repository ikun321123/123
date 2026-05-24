# Backend

主后端负责：

- 创建与恢复 `run`
- 管理统一 `RunState`
- 编排异步任务流
- 冻结 `RetrievalSnapshot`
- 生成 `LearningPlanSkeleton`
- 推送 `SSE`
- 处理单卡补全、取消与追问

模块结构参考：

- `docs/2026-05-09-backend-module-structure.md`
- `docs/2026-05-09-backend-state-machine.md`
- `docs/2026-05-09-backend-api-and-sse-contract.md`

## Persistence Modes

- `APP_STORAGE_MODE=sqlite` uses `APP_SQLITE_PATH` and enables startup recovery for persisted runs and tasks.
- `APP_STORAGE_MODE=memory` keeps the previous in-memory behavior for fast tests and local debugging.
- `APP_SQLITE_PATH` defaults to `backend/data/app.db` when SQLite mode is active.

## Live GLM Regression Test

The live GLM regression test is optional and skipped by default.

It verifies that the real `glm-5.1` card-generation path completes successfully and that the schema-sensitive card bodies remain `ready`, including:

- `knowledge_map`
- `practice_set`
- `extension_reading`
- `project_brief`
- `media_asset`

Required environment variables:

- `LIVE_LLM_REGRESSION=true`
- `LLM_ENABLED=true`
- `LLM_API_STYLE=chat_completions`
- `LLM_API_KEY`
- `LLM_BASE_URL`
- `LLM_MODEL`

Example command:

```powershell
$env:LIVE_LLM_REGRESSION='true'
$env:LLM_ENABLED='true'
$env:LLM_API_STYLE='chat_completions'
$env:LLM_API_KEY='your_real_key'
$env:LLM_BASE_URL='https://open.bigmodel.cn/api/paas/v4'
$env:LLM_MODEL='glm-5.1'
./.venv/Scripts/python -m unittest tests.test_live_glm_card_generation
```
