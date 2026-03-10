"""
Skills vs Sub-Agents Benchmark

Usage: uv run python -m src.benchmark [--runs N] [--model MODEL] [--tasks t1,t2,t3,t4]
"""

import asyncio
import json
import os
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

import typer
from rich.console import Console
from rich.panel import Panel

from src.harness.reporter import format_results
from src.harness.runner import run_parallel_subagents, run_skill_pattern, run_subagent_pattern
from src.charts.token_chart import generate_token_chart
from src.tasks.definitions import TASKS

console = Console()

T3_SUBTASKS = [
    {
        "task_prompt": "List all test files in {target_dir} and its parent directory's tests/ folder. Count total test functions (functions starting with test_).",
        "agent_prompt": "You are a test analysis agent. Find and count test functions. Be concise.",
    },
    {
        "task_prompt": "Find all external package imports (not relative imports) across all Python files in {target_dir}.",
        "agent_prompt": "You are a dependency analysis agent. Find external imports. Be concise.",
    },
    {
        "task_prompt": "Identify the data flow in {target_dir}: which functions call which other functions across modules.",
        "agent_prompt": "You are a code flow analysis agent. Trace function calls across modules. Be concise.",
    },
]

DEFAULT_MODEL = "claude-sonnet-4-20250514"
DEFAULT_TARGET = str(
    (Path(__file__).parent.parent / ".." / "mcp-vs-direct-benchmark" / "src").resolve()
)


def main(
    runs: int = typer.Option(2, help="Number of runs per task per pattern"),
    model: str = typer.Option(DEFAULT_MODEL, help="Claude model to use"),
    target_dir: str = typer.Option(DEFAULT_TARGET, help="Target codebase directory"),
    tasks: str = typer.Option("t1,t2,t3,t4", help="Comma-separated task IDs to run"),
):
    """Run the skills vs sub-agents benchmark."""
    if not os.environ.get("ANTHROPIC_API_KEY"):
        console.print("[bold red]ANTHROPIC_API_KEY not set.[/bold red]")
        raise typer.Exit(1)

    task_ids = [t.strip() for t in tasks.split(",")]
    asyncio.run(_run(runs, model, target_dir, task_ids))


def _avg_results(results_list: list[dict]) -> dict:
    """Average numeric fields across multiple runs."""
    if not results_list:
        return {}
    avg = {}
    for key in results_list[0]:
        values = [r[key] for r in results_list]
        if isinstance(values[0], (int, float)):
            avg[key] = sum(values) / len(values)
        else:
            avg[key] = values[0]  # keep first non-numeric value
    return avg


async def _run(runs: int, model: str, target_dir: str, task_ids: list[str]):
    target_dir = str(Path(target_dir).resolve())
    task_map = {t["id"]: t for t in TASKS}
    selected = [task_map[tid] for tid in task_ids if tid in task_map]

    console.print(f"[bold]Model:[/bold] {model}")
    console.print(f"[bold]Target:[/bold] {target_dir}")
    console.print(f"[bold]Tasks:[/bold] {', '.join(t['name'] for t in selected)}")
    console.print(f"[bold]Runs:[/bold] {runs}\n")

    all_results = {}

    for task in selected:
        console.print(f"\n[bold magenta]{'=' * 50}[/bold magenta]")
        console.print(f"[bold magenta]{task['name']} ({task['id']})[/bold magenta]")
        console.print(f"[dim]{task['description']}[/dim]")

        prompt = task["task_prompt"].format(target_dir=target_dir)

        # Run skill pattern
        console.print(f"\n  [blue]Running skill pattern ({runs} runs)...[/blue]")
        skill_runs = []
        for i in range(runs):
            result = await run_skill_pattern(prompt, task["skill_prompt"], model)
            skill_runs.append(result)
            console.print(f"    Run {i+1}: {result['total_time_s']}s, {result['total_input_tokens']} input tokens")

        # Run sub-agent pattern
        console.print(f"\n  [green]Running sub-agent pattern ({runs} runs)...[/green]")
        subagent_runs = []
        for i in range(runs):
            result = await run_subagent_pattern(prompt, task["agent_prompt"], model)
            subagent_runs.append(result)
            console.print(f"    Run {i+1}: {result['total_time_s']}s, {result['total_input_tokens']} input tokens")

        all_results[task["id"]] = {
            "skill": _avg_results(skill_runs),
            "subagent": _avg_results(subagent_runs),
        }

        # T3: also run parallel sub-agent variant
        if task["id"] == "t3":
            console.print(
                f"\n  [yellow]Running parallel sub-agent pattern ({runs} runs)...[/yellow]"
            )
            parallel_runs = []
            for i in range(runs):
                subtasks = [
                    {
                        "task_prompt": st["task_prompt"].format(target_dir=target_dir),
                        "agent_prompt": st["agent_prompt"],
                    }
                    for st in T3_SUBTASKS
                ]
                result = await run_parallel_subagents(subtasks, model)
                parallel_runs.append(result)
                console.print(
                    f"    Run {i+1}: {result['total_time_s']}s, "
                    f"{result['total_input_tokens']} input tokens"
                )
            all_results[task["id"]]["parallel_subagent"] = _avg_results(parallel_runs)

    # Format and display
    report = format_results(all_results)
    console.print(Panel(report, title="Results", border_style="green"))

    # Save results
    results_dir = Path("results")
    results_dir.mkdir(exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d-%H%M")

    report_path = results_dir / f"benchmark-{timestamp}.md"
    report_path.write_text(report)
    console.print(f"\nResults saved to [bold]{report_path}[/bold]")

    # Generate chart
    charts_dir = Path("charts")
    charts_dir.mkdir(exist_ok=True)
    chart_path = charts_dir / f"tokens-{timestamp}.png"
    generate_token_chart(all_results, str(chart_path))
    console.print(f"Chart saved to [bold]{chart_path}[/bold]")

    # Save raw traces
    trace_path = results_dir / f"traces-{timestamp}.json"
    trace_path.write_text(json.dumps(all_results, indent=2, default=str))
    console.print(f"Traces saved to [bold]{trace_path}[/bold]")
