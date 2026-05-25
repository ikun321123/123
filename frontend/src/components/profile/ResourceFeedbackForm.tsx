"use client";

import { useState } from "react";

import { getCardTypeLabel } from "@/src/lib/localization";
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
      <h2 className={styles.historyTitle}>资源反馈</h2>

      <label className={styles.meta}>
        资源类型
        <select value={resourceType} onChange={(event) => setResourceType(event.currentTarget.value)}>
          <option value="concept_explainer">{getCardTypeLabel("concept_explainer")}</option>
          <option value="practice_set">{getCardTypeLabel("practice_set")}</option>
          <option value="knowledge_map">{getCardTypeLabel("knowledge_map")}</option>
          <option value="code_demo">{getCardTypeLabel("code_demo")}</option>
        </select>
      </label>

      <label className={styles.meta}>
        有帮助程度
        <input
          type="number"
          min="1"
          max="5"
          value={helpfulness}
          onChange={(event) => setHelpfulness(event.currentTarget.value)}
        />
      </label>

      <label className={styles.meta}>
        难度感受
        <select value={difficulty} onChange={(event) => setDifficulty(event.currentTarget.value)}>
          <option value="appropriate">合适</option>
          <option value="too_easy">偏简单</option>
          <option value="too_hard">偏困难</option>
        </select>
      </label>

      <label className={styles.meta}>
        <input checked={wantMore} onChange={(event) => setWantMore(event.currentTarget.checked)} type="checkbox" />
        希望获得更多类似内容
      </label>

      <label className={styles.meta}>
        补充说明
        <textarea value={comment} onChange={(event) => setComment(event.currentTarget.value)} />
      </label>

      <button className={styles.metricCard} disabled={isSubmitting} type="submit">
        {isSubmitting ? "提交中..." : "提交反馈"}
      </button>
    </form>
  );
}
