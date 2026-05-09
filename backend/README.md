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

