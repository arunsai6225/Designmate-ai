import json

from pydantic import ValidationError

from app.config import get_settings
from app.schemas import (
    KnowledgeCitation,
    KnowledgeQueryResponse,
    KnowledgeQueryRequest,
    SourcedPrinciple,
)
from app.services.assistant import (
    AssistantNotConfigured,
    AssistantUpstreamError,
    generate_answer,
)
from app.services.workflows import WorkflowOutputError
from app.rag.retriever import RagUnavailableError, search_knowledge


INSUFFICIENT_EVIDENCE_ANSWER = (
    "The knowledge base does not contain enough relevant evidence to answer this question."
)


async def query_knowledge_base(
    request: KnowledgeQueryRequest,
) -> KnowledgeQueryResponse:
    matches = search_knowledge(request.question, limit=request.top_k)
    if not matches:
        return KnowledgeQueryResponse(
            answer=INSUFFICIENT_EVIDENCE_ANSWER,
            sourced_principles=[],
            additional_suggestions=[],
            citations=[],
            insufficient_evidence=True,
        )

    indexed_chunks = [
        {
            "citation_id": f"S{index}",
            "title": match["title"],
            "source": match["source"],
            "section": match["section"],
            "source_url": match["source_url"],
            "retrieval_date": match["retrieval_date"],
            "excerpt": match["content"],
            "similarity_score": match["similarity_score"],
        }
        for index, match in enumerate(matches, start=1)
    ]
    prompt = {
        "question": request.question,
        "retrieved_evidence": indexed_chunks,
    }
    system_prompt = (
        "You are DesignMate's grounded UX and accessibility knowledge assistant. Answer only "
        "from the supplied retrieved evidence. Return one JSON object with exactly these fields: "
        '"answer" (string), "sourced_principles" (array of objects with "text" and '
        '"citation_ids"), and "additional_suggestions" (array of strings). Use citation_ids '
        "such as S1 only when that evidence directly supports the principle. Do not invent sources, "
        "quotes, URLs, section names, or WCAG references. Put advice not stated in the evidence "
        "under additional_suggestions and label it as general suggestions. If the evidence is "
        "insufficient, say so in answer and leave sourced_principles empty."
    )

    try:
        generated = await generate_answer(
            json.dumps(prompt, ensure_ascii=False),
            system_prompt,
            json_mode=True,
        )
    except (AssistantNotConfigured, AssistantUpstreamError):
        raise

    try:
        parsed = json.loads(generated)
        answer_text = parsed["answer"]
        principles = [
            SourcedPrinciple.model_validate(item)
            for item in parsed["sourced_principles"]
        ]
        suggestions = parsed["additional_suggestions"]
        if not isinstance(answer_text, str) or not answer_text.strip():
            raise ValueError("Answer must be a non-empty string.")
        if not isinstance(suggestions, list) or any(
            not isinstance(item, str) or not item.strip() for item in suggestions
        ):
            raise ValueError("Additional suggestions must be non-empty strings.")
    except (json.JSONDecodeError, KeyError, TypeError, ValueError, ValidationError) as exc:
        raise WorkflowOutputError(
            "The configured AI provider returned an invalid grounded answer. Please retry."
        ) from exc

    citation_map = {item["citation_id"]: item for item in indexed_chunks}
    valid_principles: list[SourcedPrinciple] = []
    cited_ids: set[str] = set()
    for principle in principles:
        valid_ids = [
            citation_id for citation_id in principle.citation_ids
            if citation_id in citation_map
        ]
        if valid_ids:
            valid_principles.append(
                SourcedPrinciple(
                    text=principle.text,
                    citation_ids=list(dict.fromkeys(valid_ids)),
                )
            )
            cited_ids.update(valid_ids)

    insufficient = not valid_principles
    if insufficient:
        answer_text = INSUFFICIENT_EVIDENCE_ANSWER

    citations = [
        KnowledgeCitation.model_validate(citation_map[citation_id])
        for citation_id in sorted(cited_ids, key=lambda value: int(value[1:]))
    ]
    return KnowledgeQueryResponse(
        answer=answer_text.strip(),
        sourced_principles=valid_principles,
        additional_suggestions=[
            suggestion.strip() for suggestion in suggestions
        ] if not insufficient else [],
        citations=citations,
        insufficient_evidence=insufficient,
    )


def list_knowledge_sources() -> dict:
    from app.rag.retriever import get_collection

    settings = get_settings()
    collection = get_collection(create=False, load_embeddings=False)
    if collection is None or collection.count() == 0:
        return {
            "sources": [],
            "indexed_chunks": 0,
            "embedding_model": settings.embedding_model,
        }

    result = collection.get(include=["metadatas"])
    grouped: dict[str, dict] = {}
    for metadata in result.get("metadatas", []) or []:
        source_id = str(metadata.get("source_id", metadata.get("source", "unknown")))
        source = grouped.setdefault(
            source_id,
            {
                "source": source_id,
                "title": metadata.get("title", source_id),
                "source_url": metadata.get("source_url", ""),
                "retrieval_date": metadata.get("retrieval_date", ""),
                "content_type": metadata.get("content_type", "educational_summary"),
                "chunk_count": 0,
            },
        )
        source["chunk_count"] += 1
    return {
        "sources": sorted(grouped.values(), key=lambda source: source["title"].casefold()),
        "indexed_chunks": len(result.get("ids", [])),
        "embedding_model": settings.embedding_model,
    }


def knowledge_index_status() -> tuple[bool, int]:
    try:
        from app.rag.retriever import get_collection

        collection = get_collection(create=False, load_embeddings=False)
    except RagUnavailableError:
        return False, 0
    if collection is None:
        return False, 0
    count = collection.count()
    return count > 0, count
