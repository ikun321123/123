# Frontend

This app is responsible for:

- The left-side copilot chat experience
- The right-side learning workspace
- `SSE` state consumption
- Resource card rendering
- Local follow-up interactions

Component structure reference:

- `docs/2026-05-09-frontend-component-tree.md`

## Current minimum surface

The current minimum UI supports:

- Submitting `POST /api/runs` from the left-side input
- Reading `GET /api/runs/{run_id}`
- Subscribing to `GET /api/runs/{run_id}/stream`
- Rendering on the right side:
  - Learning package overview
  - Learning stages
  - The first explainer card
  - Evidence summary

## Run history

- `GET /api/runs` returns the recent run history list.
- `/runs` shows the recent-runs dashboard.
- `/runs/[runId]` shows run summary, events, and tasks.
- `/runs/[runId]/profile` shows the learner profile for that run when a `student_id` is available.

## Run

```powershell
cd C:\Users\26719\Desktop\work\frontend
npm install
npm run dev
```

The frontend connects to:

- `http://127.0.0.1:8000`

Make sure the backend is running first.
