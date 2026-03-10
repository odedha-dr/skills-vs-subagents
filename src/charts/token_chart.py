"""Generate stacked bar charts comparing skill vs sub-agent token consumption."""

import matplotlib
matplotlib.use("Agg")  # non-interactive backend
import matplotlib.pyplot as plt
import numpy as np

from src.tasks.definitions import TASKS

TASK_NAMES = {t["id"]: t["name"] for t in TASKS}


def generate_token_chart(results: dict, output_path: str) -> None:
    """Generate a stacked bar chart showing token consumption.

    For each task, shows two bars:
    - Skill: single color (all tokens in parent context)
    - Sub-Agent: split into parent tokens (bottom) + child tokens (top)

    results: {task_id: {"skill": {...}, "subagent": {...}}}
    """
    task_ids = list(results.keys())
    task_labels = [TASK_NAMES.get(tid, tid) for tid in task_ids]
    n = len(task_ids)

    # Extract data
    skill_parent = []
    sub_parent = []
    sub_child = []

    for tid in task_ids:
        s = results[tid]["skill"]
        a = results[tid]["subagent"]
        skill_parent.append(s["parent_input_tokens"] + s["parent_output_tokens"])
        sub_parent.append(a["parent_input_tokens"] + a["parent_output_tokens"])
        sub_child.append(a["child_input_tokens"] + a["child_output_tokens"])

    x = np.arange(n)
    width = 0.35

    fig, ax = plt.subplots(figsize=(10, 6))

    # Skill bars (single color)
    bars1 = ax.bar(x - width / 2, skill_parent, width, label="Skill (parent context)",
                   color="#4A90D9", edgecolor="white")

    # Sub-agent bars (stacked)
    bars2 = ax.bar(x + width / 2, sub_parent, width, label="Sub-Agent (parent context)",
                   color="#7BC67E", edgecolor="white")
    bars3 = ax.bar(x + width / 2, sub_child, width, bottom=sub_parent,
                   label="Sub-Agent (child context)", color="#F5A623", edgecolor="white")

    ax.set_xlabel("Task")
    ax.set_ylabel("Total Tokens (Input + Output)")
    ax.set_title("Skills vs Sub-Agents: Token Consumption by Context")
    ax.set_xticks(x)
    ax.set_xticklabels(task_labels, rotation=15, ha="right")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)

    # Add value labels on bars
    for bar in bars1:
        height = bar.get_height()
        if height > 0:
            ax.text(bar.get_x() + bar.get_width() / 2., height + 20,
                    f"{int(height):,}", ha="center", va="bottom", fontsize=8)

    for i in range(n):
        total = sub_parent[i] + sub_child[i]
        if total > 0:
            ax.text(x[i] + width / 2, total + 20,
                    f"{int(total):,}", ha="center", va="bottom", fontsize=8)

    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close()
