"use client";

import { useState } from "react";

import { CodeDemoCard } from "@/src/components/cards/CodeDemoCard";
import { ConceptExplainerCard } from "@/src/components/cards/ConceptExplainerCard";
import { ExtensionReadingCard } from "@/src/components/cards/ExtensionReadingCard";
import { KnowledgeMapCard } from "@/src/components/cards/KnowledgeMapCard";
import { LearningPathCard } from "@/src/components/cards/LearningPathCard";
import { MediaAssetCard } from "@/src/components/cards/MediaAssetCard";
import { PracticeSetCard } from "@/src/components/cards/PracticeSetCard";
import { ProjectBriefCard } from "@/src/components/cards/ProjectBriefCard";
import type {
  CardAction,
  CardActionHandler,
  CardActionState,
  CardError,
  CardType,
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

function sortCardsBySlotOrder(cards: ResourceCard[], slotOrder: string[]) {
  if (!cards.length) {
    return cards;
  }

  const orderIndex = new Map(slotOrder.map((slotKey, index) => [slotKey, index]));

  return [...cards].sort((left, right) => {
    const leftSlotIndex = orderIndex.get(left.slot_key ?? "");
    const rightSlotIndex = orderIndex.get(right.slot_key ?? "");

    if (leftSlotIndex !== undefined && rightSlotIndex !== undefined) {
      return leftSlotIndex - rightSlotIndex;
    }

    if (leftSlotIndex !== undefined) {
      return -1;
    }

    if (rightSlotIndex !== undefined) {
      return 1;
    }

    return left.card_id.localeCompare(right.card_id);
  });
}

function cardTitleForType(cardType: CardType) {
  switch (cardType) {
    case "learning_path":
      return "Learning path";
    case "concept_explainer":
      return "Concept explainer";
    case "knowledge_map":
      return "Knowledge map";
    case "practice_set":
      return "Practice set";
    case "code_demo":
      return "Code demo";
    case "extension_reading":
      return "Extension reading";
    case "project_brief":
      return "Project brief";
    case "media_asset":
      return "Media asset";
    default:
      return cardType;
  }
}

function buildFailedPlaceholderCard(
  run: RunSnapshot,
  stageId: string,
  cardType: CardType,
  slotKey: string,
  error: CardError | null,
): ResourceCard {
  return {
    card_id: `failed-placeholder:${slotKey}`,
    run_id: run.run_id,
    stage_id: stageId,
    card_type: cardType,
    slot_key: slotKey,
    title: cardTitleForType(cardType),
    subtitle: "This slot remains visible so you can retry it.",
    status: "failed",
    priority: "secondary",
    default_expanded: false,
    is_shell: true,
    retryable: false,
    error,
    summary_tags: [],
    citations: [],
    source_snapshot_ids: [],
    actions: [],
    body: {},
  };
}

export function LearningWorkspace({
  run,
  currentStageCards,
  streamState,
  onCardAction,
}: LearningWorkspaceProps) {
  const [actionStates, setActionStates] = useState<Record<string, CardActionState>>({});

  const path = run?.learning_path;
  const currentStageLabel =
    path?.stages?.find((stage) => stage.stage_id === run?.current_stage)?.label ?? run?.current_stage ?? "Not started";
  const currentStageId = run?.current_stage ?? null;
  const totalCards = Object.values(run?.cards_by_stage ?? {}).reduce(
    (count, cards) => count + cards.length,
    0,
  );
  const readyCards = Object.values(run?.cards_by_stage ?? {}).reduce(
    (count, cards) => count + cards.filter((card) => card.status === "ready").length,
    0,
  );
  const loopSignals = [
    { label: "Profile", value: run?.learner_profile ? "ready" : "waiting" },
    { label: "Retrieval", value: run?.retrieval_snapshot_summary ? `${run.retrieval_snapshot_summary.unit_count} units` : "waiting" },
    { label: "Path", value: path?.stages?.length ? `${path.stages.length} stages` : "waiting" },
    { label: "Resources", value: `${readyCards}/${totalCards}` },
    { label: "Assessment", value: run?.assessment_summary?.diagnosis_status ?? "pending" },
  ];
  const stageSlotMap = currentStageId ? (run?.stage_slots?.[currentStageId] ?? {}) : {};
  const stageSlotOrder = Object.values(stageSlotMap);
  const stageCards = sortCardsBySlotOrder(currentStageCards, stageSlotOrder);
  const failureMessage =
    run?.failure?.message ?? run?.sidebar_summary?.failure?.message ?? "This slot failed before the card payload arrived.";
  const stableStageCards =
    run && currentStageId && stageSlotOrder.length
      ? stageSlotOrder.map((slotKey) => {
          const existingCard = stageCards.find((card) => card.slot_key === slotKey);
          if (existingCard) {
            return existingCard;
          }

          const matchingEntry = Object.entries(stageSlotMap).find(([, candidateSlotKey]) => candidateSlotKey === slotKey);
          const cardType = matchingEntry?.[0] as CardType | undefined;
          if (!cardType) {
            return null;
          }

          return buildFailedPlaceholderCard(run, currentStageId, cardType, slotKey, {
            code: "slot_unavailable",
            message: failureMessage,
            recover_hint: "Retry this card after the failed generation step is resolved.",
          });
        }).filter((card): card is ResourceCard => card !== null)
      : stageCards;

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
        action: action.kind === "retry"
          ? {
              ...action,
              action_id: `${card.card_id}-regenerate`,
              kind: "regenerate_card",
            }
          : action,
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

  function renderStageCard(card: ResourceCard) {
    switch (card.card_type) {
      case "learning_path":
        return <LearningPathCard card={card} key={card.card_id} />;
      case "concept_explainer":
        return <ConceptExplainerCard card={card} key={card.card_id} />;
      case "knowledge_map":
        return <KnowledgeMapCard card={card} key={card.card_id} />;
      case "practice_set":
        return <PracticeSetCard card={card} key={card.card_id} />;
      case "code_demo":
        return <CodeDemoCard card={card} key={card.card_id} />;
      case "extension_reading":
        return <ExtensionReadingCard card={card} key={card.card_id} />;
      case "project_brief":
        return <ProjectBriefCard card={card} key={card.card_id} />;
      case "media_asset":
        return <MediaAssetCard card={card} key={card.card_id} />;
      default:
        return null;
    }
  }

  function renderActionShell(card: ResourceCard) {
    const cardActions = card.actions ?? [];
    const canRetryCard = card.retryable && card.error;
    const canShowError = Boolean(card.error);

    if (!cardActions.length && !canRetryCard && !canShowError) {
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

        {canShowError ? (
          <div className={styles.errorSlot}>
            <p className={styles.errorTitle}>
              {canRetryCard ? "This card failed to generate" : "This slot could not be generated"}
            </p>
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
          <p className={styles.headerLead}>
            Real-time orchestration surface for the diagnose, plan, generate, feedback, and re-plan loop.
          </p>
        </div>
        <div className={styles.statusPanel}>
          <span className={styles.badge}>{run?.status || "idle"}</span>
          <span className={styles.streamState}>{streamState}</span>
        </div>
      </header>

      <section className={styles.signalDeck} aria-label="Closed loop signals">
        {loopSignals.map((signal) => (
          <div className={styles.signalCard} key={signal.label}>
            <span>{signal.label}</span>
            <strong>{signal.value}</strong>
          </div>
        ))}
      </section>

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
          <p className={styles.stageHint}>The current stage now renders the full learning package instead of only two featured cards.</p>
        </div>

        {stableStageCards.length ? (
          <div className={styles.cardStack}>
            {stableStageCards.map((card) => (
              <div className={styles.cardWithActions} key={card.card_id}>
                {renderStageCard(card)}
                {renderActionShell(card)}
              </div>
            ))}
          </div>
        ) : (
          <section className={styles.emptyState}>
            <h4>Waiting for stage cards</h4>
            <p>Once the backend finishes the stage package generation, the full set of stage cards will land here.</p>
          </section>
        )}
      </section>
    </div>
  );
}
