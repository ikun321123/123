import "@testing-library/jest-dom/vitest";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ProfileChangeCompare } from "./ProfileChangeCompare";
import type { StudentProfileHistoryEntry } from "@/src/lib/types";

const history: StudentProfileHistoryEntry[] = [
  {
    updated_at: "2026-05-24T10:00:00Z",
    source: "create_run",
    changes: [],
  },
  {
    updated_at: "2026-05-25T10:00:00Z",
    source: "assessment_recomputed",
    changes: [
      {
        field: "weak_topics",
        previous_value: ["tree"],
        next_value: ["graph"],
      },
    ],
  },
];

describe("ProfileChangeCompare", () => {
  it("renders the latest profile before and after changes", () => {
    render(<ProfileChangeCompare history={history} />);

    expect(screen.getByText("画像变化对比")).toBeInTheDocument();
    expect(screen.getByText("薄弱主题")).toBeInTheDocument();
    expect(screen.getByText("树")).toBeInTheDocument();
    expect(screen.getByText("图")).toBeInTheDocument();
    expect(screen.getByText(/评估重算/)).toBeInTheDocument();
  });

  it("renders an empty state when there are no changes yet", () => {
    render(<ProfileChangeCompare history={[]} />);

    expect(screen.getByText(/暂时还没有前后变化记录/)).toBeInTheDocument();
  });
});
