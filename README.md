# ReviewMesh AI

ReviewMesh AI is a multi-agent GitHub pull request reviewer that combines specialized Security, Performance, and Test Coverage agents, then uses a Judge agent to merge findings into a single severity-ranked report with clear merge recommendations. It integrates GitHub APIs, static analysis, and free-LLM failover to automate high-signal code reviews, reduce manual review time, and improve release quality.

A production-style, portfolio-ready agentic system that reviews GitHub pull requests with four agents:

- Security agent
- Performance agent
- Test coverage agent
- Judge agent (merges and ranks findings)

This project is optimized for free/low-cost LLM APIs and includes deterministic static-analysis integration so it still produces value when LLM quotas are limited.

## Free LLM Options

You can run this project with any OpenAI-compatible free tier endpoint.

1. OpenRouter free models
2. GitHub Models (if your account has access)
3. Ollama local models (fully free, no API key)

Default failover order is:

1. OpenRouter
2. GitHub Models
3. Ollama

Example `.env` configurations:

```bash
# OpenRouter free models
LLM_PROVIDER=openrouter
LLM_FALLBACK_PROVIDERS=github_models,ollama
LLM_OPENROUTER_API_KEY=your_openrouter_key
LLM_OPENROUTER_MODEL=meta-llama/llama-3.1-8b-instruct:free
LLM_OPENROUTER_SITE_URL=http://localhost
LLM_OPENROUTER_APP_NAME=multi-agent-pr-reviewer
```

```bash
# GitHub Models
LLM_GITHUB_MODELS_API_KEY=your_github_token
LLM_GITHUB_MODELS_MODEL=gpt-4o-mini
```

```bash
# Ollama (local, no key required)
LLM_OLLAMA_BASE_URL=http://localhost:11434/v1
LLM_OLLAMA_MODEL=llama3.1:8b
```

## Features

- GitHub PR ingestion using GitHub REST API
- Parallel specialist agents
- Optional Semgrep integration for security checks
- Judge agent for dedupe + severity normalization
- Structured JSON report + markdown summary
- SQLite run history
- Optional PR comment posting
- Provider fallback trace per agent in API response

## Architecture

1. Ingest PR metadata and diff from GitHub API.
2. Run deterministic analyzers (Semgrep when available).
3. Execute Security, Performance, and Test Coverage agents in parallel.
4. Each agent uses LLM failover: primary provider then configured fallbacks.
5. Judge agent deduplicates and severity-ranks findings.
6. Persist the run to SQLite and optionally post markdown output back to the PR.

The API response includes `llm_usage` with per-agent provider attempt traces for demo observability.

## Quickstart

1. Create and activate a Python virtual environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Copy env template:

```bash
cp .env.example .env
```

4. Set at minimum:

- `GITHUB_TOKEN`
- one remote LLM key: `LLM_OPENROUTER_API_KEY` or `LLM_GITHUB_MODELS_API_KEY`
- optional local fallback: Ollama running on localhost

5. Run server:

```bash
uvicorn src.pr_reviewer.main:app --reload
```

6. Trigger review:

```bash
curl -X POST http://127.0.0.1:8000/review \
  -H "Content-Type: application/json" \
  -d '{"pr_url":"https://github.com/OWNER/REPO/pull/123","post_comment":false}'
```

## API

- `GET /health`
- `POST /review`

## Environment variables

See `.env.example` for all available settings.

## Notes

- If Semgrep is not installed, the system continues without it.
- If no LLM key is configured, the service uses heuristic findings only.
- Intended as a starter that you can harden with eval datasets and CI integration.
