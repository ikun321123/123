import Link from "next/link";

import type { LearnerProfile, SidebarMessage } from "@/src/lib/types";
import styles from "./copilot-sidebar.module.css";

type ComposerMode = "create" | "followup";

interface CopilotSidebarProps {
  mode: ComposerMode;
  runId: string | null;
  learnerProfile?: LearnerProfile | null;
  inputSummary: string;
  events: string[];
  messages: SidebarMessage[];
  draft: string;
  isSubmitting: boolean;
  errorMessage: string;
  streamState: string;
  onDraftChange: (value: string) => void;
  onSubmit: () => void;
}

export function CopilotSidebar({
  mode,
  runId,
  learnerProfile,
  inputSummary,
  events,
  messages,
  draft,
  isSubmitting,
  errorMessage,
  streamState,
  onDraftChange,
  onSubmit,
}: CopilotSidebarProps) {
  const isFollowupMode = mode === "followup";
  const weakTopics = learnerProfile?.weak_topics?.value;
  const resourcePreference = learnerProfile?.resource_preference?.value;
  const learningGoal = learnerProfile?.learning_goal?.value;

  return (
    <div className={styles.sidebar}>
      <div className={styles.header}>
        <p className={styles.eyebrow}>Copilot Sidebar</p>
        <div className={styles.modeRow}>
          <h1 className={styles.title}>
            {isFollowupMode ? "Tune the learning loop" : "Start with the learner"}
          </h1>
          <span className={styles.modePill}>{isFollowupMode ? "Followup" : "Create"}</span>
        </div>
        <p className={styles.description}>
          {isFollowupMode
            ? "Ask a tutor question or add evidence so the current run can refresh resources and profile signals."
            : "Describe weak spots, goals, time budget, and resource preferences so the system can diagnose before generating."}
        </p>
        {runId ? <p className={styles.runMeta}>Run ID: {runId}</p> : null}
      </div>

      <div className={styles.section}>
        <h2 className={styles.sectionTitle}>{isFollowupMode ? "Current conversation context" : "Current input summary"}</h2>
        <p className={styles.summary}>
          {inputSummary || "No run has started yet. Begin with a topic, goal, or pain point you want help with."}
        </p>
      </div>

      {runId && learnerProfile ? (
        <div className={styles.section}>
          <div className={styles.profileHeader}>
            <h2 className={styles.sectionTitle}>Learner profile snapshot</h2>
            <Link className={styles.profileLink} href={`/runs/${runId}/profile`}>
              Open full profile
            </Link>
          </div>
          <div className={styles.profileGrid}>
            <div className={styles.profileCard}>
              <p className={styles.profileLabel}>Goal</p>
              <p className={styles.profileValue}>
                {typeof learningGoal === "string" && learningGoal ? learningGoal : "Not available"}
              </p>
            </div>
            <div className={styles.profileCard}>
              <p className={styles.profileLabel}>Weak topics</p>
              <p className={styles.profileValue}>
                {Array.isArray(weakTopics) && weakTopics.length ? weakTopics.join(", ") : "Not available"}
              </p>
            </div>
            <div className={styles.profileCard}>
              <p className={styles.profileLabel}>Preferred resources</p>
              <p className={styles.profileValue}>
                {Array.isArray(resourcePreference) && resourcePreference.length
                  ? resourcePreference.join(", ")
                  : "Not available"}
              </p>
            </div>
          </div>
        </div>
      ) : null}

      <div className={styles.section}>
        <h2 className={styles.sectionTitle}>{isFollowupMode ? "Current stage chat" : "Key events"}</h2>
        <div className={styles.messageStream}>
          {messages.length ? (
            messages.map((message) => (
              <div
                key={message.id}
                className={message.role === "student" ? styles.studentBubble : styles.tutorBubble}
              >
                <p className={styles.messageRole}>{message.role === "student" ? "You" : "Tutor"}</p>
                <p className={styles.messageText}>{message.text}</p>
              </div>
            ))
          ) : (
            <p className={styles.emptyMessages}>
              {isFollowupMode
                ? "Ask about the current learning stage to start the tutor chat."
                : "Key updates from the learning run will appear here."}
            </p>
          )}
        </div>
        <div className={styles.statusContext}>
          <p className={styles.statusLabel}>Status context</p>
          <ul className={styles.eventList}>
            {events.length ? (
              events.map((event) => <li key={event}>{event}</li>)
            ) : (
              <li>{isFollowupMode ? "Waiting for tutor activity in this stage." : "Waiting for a learning run to begin."}</li>
            )}
          </ul>
        </div>
        <p className={styles.streamState}>Connection state: {streamState}</p>
        {errorMessage ? <p className={styles.error}>{errorMessage}</p> : null}
      </div>

      <div className={styles.composer}>
        <label className={styles.sectionTitle} htmlFor="prompt-input">
          {isFollowupMode ? "Ask about the current learning stage" : "Create a new learning run"}
        </label>
        <textarea
          id="prompt-input"
          className={styles.textarea}
          value={draft}
          onChange={(event) => onDraftChange(event.target.value)}
          placeholder={
            isFollowupMode
              ? "For example: why does this stage use BFS first, and what should I focus on before the next card?"
              : "For example: I struggle with graphs and recursion, and I want a short prep plan for my final."
          }
          rows={8}
        />
        <button className={styles.button} disabled={isSubmitting || !draft.trim()} onClick={onSubmit} type="button">
          {isSubmitting ? "Submitting..." : isFollowupMode ? "Send followup" : "Create learning run"}
        </button>
      </div>
    </div>
  );
}
