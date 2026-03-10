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
