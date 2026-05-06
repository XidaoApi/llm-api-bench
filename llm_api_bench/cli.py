"""CLI entry point for llm-api-bench."""

import argparse
import json
import sys
from pathlib import Path

from .config import load_config
from .runner import BenchmarkRunner
from .report import generate_report


def main():
    parser = argparse.ArgumentParser(
        prog="llm-api-bench",
        description="Benchmark LLM API providers on latency, throughput, cost, and quality.",
    )
    sub = parser.add_subparsers(dest="command")

    # run
    run_p = sub.add_parser("run", help="Run benchmarks from a config file")
    run_p.add_argument("--config", "-c", required=True, help="Path to bench.yaml")
    run_p.add_argument("--benchmark", "-b", help="Run only this benchmark")
    run_p.add_argument("--output", "-o", default="./results", help="Output directory")

    # report
    rpt_p = sub.add_parser("report", help="Generate a report from results")
    rpt_p.add_argument("--input", "-i", required=True, help="Results JSON file")
    rpt_p.add_argument("--format", "-f", choices=["html", "json", "markdown"], default="html")
    rpt_p.add_argument("--output", "-o", default="report.html")

    # discover
    disc_p = sub.add_parser("discover", help="List available models from a provider")
    disc_p.add_argument("--base-url", required=True)
    disc_p.add_argument("--api-key", default=None)

    # compare
    cmp_p = sub.add_parser("compare", help="Compare two result sets")
    cmp_p.add_argument("--a", required=True, help="First results file")
    cmp_p.add_argument("--b", required=True, help="Second results file")

    # ci-check
    ci_p = sub.add_parser("ci-check", help="Run benchmarks and fail if thresholds exceeded")
    ci_p.add_argument("--config", "-c", required=True)
    ci_p.add_argument("--max-latency-p99", type=float, help="Max P99 latency in ms")
    ci_p.add_argument("--max-cost-per-1k", type=float, help="Max cost per 1K tokens in USD")

    args = parser.parse_args()

    if args.command == "run":
        config = load_config(args.config)
        runner = BenchmarkRunner(config)
        results = runner.run(benchmark_name=args.benchmark)
        out = Path(args.output)
        out.mkdir(parents=True, exist_ok=True)
        (out / "results.json").write_text(json.dumps(results, indent=2, default=str))
        print(f"Results saved to {out / 'results.json'}")
        generate_report(results, format="json", output=str(out / "report.html"))

    elif args.command == "report":
        data = json.loads(Path(args.input).read_text())
        generate_report(data, format=args.format, output=args.output)
        print(f"Report saved to {args.output}")

    elif args.command == "discover":
        from .providers import discover_models
        models = discover_models(args.base_url, args.api_key)
        for m in models:
            print(f"  {m['id']:40}  {m.get('owned_by', 'unknown')}")

    elif args.command == "compare":
        a = json.loads(Path(args.a).read_text())
        b = json.loads(Path(args.b).read_text())
        _compare(a, b)

    elif args.command == "ci-check":
        config = load_config(args.config)
        runner = BenchmarkRunner(config)
        results = runner.run()
        _ci_check(results, args)

    else:
        parser.print_help()


def _compare(a, b):
    """Print a side-by-side comparison of two benchmark results."""
    from rich.table import Table
    from rich.console import Console

    console = Console()
    table = Table(title="Provider Comparison")
    table.add_column("Metric")
    table.add_column(a.get("provider", "A"), style="cyan")
    table.add_column(b.get("provider", "B"), style="green")

    for metric in ["ttft_ms", "latency_p50_ms", "latency_p99_ms", "tokens_per_sec", "cost_per_1k"]:
        a_val = a.get("metrics", {}).get(metric, "N/A")
        b_val = b.get("metrics", {}).get(metric, "N/A")
        table.add_row(metric, str(a_val), str(b_val))

    console.print(table)


def _ci_check(results, args):
    """Exit with code 1 if any metric exceeds threshold."""
    metrics = results.get("metrics", {})
    failed = False

    if args.max_latency_p99:
        p99 = metrics.get("latency_p99_ms", 0)
        if p99 > args.max_latency_p99:
            print(f"FAIL: P99 latency {p99}ms > {args.max_latency_p99}ms")
            failed = True

    if args.max_cost_per_1k:
        cost = metrics.get("cost_per_1k", 0)
        if cost > args.max_cost_per_1k:
            print(f"FAIL: Cost ${cost}/1K tokens > ${args.max_cost_per_1k}/1K")
            failed = True

    if failed:
        sys.exit(1)
    print("PASS: All metrics within thresholds")
