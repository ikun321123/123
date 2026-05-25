import "@testing-library/jest-dom/vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { ResourceFeedbackForm } from "@/src/components/profile/ResourceFeedbackForm";

describe("ResourceFeedbackForm", () => {
  it("submits feedback and shows pending state", async () => {
    const onSubmit = vi.fn(
      () =>
        new Promise<void>((resolve) => {
          setTimeout(resolve, 10);
        }),
    );

    render(
      <ResourceFeedbackForm
        runId="run_1"
        onSubmit={onSubmit}
      />,
    );

    expect(screen.getByRole("option", { name: "练习题" })).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText(/资源类型/i), {
      target: { value: "practice_set" },
    });
    fireEvent.change(screen.getByLabelText(/有帮助程度/i), {
      target: { value: "5" },
    });
    fireEvent.change(screen.getByLabelText(/难度感受/i), {
      target: { value: "appropriate" },
    });
    fireEvent.click(screen.getByLabelText(/希望获得更多类似内容/i));
    fireEvent.click(screen.getByRole("button", { name: /提交反馈/i }));

    expect(screen.getByRole("button", { name: /提交中/i })).toBeDisabled();

    await waitFor(() => {
      expect(onSubmit).toHaveBeenCalledWith({
        card_id: "profile_feedback",
        stage_id: "profile_assessment",
        resource_type: "practice_set",
        helpfulness_rating: 5,
        difficulty_rating: "appropriate",
        want_more_like_this: true,
        comment: "",
      });
    });
  });
});
