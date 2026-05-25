import "@testing-library/jest-dom/vitest";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ProfileHistoryList } from "@/src/components/profile/ProfileHistoryList";

describe("ProfileHistoryList", () => {
  it("renders profile update history entries", () => {
    render(
      <ProfileHistoryList
        history={[
          {
            updated_at: "2026-05-22T10:00:00Z",
            source: "followup",
            changes: [
              {
                field: "resource_preference",
                previous_value: ["explanation"],
                next_value: ["code-demo"],
              },
            ],
          },
        ]}
      />,
    );

    expect(screen.getByText(/追问更新/i)).toBeInTheDocument();
    expect(screen.getByText(/资源偏好/i)).toBeInTheDocument();
    expect(screen.getByText(/讲解型内容 -> 代码示例/i)).toBeInTheDocument();
  });
});
