"""
Master Agent — the brain of the pipeline.

Responsibilities:
1. Planning: reads the spec and uses an LLM call to produce a structured task plan.
2. Delegation: for each task, builds scoped context and dispatches to the right sub-agent.
3. Post-processing: runs the Code Review agent then the Test agent after implementation.
"""

import json
import re
from typing import Any

from framework.agents import registry
from framework.core.context_manager import build_context
from framework.core.llm_client import LLMClient
from framework.logging.logger import get_logger
from framework.models.agent import AgentConfig
from framework.models.pipeline import PipelineState, PipelineStatus
from framework.models.task import Task, TaskStatus


_PLANNING_SYSTEM_PROMPT = """You are a software project planner for ETL data pipelines.
Given a plain-English project specification, produce a structured JSON task plan.

Rules:
- Break the project into the minimal set of tasks needed.
- Each task must be assigned a capability_tag from the allowed list.
- dependencies must list task IDs that must complete before the current task starts.
- Return ONLY valid JSON — no prose, no markdown fences.

Allowed capability tags:
  extract:file:csv, extract:file:tsv, extract:file:excel, extract:file
  extract:database, extract:database:sql
  extract:api, extract:api:rest, extract:api:graphql
  transform:clean, transform:reshape, transform:algorithm, transform:proprietary
  load:file, load:file:csv, load:file:parquet, load:file:json
  load:database, load:database:sql
  load:api, load:webhook
  qa:review
  qa:test

Output schema:
{
  "tasks": [
    {
      "id": "task_001",
      "name": "<short name>",
      "description": "<what this task does>",
      "capability_tag": "<tag from allowed list>",
      "dependencies": ["<task_id>", ...]
    }
  ]
}
"""


class MasterAgent:
    def __init__(self, llm_client: LLMClient, model_config: dict[str, Any]):
        self.llm = llm_client
        self.model_config = model_config

    def run(self, state: PipelineState) -> PipelineState:
        log = get_logger("master", project=state.project_name)
        state.status = PipelineStatus.IN_PROGRESS

        # --- Planning ---
        log.info("Planning tasks from spec...")
        tasks = self._plan(state)
        state.tasks = tasks
        log.info(f"Task plan: {len(tasks)} tasks identified")
        for t in tasks:
            log.info(f"  [{t.id}] {t.name} ({t.capability_tag})")

        # --- Implementation tasks ---
        impl_tasks = [t for t in tasks if not t.capability_tag.startswith("qa:")]
        for task in impl_tasks:
            if not self._dependencies_met(task, state):
                task.status = TaskStatus.FAILED
                task.error = f"Dependencies not met: {task.dependencies}"
                log.error(f"Skipping {task.name} — dependencies not completed")
                continue

            context = build_context(task, state)
            agent = self._instantiate_agent(task.capability_tag, "extraction" if task.capability_tag.startswith("extract") else
                                            "transform" if task.capability_tag.startswith("transform") else "load")
            output = agent.execute(task, context)
            state.record_output(task.id, output)

        # --- Code Review ---
        review_task = next((t for t in tasks if t.capability_tag == "qa:review"), None)
        if review_task:
            context = build_context(review_task, state)
            agent = self._instantiate_agent("qa:review", "code_review")
            output = agent.execute(review_task, context)
            state.record_output(review_task.id, output)

        # --- Test Generation ---
        test_task = next((t for t in tasks if t.capability_tag == "qa:test"), None)
        if test_task:
            context = build_context(test_task, state)
            agent = self._instantiate_agent("qa:test", "test")
            output = agent.execute(test_task, context)
            state.record_output(test_task.id, output)

        failed = [t for t in state.tasks if t.status == TaskStatus.FAILED]
        state.status = PipelineStatus.FAILED if failed else PipelineStatus.COMPLETED
        log.info(f"Pipeline {'completed' if state.status == PipelineStatus.COMPLETED else 'finished with failures'}.")
        return state

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _plan(self, state: PipelineState) -> list[Task]:
        """Ask the LLM to produce a task plan from the spec description."""
        description = state.spec.get("project", {}).get("description", "")
        connections = state.spec.get("connections", {})

        user_message = (
            f"Project description:\n{description}\n\n"
            f"Connection details:\n{json.dumps(connections, indent=2)}"
        )

        raw = self.llm.complete(
            system_prompt=_PLANNING_SYSTEM_PROMPT,
            user_message=user_message,
            max_tokens=2048,
        )

        return self._parse_task_plan(raw)

    def _parse_task_plan(self, raw: str) -> list[Task]:
        """Parse the LLM's JSON task plan into Task objects."""
        # Strip any accidental markdown fences
        raw = re.sub(r"```(?:json)?", "", raw).strip()
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Master Agent returned invalid JSON task plan: {exc}\n\nRaw:\n{raw}")

        tasks = []
        for item in data.get("tasks", []):
            tasks.append(Task(
                id=item["id"],
                name=item["name"],
                description=item["description"],
                capability_tag=item["capability_tag"],
                dependencies=item.get("dependencies", []),
            ))

        if not tasks:
            raise ValueError("Master Agent returned an empty task plan.")

        return tasks

    def _dependencies_met(self, task: Task, state: PipelineState) -> bool:
        for dep_id in task.dependencies:
            dep = next((t for t in state.tasks if t.id == dep_id), None)
            if dep is None or dep.status != TaskStatus.COMPLETED:
                return False
        return True

    def _instantiate_agent(self, capability_tag: str, phase: str):
        """Look up the agent class and instantiate it with the right model config."""
        agent_class = registry.get_agent_for(capability_tag)
        model = (
            self.model_config.get("agents", {}).get(phase)
            or self.model_config.get("default", "anthropic/claude-3-5-sonnet-20241022")
        )
        config = AgentConfig(
            name=agent_class.__name__,
            phase=phase,
            model=model,
        )
        llm_client = LLMClient(model=model, project=self.llm.project)
        return agent_class(config=config, llm_client=llm_client)
