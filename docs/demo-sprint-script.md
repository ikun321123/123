# Frontend Operability Demo Script

## Five-Minute Demo Path

1. Open the main workspace and create a new learning run.
2. Point out the progress panel: stage progress explains where the learner is, and card readiness shows how many generated cards are usable.
3. Switch between learning stages and inspect the cards generated for each stage.
4. Open the run detail page and show the historical card archive, emphasizing that generated cards are not lost after the run finishes.
5. Open the learner profile page and show the graphical profile overview.
6. Show the before/after profile comparison to explain how feedback, practice, or follow-up answers changed the learner model.
7. Submit feedback or a practice answer, then show how the assessment or profile evidence updates.
8. Return to run history and reopen the same run to prove the record remains inspectable.

## Presenter Notes

- Lead with the story: "The system is not only generating learning materials; it is preserving the reasoning trail so teachers and learners can review it."
- When showing stage switching, describe it as controllability: the presenter can move through the learning path instead of waiting for a single current-stage view.
- When showing the profile graph, describe it as an evidence-density view, not a psychometric score.
- When showing before/after comparison, connect it to personalization: the learner profile changes because the learner gave new evidence.

## LLM Fallback

If live LLM generation is slow or unstable, use existing persisted demo runs in SQLite and explain that deterministic fallback keeps the product demonstrable while LLM calls are optional.

Suggested wording:

> For the live demo, I can either generate a fresh run or use a persisted run. The persisted path uses the same data model and UI, so the product remains demonstrable even if the LLM service is slow.

## Screenshot Checklist

- Workspace with progress visualization.
- Stage switcher with cards from different stages.
- Run detail page with generated card archive.
- Learner profile graph.
- Before/after profile comparison.
- Run history linking back into detail records.

## Recovery Cues

- If a generated card fails, show the retry guidance and explain that failed outputs are visible instead of silently disappearing.
- If profile history is sparse, use a demo run with feedback or practice records so the before/after comparison has data.
- If a page is loading, narrate the preserved run history first, then return after the data arrives.
