import styles from "./copilot-sidebar.module.css";

interface CopilotSidebarProps {
  inputSummary: string;
  events: string[];
  draft: string;
  isSubmitting: boolean;
  errorMessage: string;
  streamState: string;
  onDraftChange: (value: string) => void;
  onSubmit: () => void;
}

export function CopilotSidebar({
  inputSummary,
  events,
  draft,
  isSubmitting,
  errorMessage,
  streamState,
  onDraftChange,
  onSubmit,
}: CopilotSidebarProps) {
  return (
    <div className={styles.sidebar}>
      <div className={styles.header}>
        <p className={styles.eyebrow}>聊天副驾驶</p>
        <h1 className={styles.title}>把你的薄弱点说出来</h1>
        <p className={styles.description}>左边负责输入、补充说明和阶段反馈，右边负责呈现整份学习包。</p>
      </div>

      <div className={styles.section}>
        <h2 className={styles.sectionTitle}>当前输入摘要</h2>
        <p className={styles.summary}>{inputSummary || "还没有发起学习包生成。先描述你薄弱的主题和目标。"}</p>
      </div>

      <div className={styles.section}>
        <h2 className={styles.sectionTitle}>关键阶段</h2>
        <ul className={styles.eventList}>
          {events.length ? (
            events.map((event) => <li key={event}>{event}</li>)
          ) : (
            <li>等待学习包任务开始</li>
          )}
        </ul>
        <p className={styles.streamState}>连接状态：{streamState}</p>
        {errorMessage ? <p className={styles.error}>{errorMessage}</p> : null}
      </div>

      <div className={styles.composer}>
        <label className={styles.sectionTitle} htmlFor="prompt-input">
          继续补充说明
        </label>
        <textarea
          id="prompt-input"
          className={styles.textarea}
          value={draft}
          onChange={(event) => onDraftChange(event.target.value)}
          placeholder="例如：我更怕排序题，尤其是快排和归并。"
          rows={8}
        />
        <button className={styles.button} disabled={isSubmitting || !draft.trim()} onClick={onSubmit} type="button">
          {isSubmitting ? "正在生成..." : "生成学习包"}
        </button>
      </div>
    </div>
  );
}
