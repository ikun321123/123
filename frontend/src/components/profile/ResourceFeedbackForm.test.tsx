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

    fireEvent.change(screen.getByLabelText(/resource type/i), {
      target: { value: "practice_set" },
    });
    fireEvent.change(screen.getByLabelText(/helpfulness/i), {
      target: { value: "5" },
    });
    fireEvent.change(screen.getByLabelText(/difficulty/i), {
      target: { value: "appropriate" },
    });
    fireEvent.click(screen.getByLabelText(/want more like this/i));
    fireEvent.click(screen.getByRole("button", { name: /submit feedback/i }));

    expect(screen.getByRole("button", { name: /submitting/i })).toBeDisabled();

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
