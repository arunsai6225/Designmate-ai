from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class ProjectCreate(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    description: str = Field(default="", max_length=500)
    status: str = Field(default="Planning", min_length=1, max_length=32)


class ProjectUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=500)
    status: str | None = Field(default=None, min_length=1, max_length=32)


class ProjectRead(BaseModel):
    id: int
    title: str
    description: str
    status: str
    is_sample: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DesignOutputCreate(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    content: str = Field(min_length=1)
    project_id: int | None = None


class DesignOutputRead(BaseModel):
    id: int
    title: str
    content: str
    project_id: int | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AssistantRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=6000)


class AssistantResponse(BaseModel):
    answer: str
    sources: list[str] = Field(default_factory=list)


class WorkflowRequest(BaseModel):
    project_id: int | None = None

    @field_validator("*", mode="before")
    @classmethod
    def trim_workflow_strings(cls, value):
        return value.strip() if isinstance(value, str) else value


class ProductBriefRequest(WorkflowRequest):
    product_idea: str = Field(min_length=3, max_length=2000)
    target_audience: str = Field(min_length=3, max_length=1200)
    problem_statement: str = Field(min_length=3, max_length=2000)
    platform: str = Field(min_length=1, max_length=120)
    business_goals: str = Field(min_length=3, max_length=1500)
    constraints: str = Field(default="", max_length=1500)


class UserPersonaRequest(WorkflowRequest):
    product_idea: str = Field(min_length=3, max_length=2000)
    target_audience: str = Field(min_length=3, max_length=1200)
    research_notes: str = Field(default="", max_length=2500)
    user_goals: str = Field(min_length=3, max_length=1500)
    known_pain_points: str = Field(default="", max_length=1500)


class UserFlowRequest(WorkflowRequest):
    user_goal: str = Field(min_length=3, max_length=1200)
    entry_point: str = Field(min_length=2, max_length=600)
    product_context: str = Field(min_length=3, max_length=2000)


class UsabilityReviewRequest(WorkflowRequest):
    feature_description: str = Field(default="", max_length=2000)
    design_notes: str = Field(default="", max_length=2500)
    interface_description: str = Field(default="", max_length=4000)

    @model_validator(mode="after")
    def require_review_material(self):
        if not any(
            value.strip()
            for value in (
                self.feature_description,
                self.design_notes,
                self.interface_description,
            )
        ):
            raise ValueError(
                "Provide a feature description, design notes, or interface description."
            )
        return self


class WorkflowOutput(BaseModel):
    @field_validator("*", mode="before")
    @classmethod
    def trim_output_strings(cls, value):
        return value.strip() if isinstance(value, str) else value

    model_config = ConfigDict(extra="forbid")


class ProductBriefOutput(WorkflowOutput):
    problem_statement: str = Field(min_length=1)
    goals: list[str] = Field(min_length=1)
    target_users: list[str] = Field(min_length=1)
    key_features: list[str] = Field(min_length=1)
    assumptions: list[str] = Field(min_length=1)
    scope: list[str] = Field(min_length=1)
    success_metrics: list[str] = Field(min_length=1)
    open_questions: list[str] = Field(min_length=1)


class UserPersonaOutput(WorkflowOutput):
    persona_name: str = Field(min_length=1)
    context: str = Field(min_length=1)
    goals: list[str] = Field(min_length=1)
    behaviors: list[str] = Field(min_length=1)
    motivations: list[str] = Field(min_length=1)
    frustrations: list[str] = Field(min_length=1)
    needs: list[str] = Field(min_length=1)
    design_implications: list[str] = Field(min_length=1)
    validation_notice: Literal[
        "AI-generated hypothesis — validate with real user research before use."
    ] = "AI-generated hypothesis — validate with real user research before use."


class UserFlowStep(WorkflowOutput):
    title: str = Field(min_length=1, max_length=160)
    description: str = Field(min_length=1, max_length=500)
    node_type: Literal["start", "step", "decision", "end", "error"] = "step"
    decision_options: list[str] = Field(default_factory=list, max_length=6)


class UserFlowOutput(WorkflowOutput):
    steps: list[UserFlowStep] = Field(min_length=2, max_length=20)
    alternate_paths: list[str] = Field(min_length=1, max_length=12)
    error_recovery_states: list[str] = Field(min_length=1, max_length=12)


class UsabilityFinding(WorkflowOutput):
    severity: Literal["critical", "high", "medium", "low"]
    affected_user: str = Field(min_length=1)
    explanation: str = Field(min_length=1)
    recommended_fix: str = Field(min_length=1)
    wcag_reference: str | None = None
    wcag_source: str | None = None


class UsabilityReviewOutput(WorkflowOutput):
    findings: list[UsabilityFinding] = Field(min_length=1, max_length=30)
    overall_summary: str = Field(min_length=1)
    review_limitations: str = (
        "This is a text-based heuristic review, not a visual inspection or a substitute "
        "for testing with users and assistive technology."
    )


class WorkflowSavedOutput(BaseModel):
    id: int
    title: str
    content: str
    project_id: int | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ProductBriefResult(BaseModel):
    output: ProductBriefOutput
    saved_output: WorkflowSavedOutput


class UserPersonaResult(BaseModel):
    output: UserPersonaOutput
    saved_output: WorkflowSavedOutput


class UserFlowResult(BaseModel):
    output: UserFlowOutput
    saved_output: WorkflowSavedOutput


class UsabilityReviewResult(BaseModel):
    output: UsabilityReviewOutput
    saved_output: WorkflowSavedOutput


class ServiceStatus(BaseModel):
    llm_configured: bool
    llm_model: str
    embedding_model: str
    rag_dependencies_installed: bool
    knowledge_documents: int
    knowledge_indexed_documents: int
    knowledge_ready: bool


class KnowledgeQueryRequest(BaseModel):
    question: str = Field(min_length=4, max_length=4000)
    top_k: int = Field(default=5, ge=1, le=10)

    @field_validator("question", mode="before")
    @classmethod
    def trim_question(cls, value):
        return value.strip() if isinstance(value, str) else value


class KnowledgeCitation(BaseModel):
    citation_id: str
    title: str
    source: str
    section: str
    source_url: str = ""
    retrieval_date: str = ""
    excerpt: str
    similarity_score: float = Field(ge=0, le=1)


class SourcedPrinciple(BaseModel):
    text: str
    citation_ids: list[str] = Field(min_length=1)


class KnowledgeQueryResponse(BaseModel):
    answer: str
    sourced_principles: list[SourcedPrinciple]
    additional_suggestions: list[str]
    citations: list[KnowledgeCitation]
    insufficient_evidence: bool


class KnowledgeSource(BaseModel):
    source: str
    title: str
    source_url: str = ""
    retrieval_date: str = ""
    content_type: str
    chunk_count: int = Field(ge=0)


class KnowledgeSourceList(BaseModel):
    sources: list[KnowledgeSource]
    indexed_chunks: int
    embedding_model: str


class KnowledgeReindexResult(BaseModel):
    source_count: int
    chunk_count: int
    embedding_model: str
