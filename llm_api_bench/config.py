"""YAML config loading and validation."""

import os
import yaml
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass
class ProviderConfig:
    name: str
    base_url: str
    api_key: str
    models: list[str] = field(default_factory=list)
    timeout: float = 60.0
    max_retries: int = 3


@dataclass
class BenchmarkConfig:
    name: str
    type: str  # latency, throughput, cost, quality
    prompt: str = "Hello, how are you?"
    concurrent_requests: list[int] = field(default_factory=lambda: [1])
    iterations: int = 3
    duration_seconds: int = 60
    judge_model: Optional[str] = None
    rubric: Optional[str] = None
    test_cases: list[dict] = field(default_factory=list)
    prompt_tokens: int = 100
    completion_tokens: int = 200


@dataclass
class BenchConfig:
    providers: list[ProviderConfig]
    benchmarks: list[BenchmarkConfig]
    output: dict = field(default_factory=lambda: {"format": ["json"], "path": "./results"})


def _env_expand(value: str) -> str:
    """Expand ${VAR} references in strings."""
    if isinstance(value, str) and "${" in value:
        for key, val in os.environ.items():
            value = value.replace(f"${{{key}}}", val)
    return value


def load_config(path: str) -> BenchConfig:
    """Load and parse a bench.yaml config file."""
    raw = Path(path).read_text()
    # Expand env vars in the raw YAML
    for key, val in os.environ.items():
        raw = raw.replace(f"${{{key}}}", val)

    data = yaml.safe_load(raw)

    providers = []
    for p in data.get("providers", []):
        providers.append(ProviderConfig(
            name=p["name"],
            base_url=p["base_url"],
            api_key=p.get("api_key", ""),
            models=p.get("models", []),
            timeout=p.get("timeout", 60),
            max_retries=p.get("max_retries", 3),
        ))

    benchmarks = []
    for b in data.get("benchmarks", []):
        benchmarks.append(BenchmarkConfig(
            name=b["name"],
            type=b["type"],
            prompt=b.get("prompt", "Hello, how are you?"),
            concurrent_requests=b.get("concurrent_requests", [1]),
            iterations=b.get("iterations", 3),
            duration_seconds=b.get("duration_seconds", 60),
            judge_model=b.get("judge_model"),
            rubric=b.get("rubric"),
            test_cases=b.get("test_cases", []),
            prompt_tokens=b.get("prompt_tokens", 100),
            completion_tokens=b.get("completion_tokens", 200),
        ))

    return BenchConfig(
        providers=providers,
        benchmarks=benchmarks,
        output=data.get("output", {}),
    )
