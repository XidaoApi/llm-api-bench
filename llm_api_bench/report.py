"""Report generation — HTML, JSON, Markdown."""

import json
from pathlib import Path


def generate_report(results: dict, format: str = "html", output: str = "report.html"):
    """Generate a benchmark report."""
    if format == "html":
        _generate_html(results, output)
    elif format == "json":
        Path(output).write_text(json.dumps(results, indent=2, default=str))
    elif format == "markdown":
        _generate_markdown(results, output)


def _generate_html(results: dict, output: str):
    """Generate an HTML report with inline CSS."""
    html = """<!DOCTYPE html>
<html><head>
<meta charset="utf-8">
<title>LLM API Benchmark Report</title>
<style>
  body { font-family: system-ui; max-width: 1200px; margin: 40px auto; padding: 0 20px; background: #0d1117; color: #c9d1d9; }
  h1 { color: #58a6ff; }
  h2 { color: #79c0ff; margin-top: 40px; }
  table { border-collapse: collapse; width: 100%; margin: 16px 0; }
  th, td { border: 1px solid #30363d; padding: 8px 12px; text-align: left; }
  th { background: #161b22; color: #58a6ff; }
  tr:nth-child(even) { background: #161b22; }
  .metric { color: #7ee787; font-weight: bold; }
  .warn { color: #d29922; }
  .fail { color: #f85149; }
  .timestamp { color: #8b949e; font-size: 0.9em; }
</style>
</head><body>
<h1>LLM API Benchmark Report</h1>
<p class="timestamp">Generated from benchmark run</p>
"""

    for result in results.get("results", []):
        html += f"<h2>{result['provider']} — {result['benchmark']} ({result['type']})</h2>\n"
        metrics = result.get("metrics", [])
        if not metrics:
            html += "<p>No data</p>"
            continue

        # Table header from first metric dict keys
        keys = list(metrics[0].keys())
        html += "<table><tr>" + "".join(f"<th>{k}</th>" for k in keys) + "</tr>\n"
        for m in metrics:
            html += "<tr>" + "".join(f"<td>{m.get(k, '')}</td>" for k in keys) + "</tr>\n"
        html += "</table>\n"

    html += "</body></html>"
    Path(output).write_text(html)


def _generate_markdown(results: dict, output: str):
    """Generate a Markdown report."""
    md = "# LLM API Benchmark Report\n\n"
    for result in results.get("results", []):
        md += f"## {result['provider']} — {result['benchmark']}\n\n"
        metrics = result.get("metrics", [])
        if not metrics:
            md += "No data.\n\n"
            continue

        keys = list(metrics[0].keys())
        md += "| " + " | ".join(keys) + " |\n"
        md += "| " + " | ".join(["---"] * len(keys)) + " |\n"
        for m in metrics:
            md += "| " + " | ".join(str(m.get(k, "")) for k in keys) + " |\n"
        md += "\n"

    Path(output).write_text(md)
