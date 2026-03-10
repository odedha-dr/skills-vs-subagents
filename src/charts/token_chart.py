"""Generate stacked bar charts comparing skill vs sub-agent token consumption."""

import matplotlib
matplotlib.use("Agg")  # non-interactive backend
import matplotlib.pyplot as plt
import numpy as np

from src.tasks.definitions import TASKS

TASK_NAMES = {t["id"]: t["name"] for t in TASKS}


def generate_token_chart(results: dict, output_path: str) -> None:
    """Generate a stacked bar chart showing token consumption.

    For each task, shows two or three bars:
    - Skill: single color (all tokens in parent context)
    - Sub-Agent: split into parent tokens (bottom) + child tokens (top)
    - Parallel Sub-Agent (if present): split into parent + child tokens

    results: {task_id: {"skill": {...}, "subagent": {...}, "parallel_subagent"?: {...}}}
    """
    task_ids = list(results.keys())
    task_labels = [TASK_NAMES.get(tid, tid) for tid in task_ids]
    n = len(task_ids)

    has_parallel = any("parallel_subagent" in results[tid] for tid in task_ids)

    # Extract data
    skill_parent = []
    sub_parent = []
    sub_child = []
    par_parent = []
    par_child = []

    for tid in task_ids:
        s = results[tid]["skill"]
        a = results[tid]["subagent"]
        skill_parent.append(s["parent_input_tokens"] + s["parent_output_tokens"])
        sub_parent.append(a["parent_input_tokens"] + a["parent_output_tokens"])
        sub_child.append(a["child_input_tokens"] + a["child_output_tokens"])
        if "parallel_subagent" in results[tid]:
            p = results[tid]["parallel_subagent"]
            par_parent.append(p["parent_input_tokens"] + p["parent_output_tokens"])
            par_child.append(p["child_input_tokens"] + p["child_output_tokens"])
        else:
            par_parent.append(0)
            par_child.append(0)

    x = np.arange(n)

    if has_parallel:
        width = 0.25
        offsets = [-width, 0, width]
    else:
        width = 0.35
        offsets = [-width / 2, width / 2]

    fig, ax = plt.subplots(figsize=(10, 6))

    # Skill bars (single color)
    bars1 = ax.bar(
        x + offsets[0], skill_parent, width,
        label="Skill (parent context)", color="#4A90D9", edgecolor="white",
    )

    # Sub-agent bars (stacked)
    ax.bar(
        x + offsets[1], sub_parent, width,
        label="Sub-Agent (parent context)", color="#7BC67E", edgecolor="white",
    )
    ax.bar(
        x + offsets[1], sub_child, width, bottom=sub_parent,
        label="Sub-Agent (child context)", color="#F5A623", edgecolor="white",
    )

    if has_parallel:
        ax.bar(
            x + offsets[2], par_parent, width,
            label="Parallel Sub-Agent (parent)", color="#9B59B6", edgecolor="white",
        )
        ax.bar(
            x + offsets[2], par_child, width, bottom=par_parent,
            label="Parallel Sub-Agent (child)", color="#E74C3C", edgecolor="white",
        )

    ax.set_xlabel("Task")
    ax.set_ylabel("Total Tokens (Input + Output)")
    ax.set_title("Skills vs Sub-Agents: Token Consumption by Context")
    ax.set_xticks(x)
    ax.set_xticklabels(task_labels, rotation=15, ha="right")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)

    # Add value labels on skill bars
    for bar in bars1:
        height = bar.get_height()
        if height > 0:
            ax.text(
                bar.get_x() + bar.get_width() / 2.0, height + 20,
                f"{int(height):,}", ha="center", va="bottom", fontsize=8,
            )

    # Add value labels on sub-agent bars
    for i in range(n):
        total = sub_parent[i] + sub_child[i]
        if total > 0:
            ax.text(
                x[i] + offsets[1], total + 20,
                f"{int(total):,}", ha="center", va="bottom", fontsize=8,
            )

    # Add value labels on parallel bars
    if has_parallel:
        for i in range(n):
            total = par_parent[i] + par_child[i]
            if total > 0:
                ax.text(
                    x[i] + offsets[2], total + 20,
                    f"{int(total):,}", ha="center", va="bottom", fontsize=8,
                )

    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close()
