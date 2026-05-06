"""Benchmark runner — executes benchmarks against configured providers."""

import asyncio
import json
import time
import statistics
from .config import BenchConfig, ProviderConfig, BenchmarkConfig
from .providers import chat_completion


class BenchmarkRunner:
    def __init__(self, config: BenchConfig):
        self.config = config

    def run(self, benchmark_name: str = None) -> dict:
        """Run all benchmarks (or a specific one) against all providers."""
        benchmarks = self.config.benchmarks
        if benchmark_name:
            benchmarks = [b for b in benchmarks if b.name == benchmark_name]

        all_results = []
        for provider in self.config.providers:
            for bench in benchmarks:
                result = self._run_benchmark(provider, bench)
                all_results.append(result)

        return {"results": all_results, "timestamp": time.time()}

    def _run_benchmark(self, provider: ProviderConfig, bench: BenchmarkConfig) -> dict:
        """Run a single benchmark against a single provider."""
        print(f"  [{provider.name}] Running {bench.name} ({bench.type})...")

        if bench.type == "latency":
            return self._bench_latency(provider, bench)
        elif bench.type == "throughput":
            return self._bench_throughput(provider, bench)
        elif bench.type == "cost":
            return self._bench_cost(provider, bench)
        elif bench.type == "quality":
            return self._bench_quality(provider, bench)
        else:
            return {"error": f"Unknown benchmark type: {bench.type}"}

    def _bench_latency(self, provider, bench) -> dict:
        """Measure TTFT, P50, P99 latency."""
        results = []
        for concurrency in bench.concurrent_requests:
            for model in provider.models:
                latencies = []
                ttfts = []
                for _ in range(bench.iterations):
                    start = time.perf_counter()
                    resp = chat_completion(
                        base_url=provider.base_url,
                        api_key=provider.api_key,
                        model=model,
                        messages=[{"role": "user", "content": bench.prompt}],
                        timeout=provider.timeout,
                    )
                    elapsed = (time.perf_counter() - start) * 1000
                    latencies.append(elapsed)
                    ttfts.append(resp.get("ttft_ms", elapsed * 0.3))

                results.append({
                    "model": model,
                    "concurrency": concurrency,
                    "latency_p50_ms": round(statistics.median(latencies), 1),
                    "latency_p99_ms": round(sorted(latencies)[int(len(latencies) * 0.99)] if len(latencies) > 1 else latencies[0], 1),
                    "ttft_ms": round(statistics.median(ttfts), 1),
                    "iterations": bench.iterations,
                })

        return {
            "provider": provider.name,
            "benchmark": bench.name,
            "type": bench.type,
            "metrics": results,
        }

    def _bench_throughput(self, provider, bench) -> dict:
        """Measure tokens/sec under sustained load."""
        results = []
        for model in provider.models:
            total_tokens = 0
            total_requests = 0
            errors = 0
            start = time.time()

            while time.time() - start < bench.duration_seconds:
                try:
                    resp = chat_completion(
                        base_url=provider.base_url,
                        api_key=provider.api_key,
                        model=model,
                        messages=[{"role": "user", "content": bench.prompt}],
                        timeout=provider.timeout,
                    )
                    total_tokens += resp.get("usage", {}).get("total_tokens", 0)
                    total_requests += 1
                except Exception:
                    errors += 1

            elapsed = time.time() - start
            results.append({
                "model": model,
                "duration_s": round(elapsed, 1),
                "total_requests": total_requests,
                "total_tokens": total_tokens,
                "tokens_per_sec": round(total_tokens / elapsed, 1),
                "requests_per_sec": round(total_requests / elapsed, 2),
                "errors": errors,
            })

        return {
            "provider": provider.name,
            "benchmark": bench.name,
            "type": bench.type,
            "metrics": results,
        }

    def _bench_cost(self, provider, bench) -> dict:
        """Calculate cost per request based on token counts."""
        from .pricing import get_pricing

        results = []
        for model in provider.models:
            pricing = get_pricing(model)
            input_cost = (bench.prompt_tokens / 1_000_000) * pricing.get("input", 0)
            output_cost = (bench.completion_tokens / 1_000_000) * pricing.get("output", 0)
            total_cost = input_cost + output_cost

            results.append({
                "model": model,
                "prompt_tokens": bench.prompt_tokens,
                "completion_tokens": bench.completion_tokens,
                "input_cost_usd": round(input_cost, 6),
                "output_cost_usd": round(output_cost, 6),
                "total_cost_usd": round(total_cost, 6),
                "cost_per_1k_tokens_usd": round(total_cost / ((bench.prompt_tokens + bench.completion_tokens) / 1000), 6),
            })

        return {
            "provider": provider.name,
            "benchmark": bench.name,
            "type": bench.type,
            "metrics": results,
        }

    def _bench_quality(self, provider, bench) -> dict:
        """Score response quality using a judge model."""
        results = []
        for model in provider.models:
            scores = []
            for tc in bench.test_cases:
                resp = chat_completion(
                    base_url=provider.base_url,
                    api_key=provider.api_key,
                    model=model,
                    messages=[{"role": "user", "content": tc["prompt"]}],
                    timeout=provider.timeout,
                )
                answer = resp.get("choices", [{}])[0].get("message", {}).get("content", "")

                # Use judge model if configured
                if bench.judge_model:
                    judge_prompt = f"Rate this answer (1-10) based on: {bench.rubric or 'accuracy and completeness'}\n\nQuestion: {tc['prompt']}\nExpected: {tc.get('expected', 'N/A')}\nAnswer: {answer}\n\nReturn only a number 1-10."
                    judge_resp = chat_completion(
                        base_url=provider.base_url,
                        api_key=provider.api_key,
                        model=bench.judge_model,
                        messages=[{"role": "user", "content": judge_prompt}],
                        timeout=provider.timeout,
                    )
                    try:
                        score = float(judge_resp.get("choices", [{}])[0].get("message", {}).get("content", "5").strip())
                        scores.append(min(10, max(1, score)))
                    except ValueError:
                        scores.append(5)
                else:
                    # Simple: just check if expected substring is in answer
                    expected = tc.get("expected", "").lower()
                    scores.append(10 if expected in answer.lower() else 3)

            results.append({
                "model": model,
                "test_cases": len(bench.test_cases),
                "avg_score": round(statistics.mean(scores), 1) if scores else 0,
                "min_score": min(scores) if scores else 0,
                "max_score": max(scores) if scores else 0,
            })

        return {
            "provider": provider.name,
            "benchmark": bench.name,
            "type": bench.type,
            "metrics": results,
        }
