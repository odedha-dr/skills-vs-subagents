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
