"use client";

import { useState } from "react";

import type {
  CardAction,
  CardActionHandler,
  CardActionState,
  ResourceCard,
  RunSnapshot,
} from "@/src/lib/types";
import styles from "./learning-workspace.module.css";

interface LearningWorkspaceProps {
  run: RunSnapshot | null;
  currentStageCards: ResourceCard[];
  streamState: string;
  onCardAction?: CardActionHandler;
}

function buildActionKey(cardId: string, actionId: string) {
  return `${cardId}:${actionId}`;
}

function normalizeActionMessage(error: unknown) {
  if (error instanceof Error && error.message) {
    return error.message;
  }

  return "Action unavailable right now.";
}

export function LearningWorkspace({
  run,
  currentStageCards,
  streamState,
  onCardAction,
}: LearningWorkspaceProps) {
  const [actionStates, setActionStates] = useState<Record<string, CardActionState>>({});

  const path = run?.learning_path;
  const primaryCard = currentStageCards.find((card) => card.card_type === "concept_explainer");
  const actionCard = currentStageCards.find((card) => card.card_type === "practice_set");
  const currentStageLabel =
    path?.stages?.find((stage) => stage.stage_id === run?.current_stage)?.label ?? run?.current_stage ?? "Not started";

  async function handleCardAction(card: ResourceCard, action: CardAction, retryOf?: string) {
    if (!run) {
      return;
    }

    const actionKey = buildActionKey(card.card_id, action.action_id);
    setActionStates((current) => ({
      ...current,
      [actionKey]: {
        status: "pending",
        message: undefined,
        disabled: true,
        retryOf,
      },
    }));

    try {
      if (!onCardAction) {
        throw new Error("This action is not wired yet.");
      }

      await onCardAction({
        runId: run.run_id,
        stageId: card.stage_id,
        cardId: card.card_id,
        action,
      });

      setActionStates((current) => ({
        ...current,
        [actionKey]: {
          status: "idle",
          message:
            action.kind === "regenerate_card"
              ? "Card refresh requested."
              : action.kind === "cancel_run"
                ? "Cancellation requested."
                : "Action completed.",
          disabled: false,
        },
      }));
    } catch (error) {
      setActionStates((current) => ({
        ...current,
        [actionKey]: {
          status: "error",
          message: normalizeActionMessage(error),
          disabled: false,
          retryOf,
        },
      }));
    }
  }

  function renderActionShell(card: ResourceCard) {
    const cardActions = card.actions ?? [];
    const canRetryCard = card.retryable && card.error;

    if (!cardActions.length && !canRetryCard) {
      return null;
    }

    return (
      <div className={styles.actionShell}>
        <div className={styles.actionRow}>
          {cardActions.map((action) => {
            const actionKey = buildActionKey(card.card_id, action.action_id);
            const state = actionStates[actionKey];
            const isPending = state?.status === "pending";
            const isDisabled = Boolean(state?.disabled) || card.status === "pending" || card.status === "streaming";

            return (
              <button
                className={styles.actionButton}
                disabled={isDisabled}
                key={action.action_id}
                onClick={() => void handleCardAction(card, action)}
                type="button"
              >
                <span>{action.label}</span>
                <span className={styles.actionMeta}>{isPending ? "Working..." : action.kind}</span>
              </button>
            );
          })}

          {canRetryCard ? (
            <button
              className={styles.retryButton}
              disabled={card.status === "pending" || card.status === "streaming"}
              onClick={() =>
                void handleCardAction(
                  card,
                  {
                    action_id: `${card.card_id}-retry`,
                    label: "Retry",
                    kind: "retry",
                  },
                  card.error?.code,
                )
              }
              type="button"
            >
              <span>Retry</span>
              <span className={styles.actionMeta}>retry</span>
            </button>
          ) : null}
        </div>

        {cardActions.map((action) => {
          const actionKey = buildActionKey(card.card_id, action.action_id);
          const state = actionStates[actionKey];

          if (!state || state.status === "idle" || !state.message) {
            return null;
          }

          return (
            <p
              className={state.status === "error" ? styles.actionFeedbackError : styles.actionFeedback}
              key={`${actionKey}-feedback`}
            >
              {state.message}
            </p>
          );
        })}

        {canRetryCard ? (
          <div className={styles.errorSlot}>
            <p className={styles.errorTitle}>This card failed to generate</p>
            <p className={styles.errorMessage}>{card.error?.message}</p>
            {card.error?.recover_hint ? <p className={styles.errorHint}>{card.error.recover_hint}</p> : null}
          </div>
        ) : null}
      </div>
    );
  }

  return (
    <div className={styles.workspace}>
      <header className={styles.header}>
        <div>
          <p className={styles.eyebrow}>Learning Workspace</p>
          <h2 className={styles.title}>{path?.path_title || "Waiting for your personalized learning package"}</h2>
        </div>
        <div className={styles.statusPanel}>
          <span className={styles.badge}>{run?.status || "idle"}</span>
          <span className={styles.streamState}>{streamState}</span>
        </div>
      </header>

      <section className={styles.overviewCard}>
        <h3 className={styles.sectionTitle}>Overview</h3>
        <p className={styles.text}>
          {run?.sidebar_summary?.input_summary || "No learning package yet. Use the sidebar to describe your weak spots and your goal."}
        </p>
        <div className={styles.metaRow}>
          <span>Current stage: {currentStageLabel}</span>
          <span>Estimated duration: {path?.estimated_total_time || "Pending"}</span>
          <span>Knowledge units: {run?.retrieval_snapshot_summary?.unit_count ?? 0}</span>
        </div>
      </section>

      <section className={styles.overviewCard}>
        <h3 className={styles.sectionTitle}>Stages</h3>
        <div className={styles.stageList}>
          {path?.stages?.length ? (
            path.stages.map((stage) => (
              <div className={styles.stageItem} key={stage.stage_id}>
                <strong>{stage.label}</strong>
                <span>{stage.goal}</span>
                <em>{stage.status}</em>
              </div>
            ))
          ) : (
            <p className={styles.text}>Waiting for the learning path to be generated.</p>
          )}
        </div>
      </section>

      <section className={styles.stageSection}>
        <div className={styles.stageHeader}>
          <h3 className={styles.sectionTitle}>Stage focus</h3>
          <p className={styles.stageHint}>We keep the current explanation card and action card expanded first, while supporting details stay lightweight.</p>
        </div>

        {primaryCard ? (
          <article className={styles.primaryCard}>
            <div className={styles.cardHeader}>
              <div>
                <p className={styles.cardEyebrow}>{primaryCard.card_type}</p>
                <h4 className={styles.cardTitle}>{primaryCard.title}</h4>
                {primaryCard.subtitle ? <p className={styles.cardSubtitle}>{primaryCard.subtitle}</p> : null}
              </div>
              <span className={styles.badge}>{primaryCard.status}</span>
            </div>

            <div className={styles.tagRow}>
              {primaryCard.summary_tags.map((tag) => (
                <span className={styles.tag} key={tag}>
                  {tag}
                </span>
              ))}
            </div>

            <div className={styles.cardBody}>
              {"diagnosis" in primaryCard.body ? (
                <div className={styles.textBlock}>
                  <p className={styles.lead}>
                    {(primaryCard.body.diagnosis as { weak_point_summary?: string }).weak_point_summary}
                  </p>
                  <p className={styles.paragraph}>
                    {(primaryCard.body.diagnosis as { why_this_happens?: string }).why_this_happens}
                  </p>
                </div>
              ) : (
                <pre className={styles.bodyPreview}>{JSON.stringify(primaryCard.body, null, 2)}</pre>
              )}
            </div>

            <div className={styles.citationBox}>
              <strong>Evidence summary</strong>
              <ul>
                {primaryCard.citations.map((citation) => (
                  <li key={citation.unit_id}>
                    {citation.label}: {citation.reason}
                  </li>
                ))}
              </ul>
            </div>

            {renderActionShell(primaryCard)}
          </article>
        ) : (
          <section className={styles.emptyState}>
            <h4>Waiting for the first explanation card</h4>
            <p>Once the backend finishes the minimal package generation, the first teaching card will land here.</p>
          </section>
        )}

        {actionCard ? (
          <article className={styles.actionCard}>
            <div className={styles.cardHeader}>
              <div>
                <p className={styles.cardEyebrow}>{actionCard.card_type}</p>
                <h4 className={styles.cardTitle}>{actionCard.title}</h4>
                {actionCard.subtitle ? <p className={styles.cardSubtitle}>{actionCard.subtitle}</p> : null}
              </div>
              <span className={styles.badge}>{actionCard.status}</span>
            </div>
            <div className={styles.tagRow}>
              {actionCard.summary_tags.map((tag) => (
                <span className={styles.tag} key={tag}>
                  {tag}
                </span>
              ))}
            </div>
            <div className={styles.cardBody}>
              {"questions" in actionCard.body ? (
                <div className={styles.questionList}>
                  {((actionCard.body.questions as Array<{ prompt?: string; hint?: string }>) ?? []).map((question, index) => (
                    <div className={styles.questionItem} key={`${actionCard.card_id}-${index}`}>
                      <strong>Question {index + 1}</strong>
                      <p className={styles.paragraph}>{question.prompt}</p>
                      {question.hint ? <p className={styles.hint}>Hint: {question.hint}</p> : null}
                    </div>
                  ))}
                </div>
              ) : (
                <pre className={styles.bodyPreview}>{JSON.stringify(actionCard.body, null, 2)}</pre>
              )}
            </div>
            <div className={styles.citationBox}>
              <strong>Evidence summary</strong>
              <ul>
                {actionCard.citations.map((citation) => (
                  <li key={citation.unit_id}>
                    {citation.label}: {citation.reason}
                  </li>
                ))}
              </ul>
            </div>

            {renderActionShell(actionCard)}
          </article>
        ) : null}
      </section>
    </div>
  );
}
