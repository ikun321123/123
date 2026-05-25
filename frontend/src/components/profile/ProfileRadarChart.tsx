import type { LearnerProfile, LearnerProfileDimension } from "@/src/lib/types";
import styles from "./learner-profile.module.css";

interface ProfileRadarChartProps {
  learnerProfile: LearnerProfile;
}

const PROFILE_AXES: Array<{ key: keyof LearnerProfile; label: string }> = [
  { key: "learning_goal", label: "Learning goal" },
  { key: "knowledge_foundation", label: "Knowledge base" },
  { key: "weak_topics", label: "Weak topics" },
  { key: "cognitive_style", label: "Cognitive style" },
  { key: "resource_preference", label: "Resource fit" },
  { key: "time_budget", label: "Time budget" },
];

function scoreDimension(dimension: LearnerProfile[keyof LearnerProfile]): number {
  if (!dimension || typeof dimension !== "object" || !("value" in dimension)) {
    return 20;
  }

  const value = (dimension as LearnerProfileDimension).value;
  if (Array.isArray(value)) {
    return Math.min(100, 35 + value.length * 18);
  }
  if (typeof value === "string" && value.trim()) {
    return 75;
  }
  return 30;
}

function pointFor(index: number, score: number, total: number): string {
  const angle = (Math.PI * 2 * index) / total - Math.PI / 2;
  const radius = (score / 100) * 76;
  const x = 100 + Math.cos(angle) * radius;
  const y = 100 + Math.sin(angle) * radius;
  return `${x.toFixed(1)},${y.toFixed(1)}`;
}

export function ProfileRadarChart({ learnerProfile }: ProfileRadarChartProps) {
  const axisScores = PROFILE_AXES.map((axis, index) => ({
    ...axis,
    score: scoreDimension(learnerProfile[axis.key]),
    point: pointFor(index, scoreDimension(learnerProfile[axis.key]), PROFILE_AXES.length),
    outerPoint: pointFor(index, 100, PROFILE_AXES.length),
  }));
  const polygonPoints = axisScores.map((axis) => axis.point).join(" ");

  return (
    <section className={styles.profileGraphShell} aria-labelledby="profile-graph-title">
      <div>
        <p className={styles.graphEyebrow}>Evidence shape</p>
        <h2 id="profile-graph-title" className={styles.graphTitle}>
          Learner profile graphical overview
        </h2>
      </div>
      <div className={styles.profileGraphLayout}>
        <svg
          aria-label="Learner profile graphical overview"
          className={styles.profileRadar}
          role="img"
          viewBox="0 0 200 200"
        >
          <polygon className={styles.radarGrid} points={axisScores.map((axis) => axis.outerPoint).join(" ")} />
          {axisScores.map((axis) => (
            <line className={styles.radarAxis} key={axis.key} x1="100" x2={axis.outerPoint.split(",")[0]} y1="100" y2={axis.outerPoint.split(",")[1]} />
          ))}
          <polygon className={styles.radarShape} points={polygonPoints} />
          {axisScores.map((axis) => {
            const [x, y] = axis.point.split(",");
            return <circle className={styles.radarPoint} cx={x} cy={y} key={`${axis.key}-point`} r="3.5" />;
          })}
        </svg>
        <div className={styles.profileGraphLegend}>
          {axisScores.map((axis) => (
            <div className={styles.graphMetric} key={axis.key}>
              <span>{axis.label}</span>
              <strong>{axis.score}</strong>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
