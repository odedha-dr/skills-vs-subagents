import os
import pytest
from src.harness.runner import run_parallel_subagents, run_skill_pattern, run_subagent_pattern


@pytest.fixture
def target_dir():
    return os.path.join(
        os.path.dirname(__file__), "..", "..", "mcp-vs-direct-benchmark", "src"
    )


class TestRunSkillPattern:
    async def test_returns_expected_keys(self, target_dir):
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
        assert result["child_input_tokens"] == 0
        assert result["child_output_tokens"] == 0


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
        assert result["child_input_tokens"] > 0
        assert result["total_input_tokens"] == result["parent_input_tokens"] + result["child_input_tokens"]


class TestRunParallelSubagents:
    async def test_returns_expected_keys(self, target_dir):
        if not os.environ.get("ANTHROPIC_API_KEY"):
            pytest.skip("ANTHROPIC_API_KEY not set")

        sub_tasks = [
            {
                "task_prompt": f"List Python files in {target_dir}.",
                "agent_prompt": "You are a file listing agent. Be concise.",
            },
            {
                "task_prompt": f"Count the lines of code in {target_dir}.",
                "agent_prompt": "You are a code metrics agent. Be concise.",
            },
        ]
        result = await run_parallel_subagents(sub_tasks, model="claude-sonnet-4-20250514")
        assert result["pattern"] == "parallel_subagent"
        assert "parent_input_tokens" in result
        assert "child_input_tokens" in result
        assert result["child_input_tokens"] > 0
        assert result["child_count"] == 2
        assert result["total_input_tokens"] == result["parent_input_tokens"] + result["child_input_tokens"]
