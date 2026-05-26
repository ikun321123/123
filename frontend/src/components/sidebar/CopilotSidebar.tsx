import Link from "next/link";

import type { LearnerProfile, SidebarMessage } from "@/src/lib/types";
import styles from "./copilot-sidebar.module.css";

type ComposerMode = "create" | "followup";

interface CopilotSidebarProps {
  mode: ComposerMode;
  runId: string | null;
  learnerProfile?: LearnerProfile | null;
  inputSummary: string;
  events: string[];
  messages: SidebarMessage[];
  draft: string;
  isSubmitting: boolean;
  errorMessage: string;
  streamState: string;
  onDraftChange: (value: string) => void;
  onSubmit: () => void;
  onStartNewRun?: () => void;
}

export function CopilotSidebar({
  mode,
  runId,
  learnerProfile,
  inputSummary,
  events,
  messages,
  draft,
  isSubmitting,
  errorMessage,
  streamState,
  onDraftChange,
  onSubmit,
  onStartNewRun,
}: CopilotSidebarProps) {
  const isFollowupMode = mode === "followup";
  const weakTopics = learnerProfile?.weak_topics?.value;
  const resourcePreference = learnerProfile?.resource_preference?.value;
  const learningGoal = learnerProfile?.learning_goal?.value;

  return (
    <div className={styles.sidebar}>
      <div className={styles.header}>
        <p className={styles.eyebrow}>学习副驾驶</p>
        <div className={styles.modeRow}>
          <h1 className={styles.title}>
            {isFollowupMode ? "微调当前学习闭环" : "从学生问题开始"}
          </h1>
          <span className={styles.modePill}>{isFollowupMode ? "追问模式" : "创建模式"}</span>
        </div>
        <p className={styles.description}>
          {isFollowupMode
            ? "继续提问，或补充新的学习证据，让当前任务刷新资源与画像信号。"
            : "描述薄弱点、目标、时间预算和资源偏好，让系统先诊断，再生成个性化学习内容。"}
        </p>
        {runId ? <p className={styles.runMeta}>任务 ID：{runId}</p> : null}
      </div>

      <div className={styles.section}>
        <h2 className={styles.sectionTitle}>{isFollowupMode ? "当前对话上下文" : "当前输入摘要"}</h2>
        <p className={styles.summary}>
          {inputSummary || "学习任务尚未开始，请先描述你想解决的主题、目标或薄弱点。"}
        </p>
      </div>

      {runId && learnerProfile ? (
        <div className={styles.section}>
          <div className={styles.profileHeader}>
            <h2 className={styles.sectionTitle}>学习者画像快照</h2>
            <Link className={styles.profileLink} href={`/runs/${runId}/profile`}>
              查看完整画像
            </Link>
          </div>
          <div className={styles.profileGrid}>
            <div className={styles.profileCard}>
              <p className={styles.profileLabel}>学习目标</p>
              <p className={styles.profileValue}>
                {typeof learningGoal === "string" && learningGoal ? learningGoal : "暂未生成"}
              </p>
            </div>
            <div className={styles.profileCard}>
              <p className={styles.profileLabel}>薄弱主题</p>
              <p className={styles.profileValue}>
                {Array.isArray(weakTopics) && weakTopics.length ? weakTopics.join("、") : "暂未生成"}
              </p>
            </div>
            <div className={styles.profileCard}>
              <p className={styles.profileLabel}>偏好资源</p>
              <p className={styles.profileValue}>
                {Array.isArray(resourcePreference) && resourcePreference.length
                  ? resourcePreference.join("、")
                  : "暂未生成"}
              </p>
            </div>
          </div>
        </div>
      ) : null}

      <div className={styles.section}>
        <h2 className={styles.sectionTitle}>{isFollowupMode ? "当前阶段对话" : "关键事件"}</h2>
        <div className={styles.messageStream}>
          {messages.length ? (
            messages.map((message) => (
              <div
                key={message.id}
                className={message.role === "student" ? styles.studentBubble : styles.tutorBubble}
              >
                <p className={styles.messageRole}>{message.role === "student" ? "学生" : "Tutor"}</p>
                <p className={styles.messageText}>{message.text}</p>
              </div>
            ))
          ) : (
            <p className={styles.emptyMessages}>
              {isFollowupMode
                ? "围绕当前学习阶段继续提问，就可以开始 Tutor 对话。"
                : "学习任务推进后的关键更新会显示在这里。"}
            </p>
          )}
        </div>
        <div className={styles.statusContext}>
          <p className={styles.statusLabel}>状态上下文</p>
          <ul className={styles.eventList}>
            {events.length ? (
              events.map((event) => <li key={event}>{event}</li>)
            ) : (
              <li>{isFollowupMode ? "等待当前阶段产生新的 Tutor 活动。" : "等待学习任务开始。"}</li>
            )}
          </ul>
        </div>
        <p className={styles.streamState}>连接状态：{streamState}</p>
        {errorMessage ? <p className={styles.error}>{errorMessage}</p> : null}
      </div>

      <div className={styles.composer}>
        <label className={styles.sectionTitle} htmlFor="prompt-input">
          {isFollowupMode ? "围绕当前学习阶段继续提问" : "创建新的学习任务"}
        </label>
        <textarea
          id="prompt-input"
          className={styles.textarea}
          value={draft}
          onChange={(event) => onDraftChange(event.target.value)}
          placeholder={
            isFollowupMode
              ? "例如：为什么这一阶段先讲 BFS？在进入下一张卡片前我应该重点掌握什么？"
              : "例如：我在图和递归部分比较薄弱，希望得到一套期末前的短期复习方案。"
          }
          rows={8}
        />
        <div className={styles.composerActions}>
          {isFollowupMode ? (
            <button className={styles.secondaryButton} onClick={onStartNewRun} type="button">
              新建 run
            </button>
          ) : null}
          <button className={styles.button} disabled={isSubmitting || !draft.trim()} onClick={onSubmit} type="button">
            {isSubmitting ? "提交中..." : isFollowupMode ? "发送追问" : "创建学习任务"}
          </button>
        </div>
      </div>
    </div>
  );
}
