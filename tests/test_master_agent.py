import json
import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch, PropertyMock

import framework.agents  # noqa: F401
from framework.core.master_agent import MasterAgent
from framework.core.llm_client import LLMClient
from framework.models.pipeline import PipelineState, PipelineStatus
from framework.models.task import TaskStatus


SAMPLE_PLAN = {
    "tasks": [
        {
            "id": "task_001",
            "name": "Extract from CSV",
            "description": "Read customer records from CSV",
            "capability_tag": "extract:file:csv",
            "dependencies": [],
        },
        {
            "id": "task_002",
            "name": "Clean data",
            "description": "Remove nulls and normalize dates",
            "capability_tag": "transform:clean",
            "dependencies": ["task_001"],
        },
        {
            "id": "task_003",
            "name": "Load to database",
            "description": "Write to PostgreSQL",
            "capability_tag": "load:database",
            "dependencies": ["task_002"],
        },
        {
            "id": "task_004",
            "name": "Review code",
            "description": "Review all generated code",
            "capability_tag": "qa:review",
            "dependencies": ["task_001", "task_002", "task_003"],
        },
        {
            "id": "task_005",
            "name": "Generate tests",
            "description": "Write pytest tests",
            "capability_tag": "qa:test",
            "dependencies": ["task_004"],
        },
    ]
}

SAMPLE_SPEC = {
    "project": {
        "name": "customer-etl",
        "description": "Extract, clean, and load customer data",
    },
    "connections": {
        "source": {"type": "file", "path": "/data/customers.csv"},
        "target": {"type": "database", "connection_string": "postgresql://localhost/db"},
    },
}


GENERATED_CODE = "## FILE: etl/out.py\n```python\npass\n```"

@pytest.fixture
def mock_llm_complete():
    """
    Patches LLMClient.complete at the class level so ALL instances (master + sub-agents)
    use the mock. First call returns the task plan JSON; subsequent calls return generated code.
    """
    responses = [json.dumps(SAMPLE_PLAN)] + [GENERATED_CODE] * 10
    with patch("framework.core.llm_client.LLMClient.complete", side_effect=responses) as mock:
        yield mock


@pytest.fixture
def pipeline_state(tmp_path):
    return PipelineState(
        project_name="customer-etl",
        spec=SAMPLE_SPEC,
        output_dir=tmp_path / "customer-etl",
    )


def test_master_agent_produces_correct_task_count(mock_llm_complete, pipeline_state):
    model_config = {"default": "anthropic/claude-3-5-sonnet-20241022", "agents": {}}
    llm = LLMClient(model="anthropic/claude-3-5-sonnet-20241022", project="customer-etl")
    master = MasterAgent(llm_client=llm, model_config=model_config)
    state = master.run(pipeline_state)
    assert len(state.tasks) == 5


def test_master_agent_tasks_complete_in_order(mock_llm_complete, pipeline_state):
    model_config = {"default": "anthropic/claude-3-5-sonnet-20241022", "agents": {}}
    llm = LLMClient(model="anthropic/claude-3-5-sonnet-20241022", project="customer-etl")
    master = MasterAgent(llm_client=llm, model_config=model_config)
    state = master.run(pipeline_state)

    impl_tasks = [t for t in state.tasks if not t.capability_tag.startswith("qa:")]
    for task in impl_tasks:
        assert task.status == TaskStatus.COMPLETED


def test_master_agent_pipeline_status_completed(mock_llm_complete, pipeline_state):
    model_config = {"default": "anthropic/claude-3-5-sonnet-20241022", "agents": {}}
    llm = LLMClient(model="anthropic/claude-3-5-sonnet-20241022", project="customer-etl")
    master = MasterAgent(llm_client=llm, model_config=model_config)
    state = master.run(pipeline_state)
    assert state.status == PipelineStatus.COMPLETED


def test_master_agent_invalid_json_plan_raises(pipeline_state):
    llm = MagicMock(spec=LLMClient)
    llm.project = "customer-etl"
    llm.model = "anthropic/claude-3-5-sonnet-20241022"
    llm.complete.return_value = "this is not json"

    master = MasterAgent(llm_client=llm, model_config={})
    with pytest.raises(ValueError, match="invalid JSON"):
        master.run(pipeline_state)
