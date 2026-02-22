"""
Context Manager — builds scoped context dicts for each agent.

The Master Agent calls build_context() before delegating to any sub-agent.
Each agent receives only what it needs — never the full pipeline state.
This is the primary mechanism for keeping sub-agent context windows small.
"""

from typing import Any

from framework.models.pipeline import PipelineState
from framework.models.task import Task


def build_context(
    task: Task,
    state: PipelineState,
    library_docs: str | None = None,
) -> dict[str, Any]:
    """
    Build a scoped context dict for the given task.

    The returned dict is passed directly to agent.execute(task, context).
    Contents vary by the task's capability_tag phase.
    """
    phase = _phase_from_tag(task.capability_tag)
    spec = state.spec

    base = {
        "project_name": state.project_name,
        "task_name": task.name,
        "task_description": task.description,
    }

    if phase == "extract":
        return {
            **base,
            "source_config": spec.get("connections", {}).get("source"),
        }

    if phase == "transform":
        upstream_output = _collect_upstream_outputs(task, state)
        ctx = {
            **base,
            "upstream_output": upstream_output,
            "transform_config": spec.get("transform"),
        }
        if library_docs:
            ctx["library_docs"] = library_docs
        return ctx

    if phase == "load":
        upstream_output = _collect_upstream_outputs(task, state)
        return {
            **base,
            "upstream_output": upstream_output,
            "target_config": spec.get("connections", {}).get("target"),
        }

    if phase == "qa":
        all_outputs = _all_implementation_outputs(state)
        ctx = {
            **base,
            "project_description": spec.get("project", {}).get("description", ""),
            "all_agent_outputs": all_outputs,
        }
        # Test agent also gets the review output if available
        review_output = _find_review_output(state)
        if review_output:
            ctx["review_output"] = review_output
        return ctx

    # Fallback: provide base context only
    return base


def _phase_from_tag(capability_tag: str) -> str:
    """Extract the phase prefix from a capability tag (e.g. 'extract:file:csv' → 'extract')."""
    return capability_tag.split(":")[0]


def _collect_upstream_outputs(task: Task, state: PipelineState) -> str:
    """Return the combined outputs of all tasks this task depends on."""
    parts = []
    for dep_id in task.dependencies:
        output = state.get_output(dep_id)
        if output:
            dep_task = next((t for t in state.tasks if t.id == dep_id), None)
            label = dep_task.name if dep_task else dep_id
            parts.append(f"=== Output from: {label} ===\n{output}")
    return "\n\n".join(parts) if parts else ""


def _all_implementation_outputs(state: PipelineState) -> str:
    """Return all completed non-QA task outputs concatenated."""
    parts = []
    for task in state.tasks:
        if task.output and not task.capability_tag.startswith("qa:"):
            parts.append(f"=== {task.name} ({task.capability_tag}) ===\n{task.output}")
    return "\n\n".join(parts)


def _find_review_output(state: PipelineState) -> str | None:
    """Return the output of the code review task if it has completed."""
    for task in state.tasks:
        if task.capability_tag == "qa:review" and task.output:
            return task.output
    return None
