"use client";

import { useState } from "react";

import type { ResourceFeedbackPayload } from "@/src/lib/types";
import styles from "./learner-profile.module.css";

interface ResourceFeedbackFormProps {
  runId: string;
  onSubmit: (payload: ResourceFeedbackPayload) => Promise<void>;
}

export function ResourceFeedbackForm({ onSubmit }: ResourceFeedbackFormProps) {
  const [resourceType, setResourceType] = useState("concept_explainer");
  const [helpfulness, setHelpfulness] = useState("4");
  const [difficulty, setDifficulty] = useState("appropriate");
  const [wantMore, setWantMore] = useState(false);
  const [comment, setComment] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setIsSubmitting(true);
    try {
      await onSubmit({
        card_id: "profile_feedback",
        stage_id: "profile_assessment",
        resource_type: resourceType,
        helpfulness_rating: Number(helpfulness),
        difficulty_rating: difficulty,
        want_more_like_this: wantMore,
        comment,
      });
      setComment("");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <form className={styles.assessmentShell} onSubmit={handleSubmit}>
      <h2 className={styles.historyTitle}>Resource feedback</h2>

      <label className={styles.meta}>
        Resource type
        <select value={resourceType} onChange={(event) => setResourceType(event.currentTarget.value)}>
          <option value="concept_explainer">concept_explainer</option>
          <option value="practice_set">practice_set</option>
          <option value="knowledge_map">knowledge_map</option>
          <option value="code_demo">code_demo</option>
        </select>
      </label>

      <label className={styles.meta}>
        Helpfulness
        <input type="number" min="1" max="5" value={helpfulness} onChange={(event) => setHelpfulness(event.currentTarget.value)} />
      </label>

      <label className={styles.meta}>
        Difficulty
        <select value={difficulty} onChange={(event) => setDifficulty(event.currentTarget.value)}>
          <option value="appropriate">appropriate</option>
          <option value="too_easy">too_easy</option>
          <option value="too_hard">too_hard</option>
        </select>
      </label>

      <label className={styles.meta}>
        <input checked={wantMore} onChange={(event) => setWantMore(event.currentTarget.checked)} type="checkbox" />
        Want more like this
      </label>

      <label className={styles.meta}>
        Comment
        <textarea value={comment} onChange={(event) => setComment(event.currentTarget.value)} />
      </label>

      <button className={styles.metricCard} disabled={isSubmitting} type="submit">
        {isSubmitting ? "Submitting..." : "Submit feedback"}
      </button>
    </form>
  );
}
