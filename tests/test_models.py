import pytest
from framework.models.task import Task, TaskStatus
from framework.models.agent import AgentConfig
from framework.models.pipeline import PipelineState, PipelineStatus
from pathlib import Path


def test_task_defaults():
    task = Task(id="t1", name="Extract", description="Extract data", capability_tag="extract:file:csv")
    assert task.status == TaskStatus.PENDING
    assert task.dependencies == []
    assert task.output is None
    assert task.error is None


def test_task_status_transitions():
    task = Task(id="t1", name="Extract", description="Extract data", capability_tag="extract:file:csv")
    task.status = TaskStatus.IN_PROGRESS
    assert task.status == TaskStatus.IN_PROGRESS
    task.status = TaskStatus.COMPLETED
    assert task.status == TaskStatus.COMPLETED


def test_agent_config():
    config = AgentConfig(name="CsvAgent", phase="extraction", model="anthropic/claude-3-5-sonnet-20241022")
    assert config.max_tokens == 4096
    assert config.phase == "extraction"


def test_pipeline_state_record_and_get_output():
    state = PipelineState(
        project_name="test-project",
        spec={"project": {"name": "test-project", "description": "test"}},
        output_dir=Path("/tmp/test"),
    )
    assert state.get_output("t1") is None
    state.record_output("t1", "some output")
    assert state.get_output("t1") == "some output"


def test_pipeline_state_defaults():
    state = PipelineState(
        project_name="test",
        spec={},
        output_dir=Path("/tmp"),
    )
    assert state.status == PipelineStatus.PENDING
    assert state.tasks == []
    assert state.completed_outputs == {}
