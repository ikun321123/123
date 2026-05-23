import { describe, expect, it } from "vitest";

import { connectRunStream } from "@/src/lib/sse";

describe("connectRunStream", () => {
  it("registers the profile_updated event channel", () => {
    const registrations: string[] = [];

    class MockEventSource {
      onopen: (() => void) | null = null;
      onerror: (() => void) | null = null;

      addEventListener(eventName: string) {
        registrations.push(eventName);
      }
    }

    const OriginalEventSource = globalThis.EventSource;
    globalThis.EventSource = MockEventSource as unknown as typeof EventSource;

    try {
      connectRunStream("run_test_001", () => {});
      expect(registrations).toContain("profile_updated");
    } finally {
      globalThis.EventSource = OriginalEventSource;
    }
  });

  it("registers the tutor_answer_ready event channel", () => {
    const registrations: string[] = [];

    class MockEventSource {
      onopen: (() => void) | null = null;
      onerror: (() => void) | null = null;

      addEventListener(eventName: string) {
        registrations.push(eventName);
      }
    }

    const OriginalEventSource = globalThis.EventSource;
    globalThis.EventSource = MockEventSource as unknown as typeof EventSource;

    try {
      connectRunStream("run_test_002", () => {});
      expect(registrations).toContain("tutor_answer_ready");
    } finally {
      globalThis.EventSource = OriginalEventSource;
    }
  });
});
