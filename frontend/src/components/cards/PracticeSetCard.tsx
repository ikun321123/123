import type { PracticeAttemptPayload, ResourceCard } from "@/src/lib/types";
import styles from "@/src/components/workspace/learning-workspace.module.css";

import { PracticeAttemptForm } from "./PracticeAttemptForm";
import { ResourceCardFrame } from "./ResourceCardFrame";

interface PracticeSetCardProps {
  card: ResourceCard;
  onSubmitAttempt?: (payload: PracticeAttemptPayload) => Promise<void>;
}

export function PracticeSetCard({ card, onSubmitAttempt }: PracticeSetCardProps) {
  const body = card.body as {
    questions?: Array<{ question_id?: string; prompt?: string; hint?: string }>;
  };

  return (
    <ResourceCardFrame card={card}>
      {body.questions ? (
        <div className={styles.questionList}>
          {body.questions.map((question, index) => (
            <div className={styles.questionItem} key={`${card.card_id}-${index}`}>
              <strong>Question {index + 1}</strong>
              <p className={styles.paragraph}>{question.prompt}</p>
              {question.hint ? <p className={styles.hint}>Hint: {question.hint}</p> : null}
              {onSubmitAttempt && question.prompt ? (
                <PracticeAttemptForm
                  cardId={card.card_id}
                  stageId={card.stage_id}
                  questionId={question.question_id ?? `${card.card_id}-${index}`}
                  prompt={question.prompt}
                  isCorrect={false}
                  onSubmit={onSubmitAttempt}
                />
              ) : null}
            </div>
          ))}
        </div>
      ) : (
        <pre className={styles.bodyPreview}>{JSON.stringify(card.body, null, 2)}</pre>
      )}
    </ResourceCardFrame>
  );
}
