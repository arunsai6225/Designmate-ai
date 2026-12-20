import json
import re
from importlib.util import find_spec
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from app.schemas import (
    ProductBriefOutput,
    ProductBriefRequest,
    UsabilityReviewOutput,
    UsabilityReviewRequest,
    UserFlowOutput,
    UserFlowRequest,
    UserPersonaOutput,
    UserPersonaRequest,
)
from app.services.assistant import generate_answer
from app.config import get_settings


OutputModel = TypeVar("OutputModel", bound=BaseModel)


class WorkflowOutputError(Exception):
    """Raised when the provider does not return a valid workflow result."""


async def _generate_structured(
    workflow: str,
    request: BaseModel,
    output_model: type[OutputModel],
    requirements: str,
    extra_context: list[dict[str, str]] | None = None,
) -> OutputModel:
    input_data: dict[str, object] = {
        "request": request.model_dump(exclude={"project_id"})
    }
    if extra_context:
        input_data["retrieved_knowledge"] = extra_context
    input_json = json.dumps(input_data, ensure_ascii=False)
    answer = await generate_answer(
        f"Workflow: {workflow}\nInputs (JSON):\n{input_json}",
        (
            "You are DesignMate, a senior UI/UX design assistant. Return exactly one valid JSON "
            "object, without markdown fences, that conforms to this JSON Schema:\n"
            f"{json.dumps(output_model.model_json_schema(), ensure_ascii=False)}\n\n"
            f"Workflow-specific requirements: {requirements}\n"
            "Do not add properties outside the schema. Be specific and practical. Never fabricate "
            "research evidence, citations, or visual observations."
        ),
        json_mode=True,
    )
    content = answer.strip()
    fenced = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", content, flags=re.DOTALL | re.IGNORECASE)
    if fenced:
        content = fenced.group(1)
    try:
        parsed = json.loads(content)
        output = output_model.model_validate(parsed)
    except (json.JSONDecodeError, ValidationError) as exc:
        raise WorkflowOutputError(
            f"The configured AI provider returned an invalid {workflow} response. Please regenerate."
        ) from exc
    if isinstance(output, UserPersonaOutput):
        output.validation_notice = (
            "AI-generated hypothesis — validate with real user research before use."
        )
    if isinstance(output, UsabilityReviewOutput):
        output.review_limitations = (
            "This is a text-based heuristic review, not a visual inspection or a substitute "
            "for testing with users and assistive technology."
        )
        for finding in output.findings:
            matching_source = next(
                (
                    source
                    for source in (extra_context or [])
                    if finding.wcag_reference
                    and finding.wcag_reference.casefold()
                    in source["content"].casefold()
                ),
                None,
            )
            if matching_source is None:
                finding.wcag_reference = None
                finding.wcag_source = None
            else:
                finding.wcag_source = matching_source["source"]
    return output


async def generate_product_brief(request: ProductBriefRequest) -> ProductBriefOutput:
    return await _generate_structured(
        "product brief",
        request,
        ProductBriefOutput,
        "Include problem_statement, goals, target_users, key_features, assumptions, scope, "
        "success_metrics, and open_questions. The scope list must clearly distinguish included "
        "and excluded work.",
    )


async def generate_user_persona(request: UserPersonaRequest) -> UserPersonaOutput:
    return await _generate_structured(
        "user persona",
        request,
        UserPersonaOutput,
        "Include persona_name, context, goals, behaviors, motivations, frustrations, needs, and "
        "design_implications. Treat all synthesized traits as hypotheses, not research findings.",
    )


async def generate_user_flow(request: UserFlowRequest) -> UserFlowOutput:
    return await _generate_structured(
        "user flow",
        request,
        UserFlowOutput,
        "Return ordered steps. Start with a start node and finish with an end node. Include at "
        "least one meaningful decision node when appropriate; decision_options must name its "
        "outcomes. Also include alternate_paths and error_recovery_states.",
    )


async def generate_usability_review(
    request: UsabilityReviewRequest,
) -> UsabilityReviewOutput:
    review_context = "\n".join(
        value
        for value in (
            request.feature_description,
            request.design_notes,
            request.interface_description,
        )
        if value
    )
    retrieved = _retrieve_review_knowledge(review_context)
    return await _generate_structured(
        "usability and accessibility review",
        request,
        UsabilityReviewOutput,
        "Include findings with severity, affected_user, explanation, recommended_fix, and "
        "wcag_reference. Set every wcag_reference to null unless a reference is explicitly "
        "quoted in retrieved knowledge supplied in the input, and set wcag_source to that "
        "source's name. Do not claim screenshot or "
        "visual inspection; this is a text-only review.",
        retrieved,
    )


def _retrieve_review_knowledge(query: str) -> list[dict[str, str]]:
    if find_spec("chromadb") is None or find_spec("sentence_transformers") is None:
        return []
    import chromadb

    settings = get_settings()
    client = chromadb.PersistentClient(path=settings.chroma_persist_directory)
    exists = any(
        getattr(collection, "name", collection) == "design_knowledge"
        for collection in client.list_collections()
    )
    if not exists or client.get_collection("design_knowledge").count() == 0:
        return []
    from app.rag.retriever import search_knowledge

    return search_knowledge(query)


def format_output_markdown(output: BaseModel) -> str:
    data = output.model_dump()
    sections: list[str] = []
    for key, value in data.items():
        if key in {"validation_notice", "review_limitations"}:
            continue
        heading = key.replace("_", " ").title()
        if isinstance(value, list):
            if value and isinstance(value[0], dict):
                lines = []
                for index, item in enumerate(value, start=1):
                    label = (
                        item.get("title")
                        or item.get("persona_name")
                        or item.get("severity")
                        or f"Step {index}"
                    )
                    details = [
                        f"**{name.replace('_', ' ').title()}:** {detail}"
                        for name, detail in item.items()
                        if name not in {"title", "severity"} and detail not in (None, [], "")
                    ]
                    lines.append(f"- **{label}**")
                    lines.extend(f"  - {detail}" for detail in details)
                body = "\n".join(lines)
            else:
                body = "\n".join(f"- {item}" for item in value)
        else:
            body = str(value)
        sections.append(f"## {heading}\n\n{body}")
    if isinstance(output, UserPersonaOutput):
        sections.insert(
            0,
            f"> **{output.validation_notice}**",
        )
    if isinstance(output, UsabilityReviewOutput):
        sections.append(f"> **Review limitation:** {output.review_limitations}")
    return "\n\n".join(sections)
