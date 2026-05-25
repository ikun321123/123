"use client";

import { useEffect, useState } from "react";

import { CodeDemoCard } from "@/src/components/cards/CodeDemoCard";
import { ConceptExplainerCard } from "@/src/components/cards/ConceptExplainerCard";
import { ExtensionReadingCard } from "@/src/components/cards/ExtensionReadingCard";
import { KnowledgeMapCard } from "@/src/components/cards/KnowledgeMapCard";
import { LearningPathCard } from "@/src/components/cards/LearningPathCard";
import { MediaAssetCard } from "@/src/components/cards/MediaAssetCard";
import { PracticeSetCard } from "@/src/components/cards/PracticeSetCard";
import { ProjectBriefCard } from "@/src/components/cards/ProjectBriefCard";
import { getCardStatusLabel, getRunStatusLabel, getStageStatusLabel } from "@/src/lib/localization";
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

  return "当前暂时无法执行该操作。";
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
      return "学习路径";
    case "concept_explainer":
      return "概念讲解";
    case "knowledge_map":
      return "知识图谱";
    case "practice_set":
      return "练习集";
    case "code_demo":
      return "代码示例";
    case "extension_reading":
      return "拓展阅读";
    case "project_brief":
      return "项目任务";
    case "media_asset":
      return "多媒体素材";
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
    subtitle: "该位置会继续保留，方便你在问题修复后重试。",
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
  const availableStages = path?.stages ?? [];
  const initialStageId = run?.current_stage ?? availableStages[0]?.stage_id ?? null;
  const [selectedStageId, setSelectedStageId] = useState<string | null>(initialStageId);

  useEffect(() => {
    setSelectedStageId(run?.current_stage ?? availableStages[0]?.stage_id ?? null);
  }, [availableStages, run?.current_stage, run?.run_id]);

  const currentStageLabel =
    path?.stages?.find((stage) => stage.stage_id === run?.current_stage)?.label ?? run?.current_stage ?? "尚未开始";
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
    { label: "画像", value: run?.learner_profile ? "已生成" : "等待中" },
    { label: "检索", value: run?.retrieval_snapshot_summary ? `${run.retrieval_snapshot_summary.unit_count} 个单元` : "等待中" },
    { label: "路径", value: path?.stages?.length ? `${path.stages.length} 个阶段` : "等待中" },
    { label: "资源", value: `${readyCards}/${totalCards}` },
    { label: "评估", value: run?.assessment_summary?.diagnosis_status ?? "待生成" },
  ];
  const selectedStageCards = selectedStageId
    ? (run?.cards_by_stage?.[selectedStageId] ?? [])
    : currentStageCards;
  const selectedStageLabel =
    availableStages.find((stage) => stage.stage_id === selectedStageId)?.label ?? selectedStageId ?? currentStageLabel;
  const currentStageIndex = availableStages.findIndex((stage) => stage.stage_id === run?.current_stage);
  const stageProgress =
    availableStages.length && currentStageIndex >= 0
      ? Math.round(((currentStageIndex + 1) / availableStages.length) * 100)
      : 0;
  const cardProgress = totalCards ? Math.round((readyCards / totalCards) * 100) : 0;
  const stageSlotMap = selectedStageId ? (run?.stage_slots?.[selectedStageId] ?? {}) : {};
  const stageSlotOrder = Object.values(stageSlotMap);
  const stageCards = sortCardsBySlotOrder(selectedStageCards, stageSlotOrder);
  const failureMessage =
    run?.failure?.message ?? run?.sidebar_summary?.failure?.message ?? "该卡片位置在内容返回前就已失败。";
  const stableStageCards =
    run && selectedStageId && stageSlotOrder.length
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

          return buildFailedPlaceholderCard(run, selectedStageId, cardType, slotKey, {
            code: "slot_unavailable",
            message: failureMessage,
            recover_hint: "待生成问题修复后，可在这里重新发起刷新。",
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
        throw new Error("当前操作尚未接入。");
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
              ? "已请求刷新卡片。"
              : action.kind === "cancel_run"
                ? "已请求取消。"
                : "操作已完成。",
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
                <span className={styles.actionMeta}>{isPending ? "处理中..." : "可执行操作"}</span>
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
                    label: "重试",
                    kind: "retry",
                  },
                  card.error?.code,
                )
              }
              type="button"
            >
              <span>重试</span>
              <span className={styles.actionMeta}>重新生成</span>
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
              {canRetryCard ? "这张卡片生成失败" : "该卡片位置暂时无法生成"}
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
          <p className={styles.eyebrow}>学习工作台</p>
          <h2 className={styles.title}>{path?.path_title || "等待个性化学习内容生成"}</h2>
          <p className={styles.headerLead}>
            这里实时展示诊断、规划、生成、反馈与动态调整的完整闭环。
          </p>
        </div>
        <div className={styles.statusPanel}>
          <span className={styles.badge}>{run ? getRunStatusLabel(run.status) : "空闲"}</span>
          <span className={styles.streamState}>{streamState}</span>
        </div>
      </header>

      <section className={styles.signalDeck} aria-label="闭环信号">
        {loopSignals.map((signal) => (
          <div className={styles.signalCard} key={signal.label}>
            <span>{signal.label}</span>
            <strong>{signal.value}</strong>
          </div>
        ))}
      </section>

      <section className={styles.progressPanel} aria-label="学习进度">
        <div className={styles.progressItem}>
          <div className={styles.progressRow}>
            <span>阶段进度</span>
            <strong>{stageProgress}%</strong>
          </div>
          <div className={styles.progressTrack} aria-hidden="true">
            <span style={{ width: `${stageProgress}%` }} />
          </div>
        </div>
        <div className={styles.progressItem}>
          <div className={styles.progressRow}>
            <span>卡片完成度</span>
            <strong>{readyCards}/{totalCards}</strong>
          </div>
          <div className={styles.progressTrack} aria-hidden="true">
            <span style={{ width: `${cardProgress}%` }} />
          </div>
        </div>
      </section>

      <section className={styles.overviewCard}>
        <h3 className={styles.sectionTitle}>任务概览</h3>
        <p className={styles.text}>
          {run?.sidebar_summary?.input_summary || "学习任务尚未开始，请先在左侧描述你的薄弱点与学习目标。"}
        </p>
        <div className={styles.metaRow}>
          <span>当前阶段：{currentStageLabel}</span>
          <span>预计时长：{path?.estimated_total_time || "待生成"}</span>
          <span>知识单元数：{run?.retrieval_snapshot_summary?.unit_count ?? 0}</span>
        </div>
      </section>

      <section className={styles.overviewCard}>
        <h3 className={styles.sectionTitle}>学习阶段</h3>
        <div className={styles.stageTabs} role="tablist" aria-label="学习阶段">
          {path?.stages?.length ? (
            path.stages.map((stage) => {
              const cards = run?.cards_by_stage?.[stage.stage_id] ?? [];
              const readyInStage = cards.filter((card) => card.status === "ready").length;
              const isSelected = selectedStageId === stage.stage_id;

              return (
                <button
                  aria-selected={isSelected}
                  className={isSelected ? styles.stageTabActive : styles.stageTab}
                  key={stage.stage_id}
                  onClick={() => setSelectedStageId(stage.stage_id)}
                  role="tab"
                  type="button"
                >
                  <strong>{stage.label}</strong>
                  <span>{stage.goal}</span>
                  <em>
                    {getStageStatusLabel(stage.status)} · {readyInStage}/{cards.length} 已完成
                  </em>
                </button>
              );
            })
          ) : (
            <p className={styles.text}>等待系统生成学习路径。</p>
          )}
        </div>
      </section>

      <section className={styles.stageSection}>
        <div className={styles.stageHeader}>
          <h3 className={styles.sectionTitle}>当前阶段重点</h3>
          <p className={styles.stageHint}>当前阶段会呈现完整学习包，而不仅仅是少量示例卡片。</p>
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
            <h4>等待阶段卡片生成</h4>
            <p>当后端完成当前阶段的学习包生成后，完整卡片会展示在这里。</p>
          </section>
        )}
      </section>
    </div>
  );
}
