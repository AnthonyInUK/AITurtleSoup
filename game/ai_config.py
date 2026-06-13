import os
from openai import AsyncOpenAI


def ai_provider() -> str:
    return os.getenv("AI_PROVIDER", "mock").lower()


def ai_model() -> str:
    provider = ai_provider()
    if provider == "ollama":
        return os.getenv("OLLAMA_MODEL", "qwen2.5:7b")
    if provider == "deepseek":
        return os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
    return os.getenv("AI_MODEL", "deepseek-chat")


def ai_base_url() -> str:
    provider = ai_provider()
    if provider == "ollama":
        return os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")
    if provider == "deepseek":
        return os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
    return os.getenv("AI_BASE_URL", "https://api.deepseek.com")


def ai_api_key() -> str:
    provider = ai_provider()
    if provider == "ollama":
        return os.getenv("OLLAMA_API_KEY", "ollama")
    if provider == "deepseek":
        return os.getenv("DEEPSEEK_API_KEY", "")
    return os.getenv("AI_API_KEY", os.getenv("DEEPSEEK_API_KEY", ""))


def make_client() -> AsyncOpenAI:
    return AsyncOpenAI(
        api_key=ai_api_key(),
        base_url=ai_base_url(),
    )
