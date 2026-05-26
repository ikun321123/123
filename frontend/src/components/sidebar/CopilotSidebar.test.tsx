import "@testing-library/jest-dom/vitest";
import type { ReactNode } from "react";
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { CopilotSidebar } from "@/src/components/sidebar/CopilotSidebar";

vi.mock("next/link", () => ({
  default: ({ children, href }: { children: ReactNode; href: string }) => <a href={href}>{children}</a>,
}));

describe("CopilotSidebar tutor chat", () => {
  it("renders student and tutor messages as the main conversation UI in followup mode", () => {
    const onStartNewRun = vi.fn();

    render(
      <CopilotSidebar
        mode="followup"
        runId="run_001"
        learnerProfile={null}
        inputSummary=""
        events={["Tutor 正在当前阶段生成回答"]}
        messages={[
          { id: "m1", role: "student", text: "为什么 BFS 会让人联想到层序遍历？" },
          { id: "m2", role: "tutor", text: "因为它们都会按层逐步向外扩展。" },
        ]}
        draft=""
        isSubmitting={false}
        errorMessage=""
        streamState="SSE 已连接"
        onDraftChange={() => {}}
        onSubmit={() => {}}
        onStartNewRun={onStartNewRun}
      />,
    );

    expect(screen.getByText("为什么 BFS 会让人联想到层序遍历？")).toBeInTheDocument();
    expect(screen.getByText("因为它们都会按层逐步向外扩展。")).toBeInTheDocument();
    expect(screen.getByText("Tutor 正在当前阶段生成回答")).toBeInTheDocument();
    expect(screen.getByText("围绕当前学习阶段继续提问")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "发送追问" })).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "新建 run" }));
    expect(onStartNewRun).toHaveBeenCalledTimes(1);
  });
});
