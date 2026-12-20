from importlib.util import find_spec
from pathlib import Path
from collections.abc import Awaitable, Callable
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import DesignOutput, Project
from app.schemas import (
    AssistantRequest,
    AssistantResponse,
    DesignOutputCreate,
    DesignOutputRead,
    KnowledgeQueryRequest,
    KnowledgeQueryResponse,
    KnowledgeReindexResult,
    KnowledgeSourceList,
    ProductBriefRequest,
    ProductBriefResult,
    ProjectCreate,
    ProjectRead,
    ProjectUpdate,
    ServiceStatus,
    UsabilityReviewRequest,
    UsabilityReviewResult,
    UserFlowRequest,
    UserFlowResult,
    UserPersonaRequest,
    UserPersonaResult,
    WorkflowRequest,
)
from app.services.assistant import (
    AssistantNotConfigured,
    AssistantUpstreamError,
    generate_answer,
)
from app.config import get_settings
from app.services.workflows import (
    WorkflowOutputError,
    format_output_markdown,
    generate_product_brief,
    generate_usability_review,
    generate_user_flow,
    generate_user_persona,
)
from app.services.knowledge import (
    knowledge_index_status,
    list_knowledge_sources,
    query_knowledge_base,
)
from app.rag.ingest import reindex_knowledge
from app.rag.retriever import RagUnavailableError

router = APIRouter(prefix="/api")


@router.get("/projects", response_model=list[ProjectRead])
def list_projects(db: Session = Depends(get_db)) -> list[Project]:
    return list(db.scalars(select(Project).order_by(Project.created_at.desc())))


@router.post("/projects", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
def create_project(payload: ProjectCreate, db: Session = Depends(get_db)) -> Project:
    project = Project(**payload.model_dump())
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@router.get("/projects/{project_id}", response_model=ProjectRead)
def get_project(project_id: int, db: Session = Depends(get_db)) -> Project:
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    return project


@router.put("/projects/{project_id}", response_model=ProjectRead)
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    db: Session = Depends(get_db),
) -> Project:
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    for field, value in payload.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(project, field, value)
    db.commit()
    db.refresh(project)
    return project


@router.delete("/projects/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: int, db: Session = Depends(get_db)) -> None:
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    db.delete(project)
    db.commit()


@router.get("/design-outputs", response_model=list[DesignOutputRead])
def list_design_outputs(
    project_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[DesignOutput]:
    query = select(DesignOutput).order_by(DesignOutput.created_at.desc())
    if project_id is not None:
        query = query.where(DesignOutput.project_id == project_id)
    return list(db.scalars(query))


@router.post(
    "/design-outputs",
    response_model=DesignOutputRead,
    status_code=status.HTTP_201_CREATED,
)
def create_design_output(
    payload: DesignOutputCreate, db: Session = Depends(get_db)
) -> DesignOutput:
    if payload.project_id is not None and db.get(Project, payload.project_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    output = DesignOutput(**payload.model_dump())
    db.add(output)
    db.commit()
    db.refresh(output)
    return output


@router.post("/assistant", response_model=AssistantResponse)
async def ask_assistant(payload: AssistantRequest) -> AssistantResponse:
    try:
        answer = await generate_answer(payload.prompt)
    except AssistantNotConfigured as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except AssistantUpstreamError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    return AssistantResponse(answer=answer)


async def _execute_workflow(
    payload: WorkflowRequest,
    db: Session,
    generator: Callable[[Any], Awaitable[Any]],
    title: str,
) -> dict[str, Any]:
    if payload.project_id is not None and db.get(Project, payload.project_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    try:
        output = await generator(payload)
    except AssistantNotConfigured as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except AssistantUpstreamError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except WorkflowOutputError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    saved_output = DesignOutput(
        title=title,
        content=format_output_markdown(output),
        project_id=payload.project_id,
    )
    db.add(saved_output)
    db.commit()
    db.refresh(saved_output)
    return {"output": output, "saved_output": saved_output}


@router.post("/generate/brief", response_model=ProductBriefResult)
async def create_product_brief(
    payload: ProductBriefRequest,
    db: Session = Depends(get_db),
) -> ProductBriefResult:
    return await _execute_workflow(payload, db, generate_product_brief, "Product brief")


@router.post("/generate/persona", response_model=UserPersonaResult)
async def create_user_persona(
    payload: UserPersonaRequest,
    db: Session = Depends(get_db),
) -> UserPersonaResult:
    return await _execute_workflow(payload, db, generate_user_persona, "User persona")


@router.post("/generate/flow", response_model=UserFlowResult)
async def create_user_flow(
    payload: UserFlowRequest,
    db: Session = Depends(get_db),
) -> UserFlowResult:
    return await _execute_workflow(payload, db, generate_user_flow, "User flow")


@router.post("/generate/review", response_model=UsabilityReviewResult)
async def create_usability_review(
    payload: UsabilityReviewRequest,
    db: Session = Depends(get_db),
) -> UsabilityReviewResult:
    return await _execute_workflow(payload, db, generate_usability_review, "Usability review")


@router.get("/status", response_model=ServiceStatus)
def get_service_status() -> ServiceStatus:
    settings = get_settings()
    knowledge_path = Path(__file__).resolve().parents[2] / "data" / "knowledge"
    documents = (
        [
            path for path in knowledge_path.rglob("*")
            if path.is_file() and path.suffix.lower() in {".md", ".txt", ".pdf"}
            and path.name.lower() != "readme.md"
        ]
        if knowledge_path.exists()
        else []
    )
    rag_installed = find_spec("chromadb") is not None and find_spec("sentence_transformers") is not None
    knowledge_ready, indexed_documents = knowledge_index_status()
    return ServiceStatus(
        llm_configured=bool(settings.llm_api_key),
        llm_model=settings.llm_model,
        embedding_model=settings.embedding_model,
        rag_dependencies_installed=rag_installed,
        knowledge_documents=len(documents),
        knowledge_indexed_documents=indexed_documents,
        knowledge_ready=rag_installed and knowledge_ready,
    )


@router.post("/knowledge/query", response_model=KnowledgeQueryResponse)
async def query_knowledge(
    payload: KnowledgeQueryRequest,
) -> KnowledgeQueryResponse:
    try:
        return await query_knowledge_base(payload)
    except AssistantNotConfigured as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except AssistantUpstreamError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
    except WorkflowOutputError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
    except RagUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc


@router.get("/knowledge/sources", response_model=KnowledgeSourceList)
def get_knowledge_sources() -> KnowledgeSourceList:
    try:
        return KnowledgeSourceList(**list_knowledge_sources())
    except RagUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc


@router.post("/knowledge/reindex", response_model=KnowledgeReindexResult)
def reindex_knowledge_sources() -> KnowledgeReindexResult:
    try:
        return KnowledgeReindexResult(**reindex_knowledge())
    except RagUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except (OSError, UnicodeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Could not re-index knowledge files: {exc}",
        ) from exc


@router.post("/knowledge/ask", response_model=AssistantResponse)
async def ask_knowledge(payload: AssistantRequest) -> AssistantResponse:
    service_status = get_service_status()
    if not service_status.knowledge_ready:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Knowledge search is unavailable. Install the optional RAG dependencies and add knowledge documents first.",
        )
    try:
        from app.rag.retriever import search_knowledge

        matches = search_knowledge(payload.prompt)
        if not matches:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No relevant knowledge sources were found for that question.",
            )
        source_context = "\n\n".join(
            f"Source: {match['source']}\n{match['content']}" for match in matches
        )
        answer = await generate_answer(
            f"Question: {payload.prompt}\n\nRetrieved knowledge:\n{source_context}",
            "Answer using the retrieved knowledge below. If it does not contain the answer, say so. "
            "Cite sources by their provided source name. Do not invent citations.",
        )
    except AssistantNotConfigured as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except AssistantUpstreamError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    return AssistantResponse(
        answer=answer,
        sources=list(dict.fromkeys(match["source"] for match in matches)),
    )
