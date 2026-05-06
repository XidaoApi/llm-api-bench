"""2026 LLM pricing data (per 1M tokens in USD)."""

PRICING = {
    # OpenAI
    "gpt-5.5": {"input": 3.00, "output": 15.00},
    "gpt-5.5-mini": {"input": 0.60, "output": 2.40},
    "gpt-5.5-nano": {"input": 0.15, "output": 0.60},
    "gpt-4.1": {"input": 2.50, "output": 10.00},
    "gpt-4.1-mini": {"input": 0.50, "output": 1.50},
    "o4-mini": {"input": 1.50, "output": 6.00},

    # Anthropic
    "claude-opus-4-6": {"input": 15.00, "output": 75.00},
    "claude-sonnet-4-6": {"input": 3.00, "output": 15.00},
    "claude-haiku-4-5": {"input": 0.80, "output": 4.00},

    # Google
    "gemini-2.5-pro": {"input": 1.25, "output": 5.00},
    "gemini-2.5-flash": {"input": 0.15, "output": 0.60},
    "gemini-3.0-pro": {"input": 2.00, "output": 8.00},

    # DeepSeek
    "deepseek-v3": {"input": 0.14, "output": 0.28},
    "deepseek-r1": {"input": 0.55, "output": 2.19},

    # Mistral
    "mistral-large-latest": {"input": 2.00, "output": 6.00},
    "mistral-small-latest": {"input": 0.20, "output": 0.60},

    # Meta (via providers)
    "llama-4-maverick": {"input": 0.30, "output": 0.30},
    "llama-4-scout": {"input": 0.15, "output": 0.15},

    # Xiaomi
    "mimo-v2.5-pro": {"input": 0.50, "output": 2.00},

    # Qwen
    "qwen3-235b": {"input": 0.50, "output": 2.00},
    "qwen3-30b": {"input": 0.10, "output": 0.40},
}


def get_pricing(model: str) -> dict:
    """Get pricing for a model. Falls back to a reasonable default."""
    return PRICING.get(model, {"input": 3.00, "output": 15.00})
