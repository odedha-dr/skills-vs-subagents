"""Format benchmark results as markdown tables."""

from datetime import datetime

from src.tasks.definitions import TASKS

TASK_NAMES = {t["id"]: t["name"] for t in TASKS}

METRICS = [
    ("Parent input tokens", "parent_input_tokens"),
    ("Parent output tokens", "parent_output_tokens"),
    ("Child input tokens", "child_input_tokens"),
    ("Child output tokens", "child_output_tokens"),
    ("Total input tokens", "total_input_tokens"),
    ("Total output tokens", "total_output_tokens"),
    ("Total time", "total_time_s", "s"),
    ("API turns", "api_turns"),
    ("Tool calls", "total_tool_calls"),
]


def format_results(results: dict) -> str:
    """Format results as markdown.

    results: {task_id: {"skill": {...}, "subagent": {...}}}
    """
    lines = [f"# Benchmark Results — {datetime.now().strftime('%Y-%m-%d %H:%M')}"]
    lines.append("")

    for task_id, patterns in results.items():
        task_name = TASK_NAMES.get(task_id, task_id)
        lines.append(f"## {task_name} ({task_id})")
        lines.append("")

        has_parallel = "parallel_subagent" in patterns
        skill = patterns.get("skill", {})
        subagent = patterns.get("subagent", {})
        parallel = patterns.get("parallel_subagent", {})

        if has_parallel:
            lines.append("| Metric | Skill | Sub-Agent | Parallel Sub-Agent |")
            lines.append("|--------|-------|-----------|-------------------|")
        else:
            lines.append("| Metric | Skill | Sub-Agent |")
            lines.append("|--------|-------|-----------|")

        for metric_tuple in METRICS:
            label = metric_tuple[0]
            key = metric_tuple[1]
            suffix = f" {metric_tuple[2]}" if len(metric_tuple) > 2 else ""

            skill_val = skill.get(key, 0)
            subagent_val = subagent.get(key, 0)
            if has_parallel:
                parallel_val = parallel.get(key, 0)
                lines.append(
                    f"| {label} | {skill_val:,.1f}{suffix} | {subagent_val:,.1f}{suffix} "
                    f"| {parallel_val:,.1f}{suffix} |"
                )
            else:
                lines.append(
                    f"| {label} | {skill_val:,.1f}{suffix} | {subagent_val:,.1f}{suffix} |"
                )

        lines.append("")

    # Summary table
    any_parallel = any("parallel_subagent" in p for p in results.values())
    lines.append("## Summary — Total Tokens (Input + Output)")
    lines.append("")
    if any_parallel:
        lines.append("| Task | Skill | Sub-Agent | Parallel Sub-Agent | Delta (Sub vs Skill) |")
        lines.append("|------|-------|-----------|-------------------|---------------------|")
    else:
        lines.append("| Task | Skill | Sub-Agent | Delta |")
        lines.append("|------|-------|-----------|-------|")

    for task_id, patterns in results.items():
        task_name = TASK_NAMES.get(task_id, task_id)
        skill_total = (
            patterns["skill"]["total_input_tokens"] + patterns["skill"]["total_output_tokens"]
        )
        sub_total = (
            patterns["subagent"]["total_input_tokens"] + patterns["subagent"]["total_output_tokens"]
        )
        delta = sub_total - skill_total
        sign = "+" if delta > 0 else ""
        if any_parallel:
            if "parallel_subagent" in patterns:
                par = patterns["parallel_subagent"]
                par_total = par["total_input_tokens"] + par["total_output_tokens"]
                lines.append(
                    f"| {task_name} | {skill_total:,} | {sub_total:,} "
                    f"| {par_total:,} | {sign}{delta:,} |"
                )
            else:
                lines.append(
                    f"| {task_name} | {skill_total:,} | {sub_total:,} "
                    f"| — | {sign}{delta:,} |"
                )
        else:
            lines.append(
                f"| {task_name} | {skill_total:,} | {sub_total:,} | {sign}{delta:,} |"
            )

    return "\n".join(lines)
