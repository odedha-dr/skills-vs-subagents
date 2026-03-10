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


def test_generate_chart_with_parallel_subagent():
    results = {
        "t1": {
            "skill": _make_result("skill", 500, 100),
            "subagent": _make_result("subagent", 200, 80, 400, 90),
        },
        "t3": {
            "skill": _make_result("skill", 800, 200),
            "subagent": _make_result("subagent", 300, 100, 700, 150),
            "parallel_subagent": _make_result("parallel_subagent", 150, 60, 900, 200),
        },
    }
    with tempfile.TemporaryDirectory() as tmpdir:
        path = os.path.join(tmpdir, "chart_parallel.png")
        generate_token_chart(results, path)
        assert os.path.exists(path)
        assert os.path.getsize(path) > 1000
