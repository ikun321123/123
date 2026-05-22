import Link from "next/link";

import type { LearnerProfile } from "@/src/lib/types";
import styles from "./copilot-sidebar.module.css";

type ComposerMode = "create" | "followup";

interface CopilotSidebarProps {
  mode: ComposerMode;
  runId: string | null;
  learnerProfile?: LearnerProfile | null;
  inputSummary: string;
  events: string[];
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
            {isFollowupMode ? "Continue the current learning run" : "Describe what you want to improve"}
          </h1>
          <span className={styles.modePill}>{isFollowupMode ? "Followup" : "Create"}</span>
        </div>
        <p className={styles.description}>
          {isFollowupMode
            ? "Send more context or a next instruction without clearing the current workspace."
            : "Start a new run by describing your weak spots, goals, and the kind of help you want."}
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
        <h2 className={styles.sectionTitle}>Key events</h2>
        <ul className={styles.eventList}>
          {events.length ? events.map((event) => <li key={event}>{event}</li>) : <li>Waiting for a learning run to begin.</li>}
        </ul>
        <p className={styles.streamState}>Connection state: {streamState}</p>
        {errorMessage ? <p className={styles.error}>{errorMessage}</p> : null}
      </div>

      <div className={styles.composer}>
        <label className={styles.sectionTitle} htmlFor="prompt-input">
          {isFollowupMode ? "Add a followup instruction" : "Create a new learning run"}
        </label>
        <textarea
          id="prompt-input"
          className={styles.textarea}
          value={draft}
          onChange={(event) => onDraftChange(event.target.value)}
          placeholder={
            isFollowupMode
              ? "For example: focus on binary tree traversal first, then give me 3 progressively harder exercises."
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
