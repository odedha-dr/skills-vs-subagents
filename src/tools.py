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
