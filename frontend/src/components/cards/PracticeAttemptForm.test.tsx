import "@testing-library/jest-dom/vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { PracticeAttemptForm } from "@/src/components/cards/PracticeAttemptForm";

describe("PracticeAttemptForm", () => {
  it("submits a practice attempt and shows pending state", async () => {
    const onSubmit = vi.fn(
      () =>
        new Promise<void>((resolve) => {
          setTimeout(resolve, 10);
        }),
    );

    render(
      <PracticeAttemptForm
        cardId="card_practice_1"
        stageId="stage_2_practice"
        questionId="q_bfs_001"
        prompt="Which search should you use?"
        isCorrect={false}
        onSubmit={onSubmit}
      />,
    );

    fireEvent.change(screen.getByLabelText(/your answer/i), {
      target: { value: "BFS" },
    });
    fireEvent.click(screen.getByRole("button", { name: /submit answer/i }));

    expect(screen.getByRole("button", { name: /submitting/i })).toBeDisabled();

    await waitFor(() => {
      expect(onSubmit).toHaveBeenCalledWith({
        card_id: "card_practice_1",
        stage_id: "stage_2_practice",
        question_id: "q_bfs_001",
        knowledge_tags: [],
        is_correct: false,
        attempt_count: 1,
        response_text: "BFS",
        confidence_level: "medium",
      });
    });
  });
});
