import Link from "next/link";

import { getRunStatusLabel, getTaskStatusLabel } from "@/src/lib/localization";
import type { RunEventRecord, RunSnapshot, RunTaskRecord } from "@/src/lib/types";
import { RunCardArchive } from "./RunCardArchive";
import styles from "./run-detail.module.css";

interface RunDetailPageProps {
  run?: RunSnapshot | null;
  events: RunEventRecord[];
  tasks: RunTaskRecord[];
  errorMessage?: string;
  runId?: string;
}

function formatTimestamp(value?: string | null): string | null {
  return value ?? null;
}

export function RunDetailPage({ run, events, tasks, errorMessage, runId }: RunDetailPageProps) {
  if (!run) {
    return (
      <main className={styles.page}>
        <header className={styles.hero}>
          <div>
            <p className={styles.eyebrow}>任务详情</p>
            <h1 className={styles.title}>任务详情暂时不可用</h1>
            <p className={styles.runId}>{runId ?? "unknown-run"}</p>
            <p className={styles.subtitle}>
              前端页面已经打开，但后端数据源暂时没有及时响应。
            </p>
          </div>
        </header>

        <section className={styles.panel} aria-live="polite">
          <h2 className={styles.panelTitle}>发生了什么</h2>
          <p className={styles.muted}>
            {errorMessage ?? "由于后端 API 暂时不可用，任务详情未能成功加载。"}
          </p>
          <p className={styles.muted}>
            你可以先返回学习工作台，在 API 恢复后继续查看完整记录。
          </p>
        </section>

        <footer className={styles.footer}>
          <Link className={styles.footerLink} href="/">返回学习工作台</Link>
          <Link className={styles.footerLink} href="/runs">查看运行历史</Link>
        </footer>
      </main>
    );
  }

  const readyTaskCount = tasks.filter((task) => task.status === "succeeded" || task.status === "completed").length;

  return (
    <main className={styles.page}>
      <header className={styles.hero}>
        <div>
          <p className={styles.eyebrow}>任务详情</p>
          <h1 className={styles.title}>运行证据中心</h1>
          <p className={styles.runId}>{run.run_id}</p>
          <p className={styles.subtitle}>
            这里集中展示学习任务的画像、检索快照、规划任务、卡片生成、Tutor 事件与恢复轨迹。
          </p>
        </div>
        <span className={styles.statusBadge}>{getRunStatusLabel(run.status)}</span>
      </header>

      <section className={styles.summaryGrid} aria-labelledby="run-summary-heading">
        <h2 id="run-summary-heading" className={styles.panelTitle}>
          概览
        </h2>
        <div className={styles.summaryItem}>
          <p className={styles.summaryLabel}>任务状态</p>
          <p className={styles.summaryValue}>状态：{getRunStatusLabel(run.status)}</p>
        </div>
        <div className={styles.summaryItem}>
          <p className={styles.summaryLabel}>当前阶段</p>
          <p className={styles.summaryValue}>阶段：{run.current_stage}</p>
        </div>
        <div className={styles.summaryItem}>
          <p className={styles.summaryLabel}>创建时间</p>
          <p className={styles.summaryValue}>{formatTimestamp(run.created_at) ?? "未知"}</p>
        </div>
        <div className={styles.summaryItem}>
          <p className={styles.summaryLabel}>任务完成数</p>
          <p className={styles.summaryValue}>{readyTaskCount}/{tasks.length}</p>
        </div>
      </section>

      <section aria-labelledby="run-events-heading" className={styles.panel}>
        <h2 id="run-events-heading" className={styles.panelTitle}>
          事件轨迹
        </h2>
        {events.length ? (
          <ul className={styles.timeline}>
            {events.map((event) => (
              <li className={styles.timelineItem} key={event.event_id}>
                <strong className={styles.eventType}>{event.event_type}</strong>
                <span className={styles.eventMeta}>
                  {event.stage ? `${event.stage} · ` : ""}
                  {event.created_at ?? "无时间戳"}
                </span>
              </li>
            ))}
          </ul>
        ) : (
          <p className={styles.muted}>暂无事件记录。</p>
        )}
      </section>

      <section aria-labelledby="run-tasks-heading" className={styles.panel}>
        <h2 id="run-tasks-heading" className={styles.panelTitle}>
          编排任务
        </h2>
        {tasks.length ? (
          <ul className={styles.taskList}>
            {tasks.map((task) => (
              <li className={styles.taskItem} key={task.task_id}>
                <strong className={styles.taskType}>{task.task_type}</strong>
                <span className={styles.taskMeta}>
                  {getTaskStatusLabel(task.status)} · {task.stage_id}
                  {task.target_card_type ? ` · ${task.target_card_type}` : ""}
                </span>
              </li>
            ))}
          </ul>
        ) : (
          <p className={styles.muted}>暂无编排任务记录。</p>
        )}
      </section>

      <RunCardArchive
        cardsByStage={run.cards_by_stage ?? {}}
        currentStage={run.current_stage}
        stages={run.learning_path?.stages ?? []}
      />

      <footer className={styles.footer}>
        <Link className={styles.footerLink} href="/">返回学习工作台</Link>
        <Link className={styles.footerLink} href={`/runs/${run.run_id}/profile`}>查看学习者画像</Link>
      </footer>
    </main>
  );
}
