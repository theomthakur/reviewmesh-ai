from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    github_token: str = ""
    github_api_base: str = "https://api.github.com"

    llm_provider: str = "openrouter"
    llm_api_key: str = ""
    llm_model: str = "meta-llama/llama-3.1-8b-instruct:free"
    llm_fallback_providers: str = "github_models,ollama"
    llm_base_url: str = ""
    llm_timeout_seconds: int = 30
    llm_openrouter_api_key: str = ""
    llm_openrouter_model: str = "meta-llama/llama-3.1-8b-instruct:free"
    llm_openrouter_site_url: str = ""
    llm_openrouter_app_name: str = "multi-agent-pr-reviewer"
    llm_github_models_api_key: str = ""
    llm_github_models_model: str = "gpt-4o-mini"
    llm_ollama_base_url: str = "http://localhost:11434/v1"
    llm_ollama_model: str = "llama3.1:8b"
    llm_endpoint_path: str = "/chat/completions"

    db_path: str = ".data/reviewer.db"
    max_patch_chars: int = 16000
    post_comment_by_default: bool = False


settings = Settings()
