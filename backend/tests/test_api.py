import os
import json
import sys
import tempfile
import unittest
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class ApiTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.TemporaryDirectory()
        os.environ["DATABASE_URL"] = f"sqlite:///{Path(cls.temp_dir.name) / 'test.db'}"
        os.environ["LLM_API_KEY"] = ""
        from app.config import get_settings
        from app.database import engine
        from app.main import app, initialize_database
        from app import models  # noqa: F401

        get_settings.cache_clear()
        cls.engine = engine
        initialize_database()
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        cls.client.close()
        cls.engine.dispose()
        os.environ.pop("DATABASE_URL", None)
        os.environ.pop("LLM_API_KEY", None)
        cls.temp_dir.cleanup()

    def test_health_check(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")

    def test_project_and_saved_output_persistence(self):
        project_response = self.client.post(
            "/api/projects",
            json={"title": "Checkout redesign", "description": "Reduce checkout friction."},
        )
        self.assertEqual(project_response.status_code, 201)
        project = project_response.json()
        self.assertEqual(project["title"], "Checkout redesign")

        output_response = self.client.post(
            "/api/design-outputs",
            json={
                "title": "Checkout flow",
                "content": "Reduce the number of required steps.",
                "project_id": project["id"],
            },
        )
        self.assertEqual(output_response.status_code, 201)
        self.assertEqual(output_response.json()["project_id"], project["id"])
        self.assertEqual(len(self.client.get("/api/design-outputs").json()), 1)
        update_response = self.client.put(
            f"/api/projects/{project['id']}",
            json={"status": "In progress"},
        )
        self.assertEqual(update_response.status_code, 200)
        self.assertEqual(update_response.json()["status"], "In progress")
        delete_response = self.client.delete(f"/api/projects/{project['id']}")
        self.assertEqual(delete_response.status_code, 204)
        self.assertEqual(self.client.get("/api/design-outputs").json(), [])

    def test_sample_project_is_seeded_and_labeled(self):
        response = self.client.get("/api/projects")
        sample = next(item for item in response.json() if item["title"] == "CampusConnect")
        self.assertTrue(sample["is_sample"])
        self.assertIn("college community app", sample["description"])

    def test_service_status_is_explicit_about_unconfigured_services(self):
        response = self.client.get("/api/status")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["llm_configured"])
        self.assertIn("knowledge_ready", response.json())

    def test_generator_reports_missing_llm_configuration(self):
        response = self.client.post(
            "/api/generate/brief",
            json={
                "product_idea": "A campus community app",
                "target_audience": "College students",
                "problem_statement": "Students miss relevant campus events.",
                "platform": "Web and mobile",
                "business_goals": "Increase event participation.",
            },
        )
        self.assertEqual(response.status_code, 503)

    def test_knowledge_query_reports_missing_llm_configuration(self):
        with patch(
            "app.services.knowledge.search_knowledge",
            return_value=[
                {
                    "source_id": "accessibility.md",
                    "source": "accessibility.md",
                    "title": "Accessibility Fundamentals",
                    "section": "Keyboard access",
                    "source_url": "",
                    "retrieval_date": "",
                    "content_type": "original_educational_summary",
                    "chunk_index": 0,
                    "content": "Keep focus visible.",
                    "similarity_score": 0.9,
                    "distance": 0.1,
                }
            ],
        ):
            response = self.client.post(
                "/api/knowledge/query",
                json={"question": "How should keyboard focus work?"},
            )
        self.assertEqual(response.status_code, 503)
        self.assertIn("LLM_API_KEY", response.json()["detail"])

    def test_knowledge_query_validates_question(self):
        response = self.client.post("/api/knowledge/query", json={"question": "  "})
        self.assertEqual(response.status_code, 422)

    def test_knowledge_query_with_empty_index_returns_insufficient_evidence(self):
        with (
            patch("app.services.knowledge.search_knowledge", return_value=[]),
            patch("app.services.knowledge.generate_answer", new=AsyncMock()) as provider,
        ):
            response = self.client.post(
                "/api/knowledge/query",
                json={"question": "What does the library say about keyboard access?"},
            )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload["insufficient_evidence"])
        self.assertIn("does not contain enough relevant evidence", payload["answer"])
        self.assertEqual(payload["citations"], [])
        provider.assert_not_awaited()

    def test_knowledge_sources_route_returns_indexed_source_metadata(self):
        from unittest.mock import MagicMock

        collection = MagicMock()
        collection.count.return_value = 2
        collection.get.return_value = {
            "ids": ["chunk-1", "chunk-2"],
            "metadatas": [
                {
                    "source_id": "accessibility.md",
                    "title": "Accessibility Fundamentals",
                    "source_url": "https://www.w3.org/WAI/",
                    "retrieval_date": "2026-10-21",
                    "content_type": "original_educational_summary",
                },
                {
                    "source_id": "accessibility.md",
                    "title": "Accessibility Fundamentals",
                    "source_url": "https://www.w3.org/WAI/",
                    "retrieval_date": "2026-10-21",
                    "content_type": "original_educational_summary",
                },
            ],
        }
        with patch("app.rag.retriever.get_collection", return_value=collection):
            response = self.client.get("/api/knowledge/sources")

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["indexed_chunks"], 2)
        self.assertEqual(payload["sources"][0]["title"], "Accessibility Fundamentals")
        self.assertEqual(payload["sources"][0]["chunk_count"], 2)
        self.assertEqual(payload["sources"][0]["source_url"], "https://www.w3.org/WAI/")
        self.assertEqual(payload["sources"][0]["retrieval_date"], "2026-10-21")

    def test_knowledge_reindex_route_returns_index_counts(self):
        with patch(
            "app.api.routes.reindex_knowledge",
            return_value={
                "source_count": 8,
                "chunk_count": 42,
                "embedding_model": "test-embedding-model",
            },
        ):
            response = self.client.post("/api/knowledge/reindex")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["source_count"], 8)
        self.assertEqual(response.json()["chunk_count"], 42)

    def test_workflow_request_validation(self):
        brief = self.client.post(
            "/api/generate/brief",
            json={
                "product_idea": "  ",
                "target_audience": "College students",
                "problem_statement": "Students miss campus events.",
                "platform": "Web",
                "business_goals": "Increase attendance.",
            },
        )
        review = self.client.post("/api/generate/review", json={})
        self.assertEqual(brief.status_code, 422)
        self.assertEqual(review.status_code, 422)

    def test_workflow_routes_return_structured_results_and_persist_to_project(self):
        from app.schemas import (
            ProductBriefOutput,
            UsabilityReviewOutput,
            UserFlowOutput,
            UserFlowStep,
            UserPersonaOutput,
        )

        project_id = next(
            item["id"]
            for item in self.client.get("/api/projects").json()
            if item["title"] == "CampusConnect"
        )
        outputs = [
            ProductBriefOutput(
                problem_statement="Students have difficulty discovering campus activities.",
                goals=["Improve event discovery"],
                target_users=["College students"],
                key_features=["Event search"],
                assumptions=["Students can use campus accounts"],
                scope=["Included: browsing", "Excluded: ticket payments"],
                success_metrics=["Event detail views"],
                open_questions=["Which event sources are available?"],
            ),
            UserPersonaOutput(
                persona_name="Curious Casey",
                context="A hypothetical commuter student at a large campus.",
                goals=["Find relevant events"],
                behaviors=["Checks a phone between classes"],
                motivations=["Build a campus community"],
                frustrations=["Event details are scattered"],
                needs=["Clear event information"],
                design_implications=["Offer topic filters"],
            ),
            UserFlowOutput(
                steps=[
                    UserFlowStep(title="Start", description="Open campus events.", node_type="start"),
                    UserFlowStep(
                        title="Choose an event",
                        description="Review event details.",
                        node_type="decision",
                        decision_options=["Join", "Keep browsing"],
                    ),
                    UserFlowStep(title="Finish", description="Confirm registration.", node_type="end"),
                ],
                alternate_paths=["Keep browsing returns to the event list."],
                error_recovery_states=["If registration fails, offer retry."],
            ),
            UsabilityReviewOutput(
                overall_summary="Clarify the primary action and event details.",
                findings=[
                    {
                        "severity": "high",
                        "affected_user": "Keyboard users",
                        "explanation": "Focus order is not described.",
                        "recommended_fix": "Verify controls are keyboard reachable.",
                        "wcag_reference": "WCAG 2.1.1",
                    }
                ],
            ),
        ]
        scenarios = [
            (
                "/api/generate/brief",
                "generate_product_brief",
                outputs[0],
                {
                    "product_idea": "A campus community app",
                    "target_audience": "College students",
                    "problem_statement": "Students miss relevant campus events.",
                    "platform": "Web and mobile",
                    "business_goals": "Increase event participation.",
                },
            ),
            (
                "/api/generate/persona",
                "generate_user_persona",
                outputs[1],
                {
                    "product_idea": "A campus community app",
                    "target_audience": "College students",
                    "user_goals": "Find relevant events.",
                },
            ),
            (
                "/api/generate/flow",
                "generate_user_flow",
                outputs[2],
                {
                    "user_goal": "Find and join a campus event.",
                    "entry_point": "Campus events home",
                    "product_context": "Events include details and registration.",
                },
            ),
            (
                "/api/generate/review",
                "generate_usability_review",
                outputs[3],
                {"interface_description": "An event details screen with a Join button."},
            ),
        ]

        for route, service, output, payload in scenarios:
            with self.subTest(route=route), patch(
                f"app.api.routes.{service}", new=AsyncMock(return_value=output)
            ):
                response = self.client.post(
                    route,
                    json={**payload, "project_id": project_id},
                )
                self.assertEqual(response.status_code, 200, response.text)
                body = response.json()
                self.assertIsInstance(body["output"], dict)
                self.assertEqual(body["saved_output"]["project_id"], project_id)
                self.assertTrue(body["saved_output"]["content"].strip())
                if route.endswith("/persona"):
                    self.assertIn("AI-generated hypothesis", body["output"]["validation_notice"])

        saved = self.client.get(f"/api/design-outputs?project_id={project_id}")
        self.assertEqual(len(saved.json()), 4)

    def test_invalid_provider_output_returns_gateway_error_without_saving(self):
        from app.services.workflows import WorkflowOutputError

        saved_before = self.client.get("/api/design-outputs").json()
        with patch(
            "app.api.routes.generate_product_brief",
            new=AsyncMock(side_effect=WorkflowOutputError("Invalid provider output.")),
        ):
            response = self.client.post(
                "/api/generate/brief",
                json={
                    "product_idea": "A campus community app",
                    "target_audience": "College students",
                    "problem_statement": "Students miss relevant events.",
                    "platform": "Web",
                    "business_goals": "Increase participation.",
                },
            )
        self.assertEqual(response.status_code, 502)
        self.assertEqual(self.client.get("/api/design-outputs").json(), saved_before)

    def test_generator_rejects_nonexistent_project_without_provider_call(self):
        with patch("app.api.routes.generate_product_brief", new=AsyncMock()) as generator:
            response = self.client.post(
                "/api/generate/brief",
                json={
                    "product_idea": "A campus community app",
                    "target_audience": "College students",
                    "problem_statement": "Students miss events.",
                    "platform": "Web",
                    "business_goals": "Increase participation.",
                    "project_id": 999999,
                },
            )
        self.assertEqual(response.status_code, 404)
        generator.assert_not_awaited()

    def test_knowledge_endpoint_does_not_fake_unavailable_retrieval(self):
        service_status = self.client.get("/api/status").json()
        if service_status["knowledge_ready"]:
            self.skipTest("A real indexed knowledge collection is available.")
        response = self.client.post(
            "/api/knowledge/ask",
            json={"prompt": "What is in the design knowledge base?"},
        )
        self.assertEqual(response.status_code, 503)

    def test_knowledge_chunking_produces_bounded_overlapping_chunks(self):
        from app.rag.ingest import _split_section

        chunks = _split_section(
            " ".join(f"student{i}" for i in range(100)),
            chunk_size=100,
            overlap=20,
        )
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(0 < len(chunk) <= 100 for chunk in chunks))
        self.assertEqual(_split_section("   ", chunk_size=100, overlap=20), [])

    def test_assistant_reports_missing_backend_configuration(self):
        response = self.client.post("/api/assistant", json={"prompt": "Review this checkout flow"})
        self.assertEqual(response.status_code, 503)
        self.assertIn("LLM_API_KEY", response.json()["detail"])


class WorkflowServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_json_mode_uses_backend_provider_key(self):
        import httpx

        from app.config import Settings
        from app.services.assistant import generate_answer

        captured = {}

        async def provider_response(request):
            captured["authorization"] = request.headers.get("Authorization")
            captured["payload"] = json.loads(request.content)
            return httpx.Response(
                200,
                json={"choices": [{"message": {"content": '{"ok": true}'}}]},
            )

        real_async_client = httpx.AsyncClient
        settings = Settings(
            llm_api_key="unit-test-api-key",
            llm_base_url="https://provider.test/v1",
            llm_model="test-model",
        )
        with (
            patch("app.services.assistant.get_settings", return_value=settings),
            patch(
                "app.services.assistant.httpx.AsyncClient",
                side_effect=lambda **kwargs: real_async_client(
                    transport=httpx.MockTransport(provider_response),
                    **kwargs,
                ),
            ),
        ):
            answer = await generate_answer("Return JSON.", json_mode=True)

        self.assertEqual(answer, '{"ok": true}')
        self.assertEqual(captured["authorization"], "Bearer unit-test-api-key")
        self.assertEqual(captured["payload"]["response_format"], {"type": "json_object"})

    async def test_persona_service_forces_hypothesis_notice(self):
        from app.schemas import UserPersonaRequest
        from app.services.workflows import generate_user_persona

        provider_payload = {
            "persona_name": "Curious Casey",
            "context": "Hypothetical commuter student.",
            "goals": ["Find a campus event"],
            "behaviors": ["Checks a mobile app"],
            "motivations": ["Meet other students"],
            "frustrations": ["Information is scattered"],
            "needs": ["Relevant recommendations"],
            "design_implications": ["Offer clear event filters"],
        }
        with patch(
            "app.services.workflows.generate_answer",
            new=AsyncMock(return_value=json.dumps(provider_payload)),
        ) as provider:
            result = await generate_user_persona(
                UserPersonaRequest(
                    product_idea="Campus community app",
                    target_audience="College students",
                    user_goals="Find campus events",
                )
            )

        self.assertIn("AI-generated hypothesis", result.validation_notice)
        self.assertTrue(provider.await_args.kwargs["json_mode"])

    async def test_review_service_does_not_return_ungrounded_wcag_reference(self):
        from app.schemas import UsabilityReviewRequest
        from app.services.workflows import generate_usability_review

        provider_payload = {
            "overall_summary": "Clarify the primary action.",
            "findings": [
                {
                    "severity": "medium",
                    "affected_user": "Keyboard users",
                    "explanation": "The provided notes do not describe focus order.",
                    "recommended_fix": "Test keyboard order and visible focus.",
                    "wcag_reference": "WCAG 2.1.1",
                }
            ],
        }
        with patch(
            "app.services.workflows.generate_answer",
            new=AsyncMock(return_value=json.dumps(provider_payload)),
        ):
            result = await generate_usability_review(
                UsabilityReviewRequest(interface_description="Event screen with a Join button.")
            )

        self.assertIsNone(result.findings[0].wcag_reference)
        self.assertIn("not a visual inspection", result.review_limitations)

    async def test_review_service_keeps_reference_found_in_retrieved_knowledge(self):
        from app.schemas import UsabilityReviewRequest
        from app.services.workflows import generate_usability_review

        provider_payload = {
            "overall_summary": "Check keyboard interaction.",
            "findings": [
                {
                    "severity": "medium",
                    "affected_user": "Keyboard users",
                    "explanation": "Focus behavior needs verification.",
                    "recommended_fix": "Test keyboard access.",
                    "wcag_reference": "WCAG 2.1.1",
                    "wcag_source": "wcag-reference.md",
                }
            ],
        }
        with (
            patch(
                "app.services.workflows._retrieve_review_knowledge",
                return_value=[
                    {
                        "content": "WCAG 2.1.1 Keyboard: all functionality is operable through a keyboard.",
                        "source": "wcag-reference.md",
                    }
                ],
            ),
            patch(
                "app.services.workflows.generate_answer",
                new=AsyncMock(return_value=json.dumps(provider_payload)),
            ) as provider,
        ):
            result = await generate_usability_review(
                UsabilityReviewRequest(interface_description="A screen with a Join button.")
            )

        self.assertEqual(result.findings[0].wcag_reference, "WCAG 2.1.1")
        self.assertEqual(result.findings[0].wcag_source, "wcag-reference.md")
        self.assertIn("retrieved_knowledge", provider.await_args.args[0])

    async def test_invalid_provider_json_is_reported_without_fallback(self):
        from app.schemas import ProductBriefRequest
        from app.services.workflows import WorkflowOutputError, generate_product_brief

        with patch(
            "app.services.workflows.generate_answer",
            new=AsyncMock(return_value="not valid JSON"),
        ):
            with self.assertRaises(WorkflowOutputError):
                await generate_product_brief(
                    ProductBriefRequest(
                        product_idea="Campus app",
                        target_audience="College students",
                        problem_statement="Students miss events.",
                        platform="Web",
                        business_goals="Increase participation.",
                    )
                )


class RagPipelineTestCase(unittest.IsolatedAsyncioTestCase):
    class DeterministicTestEmbedding:
        """Test-only vectors used to exercise Chroma nearest-neighbor retrieval."""

        def name(self):
            return "designmate-test-vectors"

        def embed_documents(self, input):
            return self(input)

        def embed_query(self, input):
            return self(input)

        def __call__(self, input):
            vectors = []
            for text in input:
                    normalized = text.casefold()
                    if any(term in normalized for term in ("keyboard", "focus", "accessibility")):
                        vectors.append([1.0, 0.0, 0.0])
                    elif any(term in normalized for term in ("event", "student", "campus")):
                        vectors.append([0.0, 1.0, 0.0])
                    else:
                        vectors.append([0.0, 0.0, 1.0])
            return vectors

    def test_document_loader_preserves_source_section_and_chunk_metadata(self):
        from app.config import Settings
        from app.rag.ingest import load_knowledge_documents

        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            (root / "keyboard.md").write_text(
                    "---\n"
                    "title: Keyboard Design Notes\n"
                    "source_url: https://www.w3.org/WAI/\n"
                    "retrieval_date: 2026-10-21\n"
                    "content_type: original_educational_summary\n"
                    "---\n"
                    "# Keyboard access\n"
                    + ("Keyboard focus should remain visible. " * 25)
                    + "\n## Recovery\n"
                    + ("Provide a clear recovery action. " * 15),
                    encoding="utf-8",
            )
            with patch(
                "app.rag.ingest.get_settings",
                return_value=Settings(
                    rag_chunk_size=200,
                    rag_chunk_overlap=30,
                ),
            ):
                chunks = load_knowledge_documents(root, max_file_bytes=20_000)

        self.assertGreater(len(chunks), 2)
        self.assertEqual({chunk.title for chunk in chunks}, {"Keyboard Design Notes"})
        self.assertEqual({chunk.source_id for chunk in chunks}, {"keyboard.md"})
        self.assertEqual({chunk.source_url for chunk in chunks}, {"https://www.w3.org/WAI/"})
        self.assertEqual({chunk.retrieval_date for chunk in chunks}, {"2026-10-21"})
        self.assertIn("Keyboard access", {chunk.section for chunk in chunks})
        self.assertIn("Recovery", {chunk.section for chunk in chunks})
        self.assertTrue(all(chunk.chunk_id for chunk in chunks))

    def test_ingestion_rejects_oversized_documents(self):
        from app.rag.ingest import load_knowledge_documents

        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            (root / "large.txt").write_text("too large", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "exceeds"):
                    load_knowledge_documents(root, max_file_bytes=3)

    @unittest.skipUnless(find_spec("chromadb"), "Optional RAG dependency chromadb is not installed.")
    def test_chroma_retrieval_uses_vectors_and_returns_citation_metadata(self):
        import chromadb

        from app.rag.ingest import reindex_knowledge
        from app.rag.retriever import search_knowledge

        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            documents = root / "docs"
            documents.mkdir()
            (documents / "keyboard.md").write_text(
                    "---\ntitle: Keyboard Access Guide\n"
                    "source_url: https://www.w3.org/WAI/\n"
                    "retrieval_date: 2026-10-21\n"
                    "content_type: original_educational_summary\n---\n"
                    "# Visible focus\n"
                    "Keyboard focus should remain visible while navigating the interface.",
                    encoding="utf-8",
            )
            (documents / "events.md").write_text(
                    "---\ntitle: Campus Events Guide\n"
                    "source_url: https://example.org/events\n"
                    "retrieval_date: 2026-10-21\n---\n"
                    "# Event discovery\n"
                    "Students can browse campus events and find relevant activities.",
                    encoding="utf-8",
            )
            client = chromadb.EphemeralClient()
            collection = client.get_or_create_collection(
                    name="test_knowledge",
                    embedding_function=self.DeterministicTestEmbedding(),
                    metadata={"hnsw:space": "cosine"},
            )
            report = reindex_knowledge(documents, collection=collection)

            with patch("app.rag.retriever.get_collection", return_value=collection):
                    matches = search_knowledge(
                        "keyboard focus accessibility",
                        limit=2,
                        max_distance=0.2,
                    )

        self.assertEqual(report["source_count"], 2)
        self.assertEqual(report["chunk_count"], 2)
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0]["title"], "Keyboard Access Guide")
        self.assertEqual(matches[0]["section"], "Visible focus")
        self.assertEqual(matches[0]["source_url"], "https://www.w3.org/WAI/")
        self.assertEqual(matches[0]["retrieval_date"], "2026-10-21")
        self.assertGreaterEqual(matches[0]["similarity_score"], 0.8)

    async def test_grounded_query_returns_only_actual_retrieved_citations(self):
        from app.schemas import KnowledgeQueryRequest
        from app.services.knowledge import query_knowledge_base

        chunks = [
            {
                    "source_id": "accessibility.md",
                    "source": "accessibility.md",
                    "title": "Accessibility Fundamentals",
                    "section": "Keyboard access",
                    "source_url": "https://www.w3.org/WAI/",
                    "retrieval_date": "2026-10-21",
                    "content_type": "original_educational_summary",
                    "chunk_index": 1,
                    "content": "Keep keyboard focus visible as a person moves through interactive controls.",
                    "similarity_score": 0.91,
                    "distance": 0.09,
            }
        ]
        provider_output = {
            "answer": "Keyboard focus should be visible.",
            "sourced_principles": [
                    {"text": "Make focus location visible.", "citation_ids": ["S1", "S999"]}
            ],
            "additional_suggestions": ["Test the flow with keyboard users."],
        }
        with (
            patch("app.services.knowledge.search_knowledge", return_value=chunks),
            patch(
                    "app.services.knowledge.generate_answer",
                    new=AsyncMock(return_value=json.dumps(provider_output)),
            ) as provider,
        ):
            result = await query_knowledge_base(
                    KnowledgeQueryRequest(question="How should keyboard focus be presented?")
            )

        self.assertFalse(result.insufficient_evidence)
        self.assertEqual([citation.citation_id for citation in result.citations], ["S1"])
        self.assertEqual(result.citations[0].title, "Accessibility Fundamentals")
        self.assertEqual(result.citations[0].section, "Keyboard access")
        self.assertEqual(result.citations[0].excerpt, chunks[0]["content"])
        self.assertEqual(result.sourced_principles[0].citation_ids, ["S1"])
        self.assertIn("retrieved_evidence", json.loads(provider.await_args.args[0]))

    async def test_empty_index_declines_and_does_not_call_llm(self):
        from app.services.knowledge import (
            INSUFFICIENT_EVIDENCE_ANSWER,
            query_knowledge_base,
        )
        from app.schemas import KnowledgeQueryRequest

        with (
            patch("app.services.knowledge.search_knowledge", return_value=[]),
            patch("app.services.knowledge.generate_answer", new=AsyncMock()) as provider,
        ):
            result = await query_knowledge_base(
                    KnowledgeQueryRequest(question="How should focus work?")
            )
        self.assertTrue(result.insufficient_evidence)
        self.assertEqual(result.answer, INSUFFICIENT_EVIDENCE_ANSWER)
        self.assertEqual(result.citations, [])
        provider.assert_not_awaited()
