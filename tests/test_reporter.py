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


def test_format_results_with_parallel_subagent():
    results = {
        "t3": {
            "skill": _make_result("skill", 500, 100),
            "subagent": _make_result("subagent", 200, 80, 400, 90),
            "parallel_subagent": _make_result("parallel_subagent", 150, 60, 600, 120),
        },
    }
    output = format_results(results)
    assert "Parallel Sub-Agent" in output
    # Should have 4-column header for t3
    assert "| Metric | Skill | Sub-Agent | Parallel Sub-Agent |" in output


def test_format_results_mixed_parallel_and_normal():
    results = {
        "t1": {
            "skill": _make_result("skill", 500, 100),
            "subagent": _make_result("subagent", 200, 80, 400, 90),
        },
        "t3": {
            "skill": _make_result("skill", 500, 100),
            "subagent": _make_result("subagent", 200, 80, 400, 90),
            "parallel_subagent": _make_result("parallel_subagent", 150, 60, 600, 120),
        },
    }
    output = format_results(results)
    # t1 should have 3-column header, t3 should have 4-column header
    assert "| Metric | Skill | Sub-Agent |" in output
    assert "Parallel Sub-Agent" in output
