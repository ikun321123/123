import type { ResourceCard, RunSnapshot } from "@/src/lib/types";
import styles from "./learning-workspace.module.css";

interface LearningWorkspaceProps {
  run: RunSnapshot | null;
  currentStageCards: ResourceCard[];
  streamState: string;
}

export function LearningWorkspace({ run, currentStageCards, streamState }: LearningWorkspaceProps) {
  const path = run?.learning_path;
  const primaryCard = currentStageCards.find((card) => card.card_type === "concept_explainer");
  const actionCard = currentStageCards.find((card) => card.card_type === "practice_set");
  const currentStageLabel =
    path?.stages?.find((stage) => stage.stage_id === run?.current_stage)?.label ?? run?.current_stage ?? "未开始";

  return (
    <div className={styles.workspace}>
      <header className={styles.header}>
        <div>
          <p className={styles.eyebrow}>学习工作台</p>
          <h2 className={styles.title}>{path?.path_title || "等待生成专属学习包"}</h2>
        </div>
        <div className={styles.statusPanel}>
          <span className={styles.badge}>{run?.status || "idle"}</span>
          <span className={styles.streamState}>{streamState}</span>
        </div>
      </header>

      <section className={styles.overviewCard}>
        <h3 className={styles.sectionTitle}>学习包总览</h3>
        <p className={styles.text}>
          {run?.sidebar_summary?.input_summary || "还没有生成学习包。先在左侧告诉系统你薄弱的主题和目标。"}
        </p>
        <div className={styles.metaRow}>
          <span>当前阶段：{currentStageLabel}</span>
          <span>预计总时长：{path?.estimated_total_time || "待生成"}</span>
          <span>知识单元：{run?.retrieval_snapshot_summary?.unit_count ?? 0}</span>
        </div>
      </section>

      <section className={styles.overviewCard}>
        <h3 className={styles.sectionTitle}>学习阶段</h3>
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
            <p className={styles.text}>等待学习路径生成。</p>
          )}
        </div>
      </section>

      <section className={styles.stageSection}>
        <div className={styles.stageHeader}>
          <h3 className={styles.sectionTitle}>第一阶段主卡</h3>
          <p className={styles.stageHint}>默认只先把主卡和当前动作展开，辅助信息保持轻量。</p>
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
                <pre className={styles.bodyPreview}>
                  {JSON.stringify(primaryCard.body, null, 2)}
                </pre>
              )}
            </div>

            <div className={styles.citationBox}>
              <strong>依据摘要</strong>
              <ul>
                {primaryCard.citations.map((citation) => (
                  <li key={citation.unit_id}>
                    {citation.label}：{citation.reason}
                  </li>
                ))}
              </ul>
            </div>
          </article>
        ) : (
          <section className={styles.emptyState}>
            <h4>等待第一张讲解卡</h4>
            <p>当后端完成最小学习包生成后，这里会先落下一张主讲解卡。</p>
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
                      <strong>问题 {index + 1}</strong>
                      <p className={styles.paragraph}>{question.prompt}</p>
                      {question.hint ? <p className={styles.hint}>提示：{question.hint}</p> : null}
                    </div>
                  ))}
                </div>
              ) : (
                <pre className={styles.bodyPreview}>
                  {JSON.stringify(actionCard.body, null, 2)}
                </pre>
              )}
            </div>
            <div className={styles.citationBox}>
              <strong>依据摘要</strong>
              <ul>
                {actionCard.citations.map((citation) => (
                  <li key={citation.unit_id}>
                    {citation.label}：{citation.reason}
                  </li>
                ))}
              </ul>
            </div>
          </article>
        ) : null}
      </section>
    </div>
  );
}
