# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Python-based agent orchestration framework that executes software projects autonomously from a specification file. A Master Agent reads the spec, plans tasks, delegates to specialized sub-agents, then passes all output through a Code Review Agent and a Test Agent before declaring the project complete.

The first target domain is **ETL pipelines** (Extract, Transform, Load). All agent design decisions — personas, tools, context scoping — should be made with this domain in mind.

## Running the Framework

```bash
python main.py --spec specs/example_etl.yaml
python main.py --spec specs/example_etl.yaml --config config.yaml --output-dir .
```

## Development Setup

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

## Commands

```bash
pytest                                          # run all tests
pytest tests/test_registry.py::test_exact_capability_lookup  # run a single test
ruff check .                                    # lint
ruff format .                                   # format
```

## Codebase Architecture

```
framework/
├── models/          # Pydantic data models: Task, AgentConfig, PipelineState
├── spec/            # YAML spec loader and ${ENV_VAR} resolver
├── logging/         # Custom formatter — all components use get_logger()
├── core/
│   ├── llm_client.py       # litellm wrapper — one complete() call per agent turn
│   ├── context_manager.py  # Scopes context per agent phase — key cost-control mechanism
│   ├── master_agent.py     # Plans tasks via LLM, delegates to sub-agents in order
│   └── pipeline_runner.py  # Loads spec + config, runs master, writes files to disk
└── agents/
    ├── registry.py         # @register decorator + get_agent_for() lookup with prefix fallback
    ├── base_agent.py       # Abstract base — all agents inherit, execute() wraps run()
    ├── extraction/         # csv_agent, database_agent, api_agent
    ├── transform/          # cleaning_agent, reshape_agent, algorithm_agent
    ├── load/               # file_agent, database_agent, api_agent
    └── qa/                 # review_agent, test_agent
```

## Pipeline Flow

```
spec file → PipelineRunner → MasterAgent (plan) → [sub-agents in dependency order] → review → test → write files to <project-name>/
```

1. `MasterAgent._plan()` makes one LLM call with the full spec and receives a JSON task list, each tagged with a `capability_tag`.
2. For each implementation task: `ContextManager.build_context()` scopes what the agent receives, then `registry.get_agent_for(tag)` resolves the right class.
3. After all implementation tasks, `qa:review` then `qa:test` run in sequence.
4. `PipelineRunner` parses `## FILE: path/to/file.py` annotations from all outputs and writes files to disk.

## Adding a New Agent

1. Create a class in `framework/agents/<phase>/your_agent.py`
2. Inherit from `BaseAgent`, set `SYSTEM_PROMPT`, implement `run(task, context) -> str`
3. Decorate with `@register(["phase:subtype:detail"])`
4. Add the import to `framework/agents/<phase>/__init__.py`

That's all. No changes needed to the Master Agent or pipeline runner.

## Agent Output Format

Every agent's `run()` must return code in this format so `pipeline_runner` can extract and write files:

```
## FILE: etl/extract.py
\```python
<generated code>
\```
```

## Context Scoping Rules

| Phase | What the agent receives |
|---|---|
| `extract:*` | Source connection config + task description |
| `transform:*` | Upstream task output + transform config + optional library docs |
| `load:*` | Upstream task output + target connection config |
| `qa:review` | All implementation outputs + original spec description |
| `qa:test` | All implementation outputs + review feedback + spec description |

Never pass full `PipelineState` to an agent — always go through `context_manager.build_context()`.

## Key Libraries

| Library | Purpose |
|---|---|
| `litellm` | Provider-agnostic LLM calls (Claude, GPT-4, Gemini, Azure, etc.) |
| `pydantic` | Task, AgentConfig, PipelineState models |
| `pyyaml` | Spec file parsing |
| `requests` | HTTP for API-based ETL agents |
| `pandas` | Tabular data in ETL agents |
| `sqlalchemy` | Database abstraction in ETL agents |
| `pytest` | Testing |

Orchestration is plain Python — no LangChain or LangGraph. See `docs/adr/0001-llm-and-orchestration-libraries.md`.

## Model Configuration

`config.yaml` sets the litellm model string per pipeline phase. Swap models without touching code:

```yaml
models:
  default: anthropic/claude-3-5-sonnet-20241022
  agents:
    master: anthropic/claude-3-5-sonnet-20241022
    extraction: anthropic/claude-3-5-sonnet-20241022
    # ...
```

## Architectural Decisions

ADRs live in `docs/adr/`. Read before making library or design changes.

| ADR | Decision |
|---|---|
| 0001 | Use `litellm` for LLM calls; plain Python orchestration (LangGraph rejected) |
