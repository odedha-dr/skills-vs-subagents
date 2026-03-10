"""Benchmark runners for skill and sub-agent patterns.

Skill pattern: Single conversation with injected skill prompt in system message.
Sub-agent pattern: Parent conversation spawns child API calls, receives summaries.
"""

import asyncio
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
    child_coros = []
    for st in sub_tasks:
        child_coros.append(
            _run_agent_loop(
                client,
                model,
                f"{st['agent_prompt']}\n\nYou have access to file tools. Complete the task. Be concise.",
                [{"role": "user", "content": st["task_prompt"]}],
                TOOL_DEFINITIONS,
            )
        )

    child_results = await asyncio.gather(*child_coros)

    # Parent synthesizes
    summaries = "\n\n---\n\n".join(
        f"Sub-agent {i+1} result:\n{r['final_text']}" for i, r in enumerate(child_results)
    )

    parent_system = "You are a senior developer. Multiple sub-agents completed independent analyses. Synthesize their results into a single coherent response."
    parent_messages = [{"role": "user", "content": summaries}]

    parent_response = await client.messages.create(
        model=model,
        max_tokens=1024,
        system=parent_system,
        messages=parent_messages,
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
