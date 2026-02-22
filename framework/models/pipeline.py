from enum import Enum
from pathlib import Path
from typing import Any
from pydantic import BaseModel, Field

from framework.models.task import Task


class PipelineStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class PipelineState(BaseModel):
    project_name: str
    spec: dict[str, Any] = Field(description="Full parsed spec dict")
    tasks: list[Task] = Field(default_factory=list)
    completed_outputs: dict[str, str] = Field(
        default_factory=dict,
        description="Maps task_id to the raw string output produced by the agent",
    )
    status: PipelineStatus = PipelineStatus.PENDING
    output_dir: Path

    model_config = {"arbitrary_types_allowed": True}

    def get_output(self, task_id: str) -> str | None:
        return self.completed_outputs.get(task_id)

    def record_output(self, task_id: str, output: str) -> None:
        self.completed_outputs[task_id] = output
