import type { ResourceCard } from "@/src/lib/types";
import styles from "@/src/components/workspace/learning-workspace.module.css";

import { ResourceCardFrame } from "./ResourceCardFrame";

interface PracticeSetCardProps {
  card: ResourceCard;
}

export function PracticeSetCard({ card }: PracticeSetCardProps) {
  const body = card.body as {
    questions?: Array<{ prompt?: string; hint?: string }>;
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
            </div>
          ))}
        </div>
      ) : (
        <pre className={styles.bodyPreview}>{JSON.stringify(card.body, null, 2)}</pre>
      )}
    </ResourceCardFrame>
  );
}
