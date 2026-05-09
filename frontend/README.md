# Frontend

前端负责：

- 左侧聊天副驾驶
- 右侧学习工作台
- `SSE` 状态消费
- 资源卡片渲染
- 局部补全交互

组件结构参考：

- `docs/2026-05-09-frontend-component-tree.md`

## 当前已接通的最小页面

当前最小页面已经支持：

- 左侧输入区提交 `POST /api/runs`
- 读取 `GET /api/runs/{run_id}`
- 订阅 `GET /api/runs/{run_id}/stream`
- 在右侧展示：
  - 学习包总览
  - 学习阶段
  - 第一张讲解卡
  - 依据摘要

## 运行

```powershell
cd C:\Users\26719\Desktop\work\frontend
npm install
npm run dev
```

默认会连接：

- `http://127.0.0.1:8000`

所以需要先确保 backend 已经启动。
