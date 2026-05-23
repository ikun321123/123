"use client";

import { useState } from "react";

import type { PracticeAttemptPayload } from "@/src/lib/types";
import styles from "@/src/components/workspace/learning-workspace.module.css";

interface PracticeAttemptFormProps {
  cardId: string;
  stageId: string;
  questionId: string;
  prompt: string;
  knowledgeTags?: string[];
  isCorrect?: boolean;
  onSubmit: (payload: PracticeAttemptPayload) => Promise<void>;
}

export function PracticeAttemptForm({
  cardId,
  stageId,
  questionId,
  prompt,
  knowledgeTags = [],
  isCorrect = false,
  onSubmit,
}: PracticeAttemptFormProps) {
  const [answer, setAnswer] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!answer.trim()) {
      return;
    }

    setIsSubmitting(true);
    try {
      await onSubmit({
        card_id: cardId,
        stage_id: stageId,
        question_id: questionId,
        knowledge_tags: knowledgeTags,
        is_correct: isCorrect,
        attempt_count: 1,
        response_text: answer.trim(),
        confidence_level: "medium",
      });
      setAnswer("");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <form className={styles.actionShell} onSubmit={handleSubmit}>
      <label className={styles.hint} htmlFor={`${cardId}-${questionId}`}>
        Your answer
      </label>
      <textarea
        className={styles.bodyPreview}
        id={`${cardId}-${questionId}`}
        onChange={(event) => setAnswer(event.currentTarget.value)}
        placeholder={prompt}
        value={answer}
      />
      <button className={styles.actionButton} disabled={isSubmitting || !answer.trim()} type="submit">
        <span>{isSubmitting ? "Submitting..." : "Submit answer"}</span>
      </button>
    </form>
  );
}
