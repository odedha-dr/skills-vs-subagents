# Skills vs Sub-Agents: Design Document

**Date:** 2026-03-10
**Author:** Oded Har-Tal
**Status:** Approved

---

## Objective

Understand the architectural patterns behind skills and sub-agents in AI coding assistants, and measure the practical implications of choosing one over the other. Primary focus on Claude Code, with qualitative comparison to Codex CLI and OpenClaw.

## Motivation

AI coding assistants offer two distinct patterns for extending agent capabilities:

- **Skills**: Prompt/instruction templates injected into the current conversation context
- **Sub-agents**: Isolated agent processes spawned with their own context window

These patterns have fundamentally different trade-offs around token cost, latency, context management, and composability — but the implications aren't well-documented. This research aims to make those trade-offs concrete and measurable.

## Conceptual Framework

| | Skill | Sub-Agent |
|---|---|---|
| **What it is** | A prompt template injected into the current conversation context | An isolated agent process spawned with its own context window |
| **Context model** | Shares the parent context — skill output stays in conversation | Fresh context with only the given prompt; returns a summary |
| **Analogy** | Calling a function inline — runs in your stack frame | Spawning a subprocess — runs in its own memory space |

### Dimensions Measured

1. **Token overhead** — Skills add tokens to the current context (prompt injection). Sub-agents consume their own token budget but return only a compact result. Key question: at what point does a skill's context pollution cost more than a sub-agent's overhead?

2. **Latency** — Skills execute immediately (no spawn cost). Sub-agents have startup overhead but can run in parallel. Key question: when does parallelism offset spawn cost?

3. **Context isolation** — Skills can read and write the full conversation state. Sub-agents are sandboxed. Key question: when is isolation a feature vs a limitation?

4. **Composability** — Skills chain naturally (one skill's output feeds the next in-context). Sub-agents require explicit result passing. Key question: which composes better for multi-step workflows?

## Benchmark Design

### Target Codebase

The `mcp-vs-direct-benchmark` project (located at `projects/personal/mcp-vs-direct-benchmark/`) serves as the codebase that tasks operate on. It's a well-structured Python project with ~15 files, known structure, and familiar content.

### Tasks

Four tasks of increasing complexity, each implemented as both a skill and a sub-agent:

| Task | Description | What it tests |
|------|-------------|---------------|
| **T1: Single lookup** | Find a specific function definition in the codebase and return its signature | Baseline overhead — simplest possible task |
| **T2: Multi-file analysis** | Analyze 5-10 files and produce a summary (e.g., list all API endpoints and their auth methods) | Context accumulation — skill fills up the conversation, sub-agent works in isolation |
| **T3: Parallel work** | Run 3 independent analyses simultaneously (e.g., check tests, lint, and dependencies) | Parallelism — sub-agents can run concurrently, skills are sequential |
| **T4: Composed workflow** | Chain multiple steps: research → plan → implement | Composability — how well each pattern chains for multi-step work |

### Measurements Per Task

- Token consumption (input + output) in parent context
- Token consumption in sub-agent context (when applicable)
- Total tokens across all contexts
- Wall-clock latency
- Result quality (manual scoring: did it complete correctly?)

### Implementation Approach

Uses the Anthropic API directly to simulate both patterns with clean token measurements:

- **Skill pattern:** Inject the skill prompt into the system/user message, let the model work in a single conversation
- **Sub-agent pattern:** Make a separate API call with a focused prompt, return only the summary to the parent conversation

### Visualization

Stacked bar chart per task:
- Skills: single bar (all tokens in parent context)
- Sub-agents: split bar (parent tokens + child tokens)

Makes the context isolation trade-off immediately visual. Generated with matplotlib, exportable as PNG for LinkedIn.

## Cross-Platform Comparison

Qualitative analysis (not benchmarked) mapping Codex CLI and OpenClaw abstractions to our framework:

| Dimension | Claude Code | Codex CLI | OpenClaw |
|-----------|------------|-----------|----------|
| **Skill equivalent** | Skills (prompt injection via Skill tool) | TBD (research needed) | ClawHub skills, session tools |
| **Sub-agent equivalent** | Agent tool (spawns isolated agent) | TBD (research needed) | Multi-agent routing via Gateway |
| **Context isolation** | Explicit: skill shares, agent isolates | TBD | Session-based isolation |
| **Composability** | Skills chain in-context; agents return summaries | TBD | Session tools enable agent-to-agent |

## Project Structure

```
projects/personal/skills-vs-subagents/
├── README.md                    # Project overview with results
├── docs/
│   ├── plans/                   # Design doc + implementation plan
│   └── analysis/                # Written analysis with cross-platform comparison
├── src/
│   ├── benchmark.py             # Main entry point
│   ├── tasks/
│   │   ├── t1_single_lookup.py
│   │   ├── t2_multi_file.py
│   │   ├── t3_parallel.py
│   │   └── t4_composed.py
│   ├── harness/
│   │   ├── runner.py            # Drives skill vs sub-agent execution
│   │   ├── token_tracker.py     # Captures token usage across contexts
│   │   └── reporter.py          # Results formatting + chart generation
│   └── charts/
│       └── token_chart.py       # Stacked bar chart generation
├── results/                     # Raw benchmark output
├── charts/                      # Generated charts (PNG/SVG)
├── pyproject.toml
└── .env.example
```

## Deliverables

1. **Benchmark code** — Python project using Anthropic API
2. **Token consumption chart** — Stacked bar chart (PNG) for LinkedIn
3. **Written analysis** — Cross-platform comparison doc
4. **README with results** — LinkedIn-post-ready summary

## Key Question

At what point does context pollution from skills cost more than the overhead of spawning sub-agents? And how do composability and parallelism shift that equation?
