import "@testing-library/jest-dom/vitest";
import { render, screen } from "@testing-library/react";
import type { ReactNode } from "react";
import { describe, expect, it, vi } from "vitest";

vi.mock("next/link", () => ({
  default: ({ children, href }: { children: ReactNode; href: string }) => <a href={href}>{children}</a>,
}));

import { RunHistoryList } from "@/src/components/runs/RunHistoryList";

describe("RunHistoryList", () => {
  it("renders run summaries and links to detail pages", () => {
    render(
      <RunHistoryList
        runs={[
          {
            run_id: "run_001",
            status: "completed",
            current_stage: "stage_3_output",
            created_at: "2026-05-23T10:00:00Z",
            updated_at: "2026-05-23T10:10:00Z",
          },
        ]}
      />,
    );

    expect(screen.getByText("run_001")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /open evidence center/i })).toHaveAttribute("href", "/runs/run_001");
  });

  it("renders an empty state when there are no runs", () => {
    render(<RunHistoryList runs={[]} />);

    expect(screen.getByText(/no learning runs recorded yet/i)).toBeInTheDocument();
  });
});
