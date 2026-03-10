---
status: active
lead: Oded Har-Tal
people: [Oded Har-Tal]
created: 2026-03-10
---

# Skills vs Sub-Agents: Pattern Analysis & Benchmark

**Understanding when to inject a skill into your context vs spawn an isolated sub-agent — and what it costs.**

## The Question

AI coding assistants like Claude Code offer two patterns for extending agent capabilities: skills (prompt templates injected into the current context) and sub-agents (isolated agent processes with their own context window). These patterns have fundamentally different trade-offs around token cost, latency, context management, and composability. This project measures those trade-offs concretely.

## Approach

4 tasks of increasing complexity, each implemented as both a skill pattern and a sub-agent pattern, run against the [MCP vs Direct benchmark](../mcp-vs-direct-benchmark/) codebase as the target repo. Cross-platform comparison with Codex CLI and OpenClaw.

## Dimensions

| Dimension | Key Question |
|-----------|-------------|
| **Token overhead** | When does context pollution from skills cost more than sub-agent overhead? |
| **Latency** | When does parallelism offset spawn cost? |
| **Context isolation** | When is isolation a feature vs a limitation? |
| **Composability** | Which composes better for multi-step workflows? |

## Results

_Benchmark not yet run. Results will be added here._

## Run It Yourself

_Setup instructions will be added after implementation._
