from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class StrictSchemaModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CardBodyMetadataSchema(StrictSchemaModel):
    refresh_count: int | None = None
    refreshed_at: str | None = None
    refresh_note: str | None = None
    followup_message: str | None = None
    followup_updated_at: str | None = None


class LearningPathStageSchema(StrictSchemaModel):
    stage_id: str
    label: str
    status: str
    goal: str


class LearningPathSchema(StrictSchemaModel):
    path_title: str
    estimated_total_time: str
    current_stage_index: int
    stages: list[LearningPathStageSchema]


class LearningPathBodySchema(LearningPathSchema, CardBodyMetadataSchema):
    body_type: Literal["learning_path_body"]
    first_action: str | None = None
    why_this_order: str | None = None


class DiagnosisSchema(StrictSchemaModel):
    weak_point_summary: str
    why_this_happens: str


class CoreExplanationSchema(StrictSchemaModel):
    headline: str
    paragraphs: list[str]


class MiniExampleSchema(StrictSchemaModel):
    prompt: str
    answer: str


class ConceptExplainerBodySchema(CardBodyMetadataSchema):
    body_type: Literal["concept_explainer_body"]
    diagnosis: DiagnosisSchema
    core_explanation: CoreExplanationSchema
    key_points: list[str]
    common_traps: list[str]
    mini_example: MiniExampleSchema
    next_bridge: str


class KnowledgeMapNodeSchema(StrictSchemaModel):
    id: str
    label: str
    kind: str


class KnowledgeMapEdgeSchema(StrictSchemaModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    from_: str = Field(alias="from")
    to: str
    label: str


class KnowledgeMapBodySchema(CardBodyMetadataSchema):
    body_type: Literal["knowledge_map_body"]
    map_title: str
    map_mode: str
    nodes: list[KnowledgeMapNodeSchema]
    edges: list[KnowledgeMapEdgeSchema]
    focus_nodes: list[str]
    reading_hint: str


class PracticeQuestionSchema(StrictSchemaModel):
    question_id: str
    type: str
    prompt: str
    options: list[str] | None = None
    answer: str | None = None
    hint: str


class PracticeSetBodySchema(CardBodyMetadataSchema):
    body_type: Literal["practice_set_body"]
    goal: str
    difficulty: str
    questions: list[PracticeQuestionSchema]
    success_criteria: str
    next_bridge: str


class CodeDemoLineNoteSchema(StrictSchemaModel):
    line_ref: str
    note: str


class CodeDemoBodySchema(CardBodyMetadataSchema):
    body_type: Literal["code_demo_body"]
    language: str
    scenario: str
    snippet: str
    line_notes: list[CodeDemoLineNoteSchema]
    implementation_focus: list[str]
    common_bug: str
    next_bridge: str


class ExtensionReadingItemSchema(StrictSchemaModel):
    title: str
    why_it_matters: str


class ExtensionReadingBodySchema(CardBodyMetadataSchema):
    body_type: Literal["extension_reading_body"]
    reading_items: list[ExtensionReadingItemSchema]


class ProjectBriefBodySchema(CardBodyMetadataSchema):
    body_type: Literal["project_brief_body"]
    project_title: str
    goal: str
    deliverables: list[str]


class MediaAssetSceneSchema(StrictSchemaModel):
    scene: int
    visual: str
    narration: str


class MediaAssetBodySchema(CardBodyMetadataSchema):
    body_type: Literal["media_asset_body"]
    format: str
    scenes: list[MediaAssetSceneSchema]


SCHEMA_REGISTRY: dict[str, type[BaseModel]] = {
    "learning_path": LearningPathSchema,
    "learning_path_body": LearningPathBodySchema,
    "concept_explainer_body": ConceptExplainerBodySchema,
    "knowledge_map_body": KnowledgeMapBodySchema,
    "practice_set_body": PracticeSetBodySchema,
    "code_demo_body": CodeDemoBodySchema,
    "extension_reading_body": ExtensionReadingBodySchema,
    "project_brief_body": ProjectBriefBodySchema,
    "media_asset_body": MediaAssetBodySchema,
}


def get_schema_model(schema_name: str) -> type[BaseModel]:
    try:
        return SCHEMA_REGISTRY[schema_name]
    except KeyError as exc:
        raise KeyError(f"Unknown schema: {schema_name}") from exc


def validate_schema_payload(schema_name: str, payload: dict[str, object]) -> dict[str, object]:
    model = get_schema_model(schema_name)
    return model.model_validate(payload).model_dump(by_alias=True)
