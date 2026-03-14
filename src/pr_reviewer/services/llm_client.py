from __future__ import annotations

from dataclasses import dataclass
import json
from typing import Any

import httpx

from ..config import settings


@dataclass(frozen=True)
class ProviderConfig:
    provider: str
    base_url: str
    model: str
    api_key: str
    endpoint_path: str
    headers: dict[str, str]


class LLMClient:
    def __init__(self) -> None:
        providers = self._build_provider_configs()
        self._providers = providers
        self.enabled = bool(self._providers)
        self.provider = self._providers[0].provider if self._providers else "none"
        self._clients = [
            httpx.AsyncClient(
                base_url=provider.base_url,
                timeout=settings.llm_timeout_seconds,
                headers=provider.headers,
            )
            for provider in self._providers
        ]

    async def close(self) -> None:
        for client in self._clients:
            await client.aclose()

    async def json_completion(self, system_prompt: str, user_prompt: str) -> dict[str, Any] | None:
        payload, _, _ = await self.json_completion_with_trace(system_prompt, user_prompt)
        return payload

    async def json_completion_with_trace(
        self,
        system_prompt: str,
        user_prompt: str,
    ) -> tuple[dict[str, Any] | None, list[dict[str, Any]], str | None]:
        if not self.enabled:
            return None, [], None

        attempts: list[dict[str, Any]] = []

        for provider, client in zip(self._providers, self._clients, strict=True):
            payload = {
                "model": provider.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "response_format": {"type": "json_object"},
                "temperature": 0.1,
            }

            try:
                resp = await client.post(provider.endpoint_path, json=payload)
                resp.raise_for_status()
                data = resp.json()
                content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
                parsed = json.loads(content)
                attempts.append(
                    {
                        "provider": provider.provider,
                        "model": provider.model,
                        "status": "success",
                    }
                )
                return parsed, attempts, provider.provider
            except (json.JSONDecodeError, KeyError, TypeError):
                attempts.append(
                    {
                        "provider": provider.provider,
                        "model": provider.model,
                        "status": "failed",
                        "error": "invalid-json",
                    }
                )
                continue
            except httpx.HTTPStatusError as exc:
                attempts.append(
                    {
                        "provider": provider.provider,
                        "model": provider.model,
                        "status": "failed",
                        "error": f"http-{exc.response.status_code}",
                    }
                )
                continue
            except httpx.HTTPError as exc:
                attempts.append(
                    {
                        "provider": provider.provider,
                        "model": provider.model,
                        "status": "failed",
                        "error": type(exc).__name__,
                    }
                )
                continue

        return None, attempts, None

    def _build_provider_configs(self) -> list[ProviderConfig]:
        ordered = [settings.llm_provider] + [
            item.strip() for item in settings.llm_fallback_providers.split(",") if item.strip()
        ]
        normalized: list[str] = []
        for name in ordered:
            lowered = name.lower()
            if lowered not in normalized:
                normalized.append(lowered)

        providers: list[ProviderConfig] = []
        for provider in normalized:
            config = self._provider_config(provider)
            if config is not None:
                providers.append(config)
        return providers

    def _provider_config(self, provider: str) -> ProviderConfig | None:
        endpoint_path = settings.llm_endpoint_path
        headers = {"Content-Type": "application/json"}

        if provider == "openrouter":
            api_key = settings.llm_openrouter_api_key or settings.llm_api_key
            if not api_key:
                return None
            headers["Authorization"] = f"Bearer {api_key}"
            if settings.llm_openrouter_site_url:
                headers["HTTP-Referer"] = settings.llm_openrouter_site_url
            if settings.llm_openrouter_app_name:
                headers["X-Title"] = settings.llm_openrouter_app_name
            return ProviderConfig(
                provider=provider,
                base_url="https://openrouter.ai/api/v1",
                model=settings.llm_openrouter_model,
                api_key=api_key,
                endpoint_path=endpoint_path,
                headers=headers,
            )

        if provider == "github_models":
            api_key = settings.llm_github_models_api_key or settings.llm_api_key
            if not api_key:
                return None
            headers["Authorization"] = f"Bearer {api_key}"
            return ProviderConfig(
                provider=provider,
                base_url="https://models.inference.ai.azure.com",
                model=settings.llm_github_models_model,
                api_key=api_key,
                endpoint_path=endpoint_path,
                headers=headers,
            )

        if provider == "ollama":
            return ProviderConfig(
                provider=provider,
                base_url=settings.llm_ollama_base_url,
                model=settings.llm_ollama_model,
                api_key="",
                endpoint_path=endpoint_path,
                headers=headers,
            )

        if provider == "custom":
            if not settings.llm_base_url:
                return None
            api_key = settings.llm_api_key
            if api_key:
                headers["Authorization"] = f"Bearer {api_key}"
            return ProviderConfig(
                provider=provider,
                base_url=settings.llm_base_url,
                model=settings.llm_model,
                api_key=api_key,
                endpoint_path=endpoint_path,
                headers=headers,
            )

        return None
