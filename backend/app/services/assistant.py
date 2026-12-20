import httpx

from app.config import get_settings


class AssistantNotConfigured(Exception):
    pass


class AssistantUpstreamError(Exception):
    pass


async def generate_answer(
    prompt: str,
    system_prompt: str | None = None,
    *,
    json_mode: bool = False,
) -> str:
    settings = get_settings()
    if not settings.llm_api_key:
        raise AssistantNotConfigured(
            "The assistant is not configured yet. Add an LLM_API_KEY to the backend .env file."
        )

    endpoint = f"{settings.llm_base_url.rstrip('/')}/chat/completions"
    request_data = {
        "model": settings.llm_model,
        "messages": [
            {
                "role": "system",
                "content": system_prompt
                or (
                    "You are DesignMate, a practical UI/UX design assistant. "
                    "Give clear, thoughtful guidance and distinguish assumptions "
                    "from recommendations."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.6,
    }
    if json_mode:
        request_data["response_format"] = {"type": "json_object"}
    try:
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.post(
                endpoint,
                headers={"Authorization": f"Bearer {settings.llm_api_key}"},
                json=request_data,
            )
            response.raise_for_status()
            try:
                payload = response.json()
            except ValueError as exc:
                raise AssistantUpstreamError(
                    "The configured LLM returned an invalid JSON response."
                ) from exc
    except httpx.TimeoutException as exc:
        raise AssistantUpstreamError("The configured LLM request timed out.") from exc
    except httpx.HTTPStatusError as exc:
        raise AssistantUpstreamError(
            f"The configured LLM rejected the request (HTTP {exc.response.status_code})."
        ) from exc
    except httpx.RequestError as exc:
        raise AssistantUpstreamError("The configured LLM could not be reached.") from exc

    try:
        answer = payload["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise AssistantUpstreamError(
            "The configured LLM returned an unexpected response."
        ) from exc
    if not isinstance(answer, str) or not answer.strip():
        raise AssistantUpstreamError("The configured LLM returned an empty response.")
    return answer.strip()
