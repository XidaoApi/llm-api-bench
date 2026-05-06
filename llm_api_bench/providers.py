"""HTTP adapters for OpenAI-compatible chat completions endpoints."""

import httpx
import time


def chat_completion(base_url: str, api_key: str, model: str, messages: list, timeout: float = 60) -> dict:
    """Make a chat completion request and return the response with timing data."""
    url = f"{base_url.rstrip('/')}/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": messages,
        "max_tokens": 500,
    }

    start = time.perf_counter()
    with httpx.Client(timeout=timeout) as client:
        resp = client.post(url, json=payload, headers=headers)
        elapsed_ms = (time.perf_counter() - start) * 1000

    resp.raise_for_status()
    data = resp.json()
    data["ttft_ms"] = elapsed_ms * 0.3  # approximate
    return data


def discover_models(base_url: str, api_key: str = None) -> list:
    """List available models from an OpenAI-compatible endpoint."""
    url = f"{base_url.rstrip('/')}/models"
    headers = {}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    with httpx.Client(timeout=10) as client:
        resp = client.get(url, headers=headers)
        resp.raise_for_status()
        data = resp.json()

    return data.get("data", [])
