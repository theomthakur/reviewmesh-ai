import asyncio
import json

import httpx

from src.pr_reviewer.services.llm_client import LLMClient, ProviderConfig


class _FakeResponse:
    def __init__(self, status_code: int, payload: dict[str, object]):
        self.status_code = status_code
        self._payload = payload
        self.request = httpx.Request("POST", "https://example.com/chat/completions")

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise httpx.HTTPStatusError(
                "status error",
                request=self.request,
                response=httpx.Response(self.status_code, request=self.request),
            )

    def json(self) -> dict[str, object]:
        return self._payload


class _FakeClient:
    def __init__(self, response: _FakeResponse):
        self._response = response

    async def post(self, endpoint: str, json: dict[str, object]) -> _FakeResponse:  # noqa: A002
        return self._response

    async def aclose(self) -> None:
        return None


async def _run_fallback_test() -> None:
    client = LLMClient()
    client._providers = [
        ProviderConfig(
            provider="openrouter",
            base_url="https://openrouter.ai/api/v1",
            model="m1",
            api_key="k1",
            endpoint_path="/chat/completions",
            headers={"Content-Type": "application/json"},
        ),
        ProviderConfig(
            provider="ollama",
            base_url="http://localhost:11434/v1",
            model="m2",
            api_key="",
            endpoint_path="/chat/completions",
            headers={"Content-Type": "application/json"},
        ),
    ]
    client._clients = [
        _FakeClient(_FakeResponse(429, {})),
        _FakeClient(
            _FakeResponse(
                200,
                {
                    "choices": [
                        {
                            "message": {
                                "content": json.dumps({"agent_name": "security", "findings": []}),
                            }
                        }
                    ]
                },
            )
        ),
    ]
    client.enabled = True

    payload, attempts, used_provider = await client.json_completion_with_trace("sys", "usr")

    assert payload is not None
    assert used_provider == "ollama"
    assert len(attempts) == 2
    assert attempts[0]["provider"] == "openrouter"
    assert attempts[0]["status"] == "failed"
    assert attempts[1]["provider"] == "ollama"
    assert attempts[1]["status"] == "success"

    await client.close()


def test_json_completion_uses_fallback_provider() -> None:
    asyncio.run(_run_fallback_test())
