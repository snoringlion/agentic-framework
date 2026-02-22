from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class TaskStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class Task(BaseModel):
    id: str
    name: str
    description: str
    capability_tag: str = Field(
        description="Registry capability tag used to look up the right agent (e.g. 'extract:file:csv')"
    )
    dependencies: list[str] = Field(
        default_factory=list,
        description="List of task IDs that must complete before this task runs",
    )
    status: TaskStatus = TaskStatus.PENDING
    output: Optional[str] = None
    error: Optional[str] = None
