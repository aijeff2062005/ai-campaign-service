from app.core.config import settings
from app.providers.base import ContentProvider
from app.providers.llm_gate import LlmGateProvider, ProviderConfigurationError
from app.providers.mock import MockProvider


def get_provider() -> ContentProvider:
    if settings.llm_provider == "mock":
        return MockProvider()
    if settings.llm_provider == "llm-gate":
        return LlmGateProvider()
    raise ProviderConfigurationError(
        f"Unsupported LLM_PROVIDER: {settings.llm_provider}"
    )

