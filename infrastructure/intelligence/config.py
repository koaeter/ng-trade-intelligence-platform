"""Environment-backed construction for the optional AI provider."""
import os

from infrastructure.intelligence.openai_compatible import OpenAICompatibleProvider


def configured_provider() -> OpenAICompatibleProvider:
    """Build the provider from deployment secrets; never provide a default model."""
    base_url = os.getenv("TRADE_AI_BASE_URL", "").strip()
    api_key = os.getenv("TRADE_AI_API_KEY", "")
    model = os.getenv("TRADE_AI_MODEL", "").strip()
    if not base_url or not api_key.strip() or not model:
        raise RuntimeError(
            "TRADE_AI_BASE_URL, TRADE_AI_API_KEY, and TRADE_AI_MODEL must be configured"
        )
    try:
        timeout = float(os.getenv("TRADE_AI_TIMEOUT_SECONDS", "45"))
        output_tokens = int(os.getenv("TRADE_AI_MAX_OUTPUT_TOKENS", "3000"))
    except ValueError as exc:
        raise RuntimeError("AI provider limits must be numeric") from exc
    return OpenAICompatibleProvider(
        base_url=base_url,
        api_key=api_key,
        model=model,
        timeout_seconds=timeout,
        max_output_tokens=output_tokens,
    )
