# Skills vs Sub-Agents Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Benchmark skill pattern vs sub-agent pattern across 4 tasks, measuring token overhead, latency, context isolation, and composability.

**Architecture:** Python async benchmark harness using Anthropic API. Simulates skill pattern (single conversation with injected instructions) vs sub-agent pattern (parent spawns child API calls, receives summaries). Targets the `mcp-vs-direct-benchmark` codebase as the test corpus. Generates stacked bar charts with matplotlib.

**Tech Stack:** Python 3.12, Anthropic SDK, matplotlib, rich, typer, pytest, uv

---

### Task 1: Project Scaffolding

**Files:**
- Create: `pyproject.toml`
- Create: `src/__init__.py`
- Create: `src/__main__.py`
- Create: `.env.example`
- Create: `tests/__init__.py`

**Step 1: Create pyproject.toml**

```toml
[project]
name = "skills-vs-subagents"
version = "0.1.0"
description = "Benchmark: Skills vs Sub-Agents pattern analysis for AI coding assistants"
requires-python = ">=3.12"
dependencies = [
    "anthropic>=0.50.0",
    "rich>=13.0.0",
    "typer>=0.15.0",
    "python-dotenv>=1.0.0",
    "matplotlib>=3.9.0",
]

[dependency-groups]
dev = [
    "pytest>=8.0.0",
    "pytest-asyncio>=0.24.0",
    "ruff>=0.8.0",
]

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]

[tool.ruff]
target-version = "py312"
line-length = 100
```

**Step 2: Create .env.example**

```
ANTHROPIC_API_KEY=your-key-here
```

**Step 3: Create src/__init__.py and src/__main__.py**

```python
# src/__main__.py
from src.benchmark import main

if __name__ == "__main__":
    main()
```

**Step 4: Create tests/__init__.py (empty)**

**Step 5: Install dependencies**

Run: `cd projects/personal/skills-vs-subagents && uv sync --group dev`
Expected: Dependencies installed successfully

**Step 6: Commit**

```bash
git add pyproject.toml src/__init__.py src/__main__.py .env.example tests/__init__.py
git commit -m "chore: scaffold skills-vs-subagents project"
```

---

### Task 2: Tool Definitions (File Operations)

The benchmark needs tools to operate on the target codebase. We provide 3 tools: `list_directory`, `read_file`, `grep_codebase`. These are the same tools the model uses whether invoked via skill or sub-agent — the difference is how the conversation is structured.

**Files:**
- Create: `src/tools.py`
- Create: `tests/test_tools.py`

**Step 1: Write failing tests for tools**

```python
# tests/test_tools.py
import os
import pytest
from src.tools import list_directory, read_file, grep_codebase, TOOL_DEFINITIONS

TARGET_DIR = os.path.join(
    os.path.dirname(__file__), "..", "..", "mcp-vs-direct-benchmark", "src"
)


def test_tool_definitions_has_three_tools():
    assert len(TOOL_DEFINITIONS) == 3
    names = {t["name"] for t in TOOL_DEFINITIONS}
    assert names == {"list_directory", "read_file", "grep_codebase"}


@pytest.mark.asyncio
async def test_list_directory():
    result = await list_directory(TARGET_DIR)
    assert "benchmark.py" in result
    assert "__init__.py" in result


@pytest.mark.asyncio
async def test_read_file():
    path = os.path.join(TARGET_DIR, "benchmark.py")
    result = await read_file(path)
    assert "MCP vs Direct" in result


@pytest.mark.asyncio
async def test_grep_codebase():
    result = await grep_codebase(TARGET_DIR, "run_benchmark")
    assert "runner.py" in result or "benchmark.py" in result


@pytest.mark.asyncio
async def test_read_file_not_found():
    result = await read_file("/nonexistent/file.py")
    assert "Error" in result or "error" in result
```

**Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_tools.py -v`
Expected: FAIL — `src.tools` not found

**Step 3: Implement tools**

```python
# src/tools.py
"""File operation tools for the benchmark.

These tools are used by both the skill and sub-agent patterns.
The tools themselves are identical — what differs is the conversation structure.
"""

import os
import asyncio


TOOL_DEFINITIONS = [
    {
        "name": "list_directory",
        "description": "List files and directories at the given path. Returns one entry per line.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Directory path to list"},
            },
            "required": ["path"],
        },
    },
    {
        "name": "read_file",
        "description": "Read the contents of a file. Returns the full file content as text.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "File path to read"},
            },
            "required": ["path"],
        },
    },
    {
        "name": "grep_codebase",
        "description": "Search for a pattern in files under a directory. Returns matching file paths and lines.",
        "input_schema": {
            "type": "object",
            "properties": {
                "directory": {"type": "string", "description": "Directory to search in"},
                "pattern": {"type": "string", "description": "Text pattern to search for"},
            },
            "required": ["directory", "pattern"],
        },
    },
]


async def list_directory(path: str) -> str:
    try:
        entries = os.listdir(path)
        return "\n".join(sorted(entries))
    except Exception as e:
        return f"Error: {e}"


async def read_file(path: str) -> str:
    try:
        with open(path) as f:
            return f.read()
    except Exception as e:
        return f"Error: {e}"


async def grep_codebase(directory: str, pattern: str) -> str:
    try:
        proc = await asyncio.create_subprocess_exec(
            "grep", "-rn", pattern, directory,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, _ = await proc.communicate()
        result = stdout.decode().strip()
        return result if result else f"No matches for '{pattern}'"
    except Exception as e:
        return f"Error: {e}"


async def execute_tool(name: str, params: dict) -> str:
    """Dispatch a tool call by name."""
    if name == "list_directory":
        return await list_directory(params["path"])
    elif name == "read_file":
        return await read_file(params["path"])
    elif name == "grep_codebase":
        return await grep_codebase(params["directory"], params["pattern"])
    else:
        return f"Error: Unknown tool '{name}'"
```

**Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_tools.py -v`
Expected: All 5 tests PASS

**Step 5: Commit**

```bash
git add src/tools.py tests/test_tools.py
git commit -m "feat: add file operation tools for benchmark"
```

---

### Task 3: Core Runner — Skill Pattern

The skill pattern runs the model in a single conversation. The "skill prompt" (task instructions) is injected into the system message alongside the user's request.

**Files:**
- Create: `src/harness/__init__.py`
- Create: `src/harness/runner.py`
- Create: `tests/test_runner.py`

**Step 1: Write failing test for skill runner**

```python
# tests/test_runner.py
import os
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from src.harness.runner import run_skill_pattern, run_subagent_pattern


@pytest.fixture
def target_dir():
    return os.path.join(
        os.path.dirname(__file__), "..", "..", "mcp-vs-direct-benchmark", "src"
    )


class TestRunSkillPattern:
    async def test_returns_expected_keys(self, target_dir):
        """Smoke test: run_skill_pattern returns a result dict with expected keys."""
        # This is an integration test — requires ANTHROPIC_API_KEY
        # Skip if no key available
        if not os.environ.get("ANTHROPIC_API_KEY"):
            pytest.skip("ANTHROPIC_API_KEY not set")

        result = await run_skill_pattern(
            task_prompt=f"List the files in {target_dir} and tell me how many Python files there are.",
            skill_prompt="You are a code analysis assistant. Be concise.",
            model="claude-sonnet-4-20250514",
        )
        assert "parent_input_tokens" in result
        assert "parent_output_tokens" in result
        assert "total_time_s" in result
        assert "api_turns" in result
        assert "tool_calls" in result
        assert result["child_input_tokens"] == 0  # skill has no child context
        assert result["child_output_tokens"] == 0
```

**Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_runner.py::TestRunSkillPattern -v`
Expected: FAIL — module not found

**Step 3: Implement skill runner**

```python
# src/harness/runner.py
"""Benchmark runners for skill and sub-agent patterns.

Skill pattern: Single conversation with injected skill prompt in system message.
Sub-agent pattern: Parent conversation spawns child API calls, receives summaries.
"""

import time
import anthropic

from src.tools import TOOL_DEFINITIONS, execute_tool


async def _run_agent_loop(
    client: anthropic.AsyncAnthropic,
    model: str,
    system: str,
    messages: list[dict],
    tools: list[dict],
    max_turns: int = 20,
) -> dict:
    """Run an agentic loop and return metrics."""
    total_input = 0
    total_output = 0
    tool_calls_log = []
    api_turns = 0
    final_text = ""
    start_time = time.perf_counter()

    while api_turns < max_turns:
        response = await client.messages.create(
            model=model,
            max_tokens=2048,
            system=system,
            tools=tools,
            messages=messages,
        )
        api_turns += 1
        total_input += response.usage.input_tokens
        total_output += response.usage.output_tokens

        if response.stop_reason != "tool_use":
            for block in response.content:
                if hasattr(block, "text"):
                    final_text += block.text
            break

        tool_results = []
        for block in response.content:
            if block.type == "tool_use":
                call_start = time.perf_counter()
                result = await execute_tool(block.name, block.input)
                call_latency = (time.perf_counter() - call_start) * 1000

                tool_calls_log.append({
                    "tool": block.name,
                    "input": block.input,
                    "result_preview": result[:200],
                    "latency_ms": round(call_latency, 1),
                })

                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": result,
                })

        messages.append({"role": "assistant", "content": response.content})
        messages.append({"role": "user", "content": tool_results})

    total_time = time.perf_counter() - start_time

    return {
        "input_tokens": total_input,
        "output_tokens": total_output,
        "total_time_s": round(total_time, 2),
        "api_turns": api_turns,
        "tool_calls": tool_calls_log,
        "total_tool_calls": len(tool_calls_log),
        "final_text": final_text,
    }


async def run_skill_pattern(
    task_prompt: str,
    skill_prompt: str,
    model: str = "claude-sonnet-4-20250514",
) -> dict:
    """Run a task using the skill pattern (single conversation, injected prompt).

    The skill_prompt is injected into the system message.
    All work happens in one conversation context.
    """
    client = anthropic.AsyncAnthropic()

    system = f"{skill_prompt}\n\nYou have access to file tools. Complete the task thoroughly."
    messages = [{"role": "user", "content": task_prompt}]

    result = await _run_agent_loop(client, model, system, messages, TOOL_DEFINITIONS)

    return {
        "pattern": "skill",
        "parent_input_tokens": result["input_tokens"],
        "parent_output_tokens": result["output_tokens"],
        "child_input_tokens": 0,
        "child_output_tokens": 0,
        "total_input_tokens": result["input_tokens"],
        "total_output_tokens": result["output_tokens"],
        "total_time_s": result["total_time_s"],
        "api_turns": result["api_turns"],
        "tool_calls": result["tool_calls"],
        "total_tool_calls": result["total_tool_calls"],
        "final_text": result["final_text"],
    }
```

**Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_runner.py::TestRunSkillPattern -v`
Expected: PASS (or skip if no API key)

**Step 5: Commit**

```bash
git add src/harness/__init__.py src/harness/runner.py tests/test_runner.py
git commit -m "feat: add skill pattern runner with agentic loop"
```

---

### Task 4: Core Runner — Sub-Agent Pattern

The sub-agent pattern has a parent conversation that delegates work to child conversations. The parent receives only the summary from each child.

**Files:**
- Modify: `src/harness/runner.py`
- Modify: `tests/test_runner.py`

**Step 1: Add failing test for sub-agent runner**

Add to `tests/test_runner.py`:

```python
class TestRunSubagentPattern:
    async def test_returns_expected_keys(self, target_dir):
        if not os.environ.get("ANTHROPIC_API_KEY"):
            pytest.skip("ANTHROPIC_API_KEY not set")

        result = await run_subagent_pattern(
            task_prompt=f"List the files in {target_dir} and tell me how many Python files there are.",
            agent_prompt="You are a code analysis assistant. Be concise.",
            model="claude-sonnet-4-20250514",
        )
        assert "parent_input_tokens" in result
        assert "parent_output_tokens" in result
        assert "child_input_tokens" in result
        assert "child_output_tokens" in result
        assert result["child_input_tokens"] > 0  # sub-agent has its own context
        assert result["total_input_tokens"] == result["parent_input_tokens"] + result["child_input_tokens"]
```

**Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_runner.py::TestRunSubagentPattern -v`
Expected: FAIL — `run_subagent_pattern` not found

**Step 3: Implement sub-agent runner**

Add to `src/harness/runner.py`:

```python
async def run_subagent_pattern(
    task_prompt: str,
    agent_prompt: str,
    model: str = "claude-sonnet-4-20250514",
) -> dict:
    """Run a task using the sub-agent pattern (parent spawns child conversation).

    1. Parent receives the task and decides to delegate to a sub-agent.
    2. Sub-agent runs in its own conversation with tools, completes the work.
    3. Sub-agent's final text is returned to parent as a summary.
    4. Parent formulates the final response using only the summary.
    """
    client = anthropic.AsyncAnthropic()
    start_time = time.perf_counter()

    # Step 1: Child agent does the actual work
    child_system = f"{agent_prompt}\n\nYou have access to file tools. Complete the task thoroughly. Be concise in your final response — it will be passed to another agent as a summary."
    child_messages = [{"role": "user", "content": task_prompt}]

    child_result = await _run_agent_loop(
        client, model, child_system, child_messages, TOOL_DEFINITIONS
    )

    # Step 2: Parent receives only the summary (simulates context isolation)
    parent_system = "You are a senior developer. You delegated a task to a sub-agent. Review its summary and provide your final response."
    parent_messages = [
        {"role": "user", "content": f"I asked a sub-agent to do the following:\n\n{task_prompt}\n\nThe sub-agent returned:\n\n{child_result['final_text']}\n\nProvide your final response based on this summary."},
    ]

    parent_response = await client.messages.create(
        model=model,
        max_tokens=1024,
        system=parent_system,
        messages=parent_messages,
    )

    parent_input = parent_response.usage.input_tokens
    parent_output = parent_response.usage.output_tokens
    parent_text = ""
    for block in parent_response.content:
        if hasattr(block, "text"):
            parent_text += block.text

    total_time = time.perf_counter() - start_time

    return {
        "pattern": "subagent",
        "parent_input_tokens": parent_input,
        "parent_output_tokens": parent_output,
        "child_input_tokens": child_result["input_tokens"],
        "child_output_tokens": child_result["output_tokens"],
        "total_input_tokens": parent_input + child_result["input_tokens"],
        "total_output_tokens": parent_output + child_result["output_tokens"],
        "total_time_s": round(total_time, 2),
        "api_turns": 1 + child_result["api_turns"],  # parent turn + child turns
        "tool_calls": child_result["tool_calls"],
        "total_tool_calls": child_result["total_tool_calls"],
        "final_text": parent_text,
        "child_summary": child_result["final_text"],
    }
```

**Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_runner.py -v`
Expected: All tests PASS

**Step 5: Commit**

```bash
git add src/harness/runner.py tests/test_runner.py
git commit -m "feat: add sub-agent pattern runner with parent-child context isolation"
```

---

### Task 5: Task Definitions (T1-T4)

Define the 4 benchmark tasks with their prompts and skill/agent instructions.

**Files:**
- Create: `src/tasks/__init__.py`
- Create: `src/tasks/definitions.py`
- Create: `tests/test_tasks.py`

**Step 1: Write failing test**

```python
# tests/test_tasks.py
from src.tasks.definitions import TASKS


def test_four_tasks_defined():
    assert len(TASKS) == 4


def test_each_task_has_required_fields():
    for task in TASKS:
        assert "id" in task
        assert "name" in task
        assert "task_prompt" in task  # what to do (uses {target_dir} placeholder)
        assert "skill_prompt" in task  # injected context for skill pattern
        assert "agent_prompt" in task  # instructions for sub-agent
        assert "description" in task


def test_task_ids_are_sequential():
    ids = [t["id"] for t in TASKS]
    assert ids == ["t1", "t2", "t3", "t4"]
```

**Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_tasks.py -v`
Expected: FAIL

**Step 3: Implement task definitions**

```python
# src/tasks/definitions.py
"""Benchmark task definitions.

Each task is run using both the skill pattern and sub-agent pattern.
{target_dir} is replaced at runtime with the path to the target codebase.
"""

TASKS = [
    {
        "id": "t1",
        "name": "Single Lookup",
        "description": "Find a specific function and return its signature. Tests baseline overhead.",
        "task_prompt": (
            "Find the function `run_benchmark` in the codebase at {target_dir}. "
            "Return its full signature (function name, parameters, return type) "
            "and which file it's defined in."
        ),
        "skill_prompt": (
            "You are a code search assistant. Find the requested function definition. "
            "Be precise and concise — return only the signature and file path."
        ),
        "agent_prompt": (
            "You are a code search agent. Find the requested function definition. "
            "Be precise and concise — your response will be passed to another agent as a summary."
        ),
    },
    {
        "id": "t2",
        "name": "Multi-File Analysis",
        "description": "Analyze multiple files and produce a structured summary. Tests context accumulation.",
        "task_prompt": (
            "Analyze the Python codebase at {target_dir}. For each .py file, identify: "
            "(1) the module's purpose (one line), "
            "(2) key functions/classes defined, "
            "(3) external dependencies imported. "
            "Return a structured summary."
        ),
        "skill_prompt": (
            "You are a codebase analysis assistant. Read each file systematically "
            "and build a comprehensive summary. Use the tools to read files one by one."
        ),
        "agent_prompt": (
            "You are a codebase analysis agent. Read each file systematically "
            "and build a comprehensive summary. Be thorough but concise — "
            "your response will be passed to another agent."
        ),
    },
    {
        "id": "t3",
        "name": "Parallel Analysis",
        "description": "Run 3 independent analyses. Tests parallelism potential.",
        "task_prompt": (
            "Perform these 3 independent analyses on the codebase at {target_dir}:\n"
            "1. List all test files and count total test functions (functions starting with test_)\n"
            "2. Find all external package imports (not relative imports) across all files\n"
            "3. Identify the data flow: which functions call which other functions across modules\n"
            "Return all three results."
        ),
        "skill_prompt": (
            "You are a code analysis assistant. Perform all three analyses requested. "
            "Work through them systematically using the available tools."
        ),
        "agent_prompt": (
            "You are a code analysis agent. Perform all three analyses requested. "
            "Be thorough but concise — your response will be passed to another agent."
        ),
    },
    {
        "id": "t4",
        "name": "Composed Workflow",
        "description": "Chain research → analysis → recommendation. Tests composability.",
        "task_prompt": (
            "For the codebase at {target_dir}:\n"
            "Step 1 — Research: Read the project structure and understand what it does.\n"
            "Step 2 — Analyze: Identify the main architectural pattern (how tools, harness, and benchmark relate).\n"
            "Step 3 — Recommend: Suggest one concrete improvement to the codebase with rationale.\n"
            "Return all three steps clearly labeled."
        ),
        "skill_prompt": (
            "You are a senior code reviewer. Follow the three steps in order: "
            "research the codebase, analyze its architecture, then recommend improvements. "
            "Use the tools to read files as needed."
        ),
        "agent_prompt": (
            "You are a senior code reviewer agent. Follow the three steps in order: "
            "research, analyze, recommend. Be thorough but concise — "
            "your response will be passed to another agent."
        ),
    },
]
```

**Step 4: Run tests**

Run: `uv run pytest tests/test_tasks.py -v`
Expected: All PASS

**Step 5: Commit**

```bash
git add src/tasks/__init__.py src/tasks/definitions.py tests/test_tasks.py
git commit -m "feat: define 4 benchmark tasks with skill and agent prompts"
```

---

### Task 6: Reporter — Results Formatting

**Files:**
- Create: `src/harness/reporter.py`
- Create: `tests/test_reporter.py`

**Step 1: Write failing test**

```python
# tests/test_reporter.py
from src.harness.reporter import format_results


def _make_result(pattern, parent_in=100, parent_out=50, child_in=0, child_out=0):
    return {
        "pattern": pattern,
        "parent_input_tokens": parent_in,
        "parent_output_tokens": parent_out,
        "child_input_tokens": child_in,
        "child_output_tokens": child_out,
        "total_input_tokens": parent_in + child_in,
        "total_output_tokens": parent_out + child_out,
        "total_time_s": 5.0,
        "api_turns": 3,
        "total_tool_calls": 2,
    }


def test_format_results_returns_markdown():
    results = {
        "t1": {
            "skill": _make_result("skill", 500, 100),
            "subagent": _make_result("subagent", 200, 80, 400, 90),
        },
    }
    output = format_results(results)
    assert "# Benchmark Results" in output
    assert "Single Lookup" in output or "t1" in output
    assert "Skill" in output
    assert "Sub-Agent" in output


def test_format_results_multiple_tasks():
    results = {}
    for tid in ["t1", "t2", "t3", "t4"]:
        results[tid] = {
            "skill": _make_result("skill", 500, 100),
            "subagent": _make_result("subagent", 200, 80, 400, 90),
        }
    output = format_results(results)
    assert output.count("|") > 10  # has tables
```

**Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_reporter.py -v`
Expected: FAIL

**Step 3: Implement reporter**

```python
# src/harness/reporter.py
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
        lines.append("| Metric | Skill | Sub-Agent |")
        lines.append("|--------|-------|-----------|")

        skill = patterns.get("skill", {})
        subagent = patterns.get("subagent", {})

        for metric_tuple in METRICS:
            label = metric_tuple[0]
            key = metric_tuple[1]
            suffix = f" {metric_tuple[2]}" if len(metric_tuple) > 2 else ""

            skill_val = skill.get(key, 0)
            subagent_val = subagent.get(key, 0)
            lines.append(f"| {label} | {skill_val:,.1f}{suffix} | {subagent_val:,.1f}{suffix} |")

        lines.append("")

    # Summary table
    lines.append("## Summary — Total Tokens (Input + Output)")
    lines.append("")
    lines.append("| Task | Skill | Sub-Agent | Delta |")
    lines.append("|------|-------|-----------|-------|")

    for task_id, patterns in results.items():
        task_name = TASK_NAMES.get(task_id, task_id)
        skill_total = patterns["skill"]["total_input_tokens"] + patterns["skill"]["total_output_tokens"]
        sub_total = patterns["subagent"]["total_input_tokens"] + patterns["subagent"]["total_output_tokens"]
        delta = sub_total - skill_total
        sign = "+" if delta > 0 else ""
        lines.append(f"| {task_name} | {skill_total:,} | {sub_total:,} | {sign}{delta:,} |")

    return "\n".join(lines)
```

**Step 4: Run tests**

Run: `uv run pytest tests/test_reporter.py -v`
Expected: All PASS

**Step 5: Commit**

```bash
git add src/harness/reporter.py tests/test_reporter.py
git commit -m "feat: add results reporter with markdown table formatting"
```

---

### Task 7: Chart Generation

**Files:**
- Create: `src/charts/__init__.py`
- Create: `src/charts/token_chart.py`
- Create: `tests/test_charts.py`

**Step 1: Write failing test**

```python
# tests/test_charts.py
import os
import tempfile
from src.charts.token_chart import generate_token_chart


def _make_result(pattern, parent_in=100, parent_out=50, child_in=0, child_out=0):
    return {
        "pattern": pattern,
        "parent_input_tokens": parent_in,
        "parent_output_tokens": parent_out,
        "child_input_tokens": child_in,
        "child_output_tokens": child_out,
        "total_input_tokens": parent_in + child_in,
        "total_output_tokens": parent_out + child_out,
        "total_time_s": 5.0,
        "api_turns": 3,
        "total_tool_calls": 2,
    }


def test_generate_chart_creates_png():
    results = {
        "t1": {
            "skill": _make_result("skill", 500, 100),
            "subagent": _make_result("subagent", 200, 80, 400, 90),
        },
        "t2": {
            "skill": _make_result("skill", 2000, 400),
            "subagent": _make_result("subagent", 300, 100, 1800, 350),
        },
    }
    with tempfile.TemporaryDirectory() as tmpdir:
        path = os.path.join(tmpdir, "chart.png")
        generate_token_chart(results, path)
        assert os.path.exists(path)
        assert os.path.getsize(path) > 1000  # not empty
```

**Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_charts.py -v`
Expected: FAIL

**Step 3: Implement chart generation**

```python
# src/charts/token_chart.py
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
```

**Step 4: Run tests**

Run: `uv run pytest tests/test_charts.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add src/charts/__init__.py src/charts/token_chart.py tests/test_charts.py
git commit -m "feat: add stacked bar chart for token consumption comparison"
```

---

### Task 8: Main Benchmark Entry Point

**Files:**
- Create: `src/benchmark.py`
- Modify: `src/__main__.py`

**Step 1: Implement benchmark.py**

```python
# src/benchmark.py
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
from src.harness.runner import run_skill_pattern, run_subagent_pattern
from src.charts.token_chart import generate_token_chart
from src.tasks.definitions import TASKS

console = Console()

DEFAULT_MODEL = "claude-sonnet-4-20250514"
DEFAULT_TARGET = os.path.join(
    os.path.dirname(__file__), "..", "..", "mcp-vs-direct-benchmark", "src"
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
```

**Step 2: Run the full benchmark (single task, 1 run) as smoke test**

Run: `uv run python -m src.benchmark --runs 1 --tasks t1`
Expected: Completes, prints results table, generates chart

**Step 3: Commit**

```bash
git add src/benchmark.py src/__main__.py
git commit -m "feat: add main benchmark entry point with CLI"
```

---

### Task 9: Parallel Sub-Agent Pattern (T3 Enhancement)

For T3, add a variant that runs 3 sub-agents concurrently to demonstrate the parallelism advantage.

**Files:**
- Modify: `src/harness/runner.py`
- Modify: `src/benchmark.py`

**Step 1: Add parallel sub-agent runner**

Add to `src/harness/runner.py`:

```python
async def run_parallel_subagents(
    sub_tasks: list[dict],
    model: str = "claude-sonnet-4-20250514",
) -> dict:
    """Run multiple sub-agents in parallel and aggregate results.

    sub_tasks: list of {"task_prompt": str, "agent_prompt": str}
    """
    client = anthropic.AsyncAnthropic()
    start_time = time.perf_counter()

    # Run all child agents concurrently
    child_tasks = []
    for st in sub_tasks:
        child_tasks.append(
            _run_agent_loop(
                client, model,
                f"{st['agent_prompt']}\n\nYou have access to file tools. Complete the task. Be concise.",
                [{"role": "user", "content": st["task_prompt"]}],
                TOOL_DEFINITIONS,
            )
        )

    child_results = await asyncio.gather(*child_tasks)

    # Parent synthesizes
    summaries = "\n\n---\n\n".join(
        f"Sub-agent {i+1} result:\n{r['final_text']}"
        for i, r in enumerate(child_results)
    )

    parent_system = "You are a senior developer. Multiple sub-agents completed independent analyses. Synthesize their results into a single coherent response."
    parent_messages = [{"role": "user", "content": summaries}]

    parent_response = await client.messages.create(
        model=model, max_tokens=1024,
        system=parent_system, messages=parent_messages,
    )

    parent_input = parent_response.usage.input_tokens
    parent_output = parent_response.usage.output_tokens

    total_child_input = sum(r["input_tokens"] for r in child_results)
    total_child_output = sum(r["output_tokens"] for r in child_results)

    total_time = time.perf_counter() - start_time

    parent_text = ""
    for block in parent_response.content:
        if hasattr(block, "text"):
            parent_text += block.text

    return {
        "pattern": "parallel_subagent",
        "parent_input_tokens": parent_input,
        "parent_output_tokens": parent_output,
        "child_input_tokens": total_child_input,
        "child_output_tokens": total_child_output,
        "total_input_tokens": parent_input + total_child_input,
        "total_output_tokens": parent_output + total_child_output,
        "total_time_s": round(total_time, 2),
        "api_turns": 1 + sum(r["api_turns"] for r in child_results),
        "tool_calls": [tc for r in child_results for tc in r["tool_calls"]],
        "total_tool_calls": sum(r["total_tool_calls"] for r in child_results),
        "final_text": parent_text,
        "child_count": len(child_results),
    }
```

**Step 2: Wire T3 to use parallel sub-agents in benchmark.py**

Add special handling in `_run` for T3 that also runs the parallel variant and includes it in results.

**Step 3: Run T3 specifically**

Run: `uv run python -m src.benchmark --runs 1 --tasks t3`
Expected: Shows skill, subagent, and parallel_subagent results for T3

**Step 4: Commit**

```bash
git add src/harness/runner.py src/benchmark.py
git commit -m "feat: add parallel sub-agent pattern for T3 concurrency comparison"
```

---

### Task 10: Cross-Platform Analysis Document

**Files:**
- Create: `docs/analysis/cross-platform-comparison.md`

**Step 1: Research Codex CLI patterns**

Use WebFetch to read Codex CLI docs on agent architecture, skills, and AGENTS.md.

**Step 2: Write the analysis document**

Cover:
- Conceptual framework (skill vs sub-agent pattern)
- Claude Code: how skills and Agent tool work, with concrete examples
- Codex CLI: how it handles similar patterns (skills directory, copilot_swe_agent_use_subagents flag)
- OpenClaw: ClawHub skills, session tools, multi-agent routing
- Comparison matrix
- When to use which pattern

**Step 3: Commit**

```bash
git add docs/analysis/cross-platform-comparison.md
git commit -m "docs: add cross-platform analysis of skill and agent patterns"
```

---

### Task 11: Run Full Benchmark & Update README

**Step 1: Run full benchmark**

Run: `uv run python -m src.benchmark --runs 2`

**Step 2: Copy results into README.md**

Update the Results section with benchmark data and chart reference.

**Step 3: Commit**

```bash
git add README.md results/ charts/
git commit -m "docs: add benchmark results and token consumption chart"
```

---

## Summary

| Task | Description | Key Files |
|------|-------------|-----------|
| 1 | Project scaffolding | `pyproject.toml` |
| 2 | File operation tools | `src/tools.py` |
| 3 | Skill pattern runner | `src/harness/runner.py` |
| 4 | Sub-agent pattern runner | `src/harness/runner.py` |
| 5 | Task definitions (T1-T4) | `src/tasks/definitions.py` |
| 6 | Results reporter | `src/harness/reporter.py` |
| 7 | Chart generation | `src/charts/token_chart.py` |
| 8 | Main benchmark CLI | `src/benchmark.py` |
| 9 | Parallel sub-agent (T3) | `src/harness/runner.py` |
| 10 | Cross-platform analysis | `docs/analysis/` |
| 11 | Run benchmark & update README | `README.md` |
