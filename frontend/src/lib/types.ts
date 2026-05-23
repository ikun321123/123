export type RunStatus =
  | "pending"
  | "streaming"
  | "completed"
  | "partial_completed"
  | "failed"
  | "cancelling"
  | "cancelled";

export type CardStatus = "pending" | "streaming" | "ready" | "partial" | "failed";

export type CardType =
  | "concept_explainer"
  | "knowledge_map"
  | "practice_set"
  | "code_demo"
  | "learning_path"
  | "extension_reading"
  | "project_brief"
  | "media_asset";

export interface Citation {
  unit_id: string;
  version: string;
  label: string;
  reason: string;
}

export interface CardAction {
  action_id: string;
  label: string;
  kind: string;
}

export interface FailureMetadata {
  source?: string | null;
  task_id?: string | null;
  message?: string | null;
  [key: string]: unknown;
}

export interface CardError {
  code: string;
  message: string;
  recover_hint?: string;
}

export type CardActionVisualState = "idle" | "pending" | "error";

export interface CardActionState {
  status: CardActionVisualState;
  message?: string;
  disabled?: boolean;
  retryOf?: string;
}

export interface CardActionRequest {
  runId: string;
  stageId: string;
  cardId: string;
  action: CardAction;
}

export type CardActionHandler = (request: CardActionRequest) => Promise<void> | void;

export interface ResourceCard {
  card_id: string;
  run_id: string;
  stage_id: string;
  card_type: CardType;
  slot_key?: string | null;
  title: string;
  subtitle?: string | null;
  status: CardStatus;
  priority: string;
  default_expanded: boolean;
  is_shell?: boolean;
  retryable: boolean;
  error: CardError | null;
  summary_tags: string[];
  citations: Citation[];
  source_snapshot_ids: string[];
  actions: CardAction[];
  body: Record<string, unknown>;
}

export type KnowledgeMapNodeKind = "concept" | "method";

export interface KnowledgeMapNode {
  id: string;
  label: string;
  kind: KnowledgeMapNodeKind;
}

export interface KnowledgeMapEdge {
  from: string;
  to: string;
  label?: string;
}

export type KnowledgeMapMode = "concept_graph";

export interface KnowledgeMapBody {
  body_type: "knowledge_map_body";
  map_title: string;
  map_mode: KnowledgeMapMode;
  nodes: KnowledgeMapNode[];
  edges: KnowledgeMapEdge[];
  focus_nodes: string[];
  reading_hint: string;
}

export interface LearningPathStage {
  stage_id: string;
  label: string;
  status: string;
  goal: string;
}

export interface LearningPath {
  path_title: string;
  estimated_total_time: string;
  current_stage_index: number;
  stages: LearningPathStage[];
}

export interface LearnerProfileDimension {
  value: string | string[];
  summary?: string;
  evidence?: string;
  updated_at?: string;
}

export interface LearnerProfile {
  major_background: LearnerProfileDimension;
  learning_goal: LearnerProfileDimension;
  knowledge_foundation: LearnerProfileDimension;
  weak_topics: LearnerProfileDimension;
  cognitive_style: LearnerProfileDimension;
  resource_preference: LearnerProfileDimension;
  common_mistakes?: LearnerProfileDimension;
  time_budget?: LearnerProfileDimension;
  last_updated_at?: string;
  [key: string]: LearnerProfileDimension | string | undefined;
}

export interface AssessmentSummary {
  knowledge_mastery: number | null;
  resource_fit_score: number | null;
  learning_risk_level: string | null;
  weak_knowledge_tags: string[];
  recommended_resource_types: string[];
  recommended_plan_adjustments: string[];
  diagnosis_status: "pending" | "ready" | "failed" | string | null;
  llm_diagnosis: string | null;
  adjustment_rationale: string | null;
  student_facing_summary: string | null;
  updated_at: string | null;
}

export interface RunSnapshot {
  run_id: string;
  status: RunStatus;
  student_id?: string | null;
  current_stage: string;
  created_at: string;
  updated_at: string;
  idempotency_key?: string | null;
  learner_profile?: LearnerProfile;
  retrieval_snapshot_summary?: {
    snapshot_id: string;
    knowledge_version: string;
    unit_count: number;
  } | null;
  learning_path?: LearningPath;
  cards_by_stage?: Record<string, ResourceCard[]>;
  stage_slots?: Record<string, Record<string, string>>;
  sidebar_summary?: {
    input_summary?: string;
    latest_key_events?: string[];
    failure?: FailureMetadata | null;
  };
  assessment_summary?: AssessmentSummary | null;
  cancel_state?: string;
  failure?: FailureMetadata | null;
}

export interface RunSummary {
  run_id: string;
  status: RunStatus | string;
  current_stage?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
  failure?: FailureMetadata | null;
}

export interface RunListResponse {
  runs: RunSummary[];
}

export interface CreateRunPayload {
  user_input: string;
  goal_type: string;
  time_budget: string;
  preferred_resource_style: string[];
  course_scope: string[];
  student_id?: string;
}

export type FollowupMode = "run_revision" | "tutor_question";

export interface FollowupRunPayload {
  message: string;
  mode: FollowupMode;
}

export interface CreateRunResponse {
  run_id: string;
  status: RunStatus;
  current_stage: string;
  stream_url: string;
  poll_url: string;
  created_at: string;
}

export interface FollowupRunResponse {
  run_id: string;
  status: RunStatus;
  current_stage: string;
  accepted_at: string;
}

export interface CancelRunResponse {
  run_id: string;
  status: string;
  current_stage?: string | null;
  message?: string | null;
}

export interface RegenerateCardPayload {
  card_id: string;
  stage_id?: string;
}

export interface RegenerateCardResponse {
  run_id: string;
  card_id: string;
  stage_id?: string | null;
  status: string;
  message?: string | null;
  updated_at?: string | null;
}

export interface SseMessage {
  event: string;
  data: Record<string, unknown>;
}

export type SidebarMessageRole = "student" | "tutor";

export interface SidebarMessage {
  id: string;
  role: SidebarMessageRole;
  text: string;
  createdAt?: string;
  triggeredCards?: CardType[];
}

export interface TutorAnswerEventData extends Record<string, unknown> {
  message: string;
  question: string;
  current_stage: string;
  triggered_cards: CardType[];
}

export interface RunEventRecord {
  event_id: string;
  event_type: string;
  stage?: string | null;
  payload: Record<string, unknown>;
  created_at?: string | null;
}

export interface RunEventsResponse {
  run_id: string;
  events: RunEventRecord[];
}

export interface RunTaskRecord {
  task_id: string;
  run_id: string;
  task_type: string;
  stage_id: string;
  status: string;
  target_card_type?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
}

export interface RunTasksResponse {
  run_id: string;
  tasks: RunTaskRecord[];
}

export interface StudentProfileHistoryChange {
  field: string;
  previous_value: string | string[];
  next_value: string | string[];
}

export interface StudentProfileHistoryEntry {
  updated_at: string;
  source: string;
  changes?: StudentProfileHistoryChange[];
  profile?: LearnerProfile;
}

export interface StudentProfileSnapshot {
  student_id: string;
  latest_profile: LearnerProfile;
  profile_history: StudentProfileHistoryEntry[];
  created_at?: string | null;
  updated_at?: string | null;
}

export interface PracticeAttemptPayload {
  card_id: string;
  stage_id: string;
  question_id: string;
  knowledge_tags: string[];
  is_correct: boolean;
  attempt_count: number;
  response_text: string;
  confidence_level?: string | null;
}

export interface ResourceFeedbackPayload {
  card_id: string;
  stage_id: string;
  resource_type: string;
  helpfulness_rating: number;
  difficulty_rating: string;
  want_more_like_this: boolean;
  comment?: string | null;
}
