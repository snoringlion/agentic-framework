# agentic-framework

An agent orchestration framework that generates code for software projects from a plain-English specification file. A Master Agent reads the spec, plans tasks, delegates to specialized sub-agents, then passes all output through a Code Review Agent and a Test Agent before writing the final code to disk.

First target domain: **ETL pipelines** (Extract, Transform, Load).

---

## Quick Start

### 1. Install

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

### 2. Set your API key

```bash
export ANTHROPIC_API_KEY=your_key_here
```

### 3. Write a spec file

Create a YAML file describing your project in plain English. See [`specs/example_etl.yaml`](specs/example_etl.yaml) for a full example.

```yaml
project:
  name: customer-etl
  description: |
    Extract customer records from a CSV file at /data/customers.csv.
    Clean the data by removing null values and normalizing date formats.
    Load the cleaned data into a PostgreSQL table called 'customers'.

connections:
  source:
    type: file
    format: csv
    path: /data/customers.csv
  target:
    type: database
    dialect: postgresql
    connection_string: "${DB_CONNECTION_STRING}"
    table: customers
```

`${DB_CONNECTION_STRING}` is resolved from an environment variable at runtime.

### 4. Run

```bash
python main.py --spec specs/your_spec.yaml
```

Optional flags:
```
--config config.yaml       Model configuration (default: config.yaml)
--output-dir .             Where to write the generated project (default: current directory)
```

### 5. Find the output

Generated code is written to a subfolder named after your project:

```
agentic-framework/
├── customer-etl/          # everything generated for your project
│   ├── etl/
│   │   ├── extract.py
│   │   ├── transform_clean.py
│   │   └── load.py
│   └── tests/
│       └── test_extract.py
└── ...                    # framework source code
```

---

## Architecture

### Pipeline Flow

```
spec file
    │
    ▼
PipelineRunner
    │  loads spec + model config
    ▼
MasterAgent  ──── LLM call ────► task plan (JSON)
    │
    │  for each task (in dependency order):
    ├──► ContextManager.build_context()    ← scopes what the agent receives
    ├──► registry.get_agent_for(tag)       ← resolves the right agent class
    ├──► agent.execute(task, context)      ← runs the agent, logs start/end
    │
    ├──► CodeReviewAgent
    ├──► TestAgent
    │
    ▼
PipelineRunner  ── parses ## FILE: annotations ──► writes files to <project-name>/
```

### Component Map

```
framework/
├── models/
│   ├── task.py          Task, TaskStatus
│   ├── agent.py         AgentConfig
│   └── pipeline.py      PipelineState  (global state held by master)
│
├── spec/
│   └── parser.py        Loads YAML, resolves ${ENV_VAR} references
│
├── logging/
│   └── logger.py        get_logger() — pipeline-aware log formatter
│
├── core/
│   ├── llm_client.py        litellm wrapper — one complete() call per agent turn
│   ├── context_manager.py   Scopes context per agent — primary cost-control mechanism
│   ├── master_agent.py      Plans tasks via LLM, delegates in dependency order
│   └── pipeline_runner.py   Top-level orchestration, writes output files to disk
│
└── agents/
    ├── registry.py          @register decorator + get_agent_for() with prefix fallback
    ├── base_agent.py        Abstract base — execute() wraps run() with logging
    ├── extraction/
    │   ├── csv_agent.py         CSV, TSV, Excel  [extract:file:csv]
    │   ├── database_agent.py    SQL / NoSQL      [extract:database]
    │   └── api_agent.py         REST / GraphQL   [extract:api]
    ├── transform/
    │   ├── cleaning_agent.py    Nulls, dedup, types  [transform:clean]
    │   ├── reshape_agent.py     Joins, pivots, aggs  [transform:reshape]
    │   └── algorithm_agent.py   Proprietary libs     [transform:algorithm]
    ├── load/
    │   ├── file_agent.py        CSV, Parquet, JSON   [load:file]
    │   ├── database_agent.py    SQL upsert           [load:database]
    │   └── api_agent.py         REST / webhook       [load:api]
    └── qa/
        ├── review_agent.py      Code review          [qa:review]
        └── test_agent.py        pytest generation    [qa:test]
```

### Key Design Principles

**Selective context injection**
The Master Agent holds the full pipeline state. Sub-agents receive only what their task requires — never the full history. This keeps token usage low and responses focused.

| Agent phase | Receives |
|---|---|
| `extract:*` | Source connection config + task description |
| `transform:*` | Upstream task output + transform config + optional library docs |
| `load:*` | Upstream task output + target connection config |
| `qa:review` | All implementation outputs + original spec |
| `qa:test` | All implementation outputs + review feedback + spec |

**Agent registry**
Every agent self-registers its capabilities via a decorator. The Master Agent resolves which agent to use at runtime from the task's capability tag. Lookup falls back through tag prefixes (`extract:file:csv` → `extract:file` → `extract`) if an exact match is not found.

**Agent output format**
All agents return generated code annotated with file paths. The pipeline runner parses these to write files:

```
## FILE: etl/extract.py
```python
<generated code>
```
```

---

## Configuring Models

`config.yaml` controls which LLM is used per pipeline phase. The framework uses [litellm](https://github.com/BerriAI/litellm), so any supported provider works — swap the model string without changing code.

```yaml
models:
  default: anthropic/claude-3-5-sonnet-20241022
  agents:
    master: anthropic/claude-3-5-sonnet-20241022
    extraction: anthropic/claude-3-5-sonnet-20241022
    transform: anthropic/claude-3-5-sonnet-20241022
    load: anthropic/claude-3-5-sonnet-20241022
    code_review: anthropic/claude-3-5-sonnet-20241022
    test: anthropic/claude-3-5-sonnet-20241022
```

Example: to use GPT-4o for the master and Claude for everything else:
```yaml
models:
  default: anthropic/claude-3-5-sonnet-20241022
  agents:
    master: openai/gpt-4o
```

---

## Adding a New Agent

1. Create `framework/agents/<phase>/your_agent.py`
2. Inherit from `BaseAgent`, set `SYSTEM_PROMPT`, implement `run(task, context) -> str`
3. Decorate with `@register(["phase:subtype"])`
4. Add the import to `framework/agents/<phase>/__init__.py`

No other files need to change.

---

## Running Tests

```bash
pytest                                                    # all tests
pytest tests/test_registry.py -v                         # specific file
pytest tests/test_master_agent.py::test_master_agent_produces_correct_task_count  # single test
```

---

## Design Goals

**Cost efficiency** — Sub-agents receive scoped context only, keeping token usage minimal per call.

**Observability** — Every agent logs its identity, assigned task, and outcome. Log output format:
```
[2024-01-15 10:23:03] [CSVEXTRACTIONAGENT] [customer-etl | task_001] INFO: Starting: Extract from CSV
[2024-01-15 10:23:07] [CSVEXTRACTIONAGENT] [customer-etl | task_001] INFO: Completed: Extract from CSV
```

**Extensibility** — Adding an agent requires one new file and one decorator. The rest of the framework is unaffected.

**Provider agnosticism** — All LLM calls go through litellm. Model choices are config, not code.

**Synchronous first** — The initial implementation is synchronous (one task at a time). Async parallel execution is a planned future upgrade.
