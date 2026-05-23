import "@testing-library/jest-dom/vitest";
import type { ReactNode } from "react";
import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { CopilotSidebar } from "@/src/components/sidebar/CopilotSidebar";

vi.mock("next/link", () => ({
  default: ({ children, href }: { children: ReactNode; href: string }) => <a href={href}>{children}</a>,
}));

describe("CopilotSidebar tutor chat", () => {
  it("renders student and tutor messages as the main conversation UI in followup mode", () => {
    render(
      <CopilotSidebar
        mode="followup"
        runId="run_001"
        learnerProfile={null}
        inputSummary=""
        events={["Tutor is answering in the current stage"]}
        messages={[
          { id: "m1", role: "student", text: "Why is BFS level-order-like?" },
          { id: "m2", role: "tutor", text: "Because both expand layer by layer." },
        ]}
        draft=""
        isSubmitting={false}
        errorMessage=""
        streamState="SSE connected"
        onDraftChange={() => {}}
        onSubmit={() => {}}
      />,
    );

    expect(screen.getByText("Why is BFS level-order-like?")).toBeInTheDocument();
    expect(screen.getByText("Because both expand layer by layer.")).toBeInTheDocument();
    expect(screen.getByText("Tutor is answering in the current stage")).toBeInTheDocument();
    expect(screen.getByText("Ask about the current learning stage")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Send followup" })).toBeInTheDocument();
  });
});
