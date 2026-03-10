"""Benchmark runners for skill and sub-agent patterns.

Skill pattern: Single conversation with injected skill prompt in system message.
Sub-agent pattern: Parent conversation spawns child API calls, receives summaries.
"""

import time
import asyncio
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
