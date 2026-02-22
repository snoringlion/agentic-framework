from abc import ABC, abstractmethod

from framework.core.llm_client import LLMClient
from framework.logging.logger import get_logger
from framework.models.agent import AgentConfig
from framework.models.task import Task, TaskStatus


class BaseAgent(ABC):
    """
    Abstract base class for all agents in the framework.

    Subclasses must define:
        SYSTEM_PROMPT: str   — the agent's persona and output instructions
        run(task, context)   — the agent's core logic

    BaseAgent handles:
        - Logging task start / completion / failure
        - Updating task status
        - Consistent error handling
    """

    SYSTEM_PROMPT: str = ""

    def __init__(self, config: AgentConfig, llm_client: LLMClient):
        self.config = config
        self.llm = llm_client
        self._logger = get_logger(config.name)

    def execute(self, task: Task, context: dict) -> str:
        """
        Public entry point called by the Master Agent.
        Wraps run() with status updates and logging.
        """
        log = get_logger(self.config.name, project=context.get("project_name"), task_id=task.id)
        log.info(f"Starting: {task.name}")
        task.status = TaskStatus.IN_PROGRESS

        try:
            output = self.run(task, context)
            task.status = TaskStatus.COMPLETED
            task.output = output
            log.info(f"Completed: {task.name}")
            return output
        except Exception as exc:
            task.status = TaskStatus.FAILED
            task.error = str(exc)
            log.error(f"Failed: {task.name} — {exc}", exc_info=True)
            raise

    @abstractmethod
    def run(self, task: Task, context: dict) -> str:
        """
        Execute the task and return the agent's output as a string.

        Generated code should be returned as fenced code blocks with filename annotations:

            ## FILE: etl/extract.py
            ```python
            <code here>
            ```
        """
