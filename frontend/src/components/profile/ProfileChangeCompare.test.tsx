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

    expect(screen.getByText("Profile change comparison")).toBeInTheDocument();
    expect(screen.getByText("weak_topics")).toBeInTheDocument();
    expect(screen.getByText("tree")).toBeInTheDocument();
    expect(screen.getByText("graph")).toBeInTheDocument();
    expect(screen.getByText(/assessment_recomputed/)).toBeInTheDocument();
  });

  it("renders an empty state when there are no changes yet", () => {
    render(<ProfileChangeCompare history={[]} />);

    expect(screen.getByText(/No before and after profile changes yet/)).toBeInTheDocument();
  });
});
