"use client";

import { useState } from "react";

import type { LearningPathStage, ResourceCard } from "@/src/lib/types";
import styles from "./run-detail.module.css";

interface RunCardArchiveProps {
  cardsByStage: Record<string, ResourceCard[]>;
  currentStage: string;
  stages: LearningPathStage[];
}

function getStageLabel(stageId: string, stages: LearningPathStage[]): string {
  return stages.find((stage) => stage.stage_id === stageId)?.label ?? stageId;
}

function summarizeCardBody(card: ResourceCard): string {
  const body = card.body;
  const explanation = body.core_explanation as { headline?: unknown } | undefined;

  if (typeof explanation?.headline === "string" && explanation.headline.trim()) {
    return explanation.headline;
  }

  if (typeof body.goal === "string" && body.goal.trim()) {
    return body.goal;
  }

  if (typeof body.reading_hint === "string" && body.reading_hint.trim()) {
    return body.reading_hint;
  }

  if (typeof body.scenario === "string" && body.scenario.trim()) {
    return body.scenario;
  }

  return card.subtitle || "This card keeps the structured content generated for this learning run.";
}

function countReadyCards(cards: ResourceCard[]): number {
  return cards.filter((card) => card.status === "ready").length;
}

export function RunCardArchive({ cardsByStage, currentStage, stages }: RunCardArchiveProps) {
  const stageIds = Object.keys(cardsByStage);
  const initialStage = stageIds.includes(currentStage) ? currentStage : stageIds[0] ?? currentStage;
  const [selectedStage, setSelectedStage] = useState(initialStage);
  const selectedCards = cardsByStage[selectedStage] ?? [];

  return (
    <section className={styles.panel} aria-labelledby="card-archive-heading">
      <div className={styles.panelHeader}>
        <div>
          <p className={styles.panelKicker}>Run evidence</p>
          <h2 id="card-archive-heading" className={styles.panelTitle}>
            Generated card archive
          </h2>
        </div>
        <span className={styles.cardCount}>{selectedCards.length} cards</span>
      </div>

      {stageIds.length ? (
        <div className={styles.stageTabs} role="tablist" aria-label="Learning stages">
          {stageIds.map((stageId) => {
            const cards = cardsByStage[stageId] ?? [];
            const isSelected = selectedStage === stageId;

            return (
              <button
                aria-selected={isSelected}
                className={isSelected ? styles.stageTabActive : styles.stageTab}
                key={stageId}
                onClick={() => setSelectedStage(stageId)}
                role="tab"
                type="button"
              >
                <span>{getStageLabel(stageId, stages)}</span>
                <small>
                  {countReadyCards(cards)}/{cards.length} ready
                </small>
              </button>
            );
          })}
        </div>
      ) : null}

      {selectedCards.length ? (
        <div className={styles.cardArchiveGrid}>
          {selectedCards.map((card) => (
            <article className={styles.cardArchiveItem} key={card.card_id}>
              <div className={styles.cardArchiveMeta}>
                <span>{card.card_type}</span>
                <span>{card.status}</span>
              </div>
              <h3>{card.title}</h3>
              <p>{summarizeCardBody(card)}</p>
              {card.summary_tags.length ? (
                <div className={styles.tagRow}>
                  {card.summary_tags.map((tag) => (
                    <span key={tag}>{tag}</span>
                  ))}
                </div>
              ) : null}
            </article>
          ))}
        </div>
      ) : (
        <p className={styles.muted}>No generated cards have been recorded for this stage yet.</p>
      )}
    </section>
  );
}
