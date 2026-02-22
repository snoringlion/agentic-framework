import logging
import sys
from typing import Optional


class PipelineFormatter(logging.Formatter):
    """
    Formats log records with agent identity and pipeline context.

    Output format:
        [2024-01-15 10:23:01] [AGENT_NAME    ] [project-name | task_id] message
    """

    AGENT_WIDTH = 16
    CONTEXT_WIDTH = 35

    def format(self, record: logging.LogRecord) -> str:
        timestamp = self.formatTime(record, "%Y-%m-%d %H:%M:%S")

        agent = getattr(record, "agent", record.name)
        agent_field = f"[{agent.upper():<{self.AGENT_WIDTH}}]"

        project = getattr(record, "project", None)
        task_id = getattr(record, "task_id", None)

        if project and task_id:
            context_str = f"{project} | {task_id}"
        elif project:
            context_str = project
        else:
            context_str = ""

        context_field = f"[{context_str:<{self.CONTEXT_WIDTH}}]" if context_str else " " * (self.CONTEXT_WIDTH + 2)

        level = record.levelname
        message = record.getMessage()

        if record.exc_info:
            message += "\n" + self.formatException(record.exc_info)

        return f"[{timestamp}] {agent_field} {context_field} {level}: {message}"


def get_logger(
    name: str,
    project: Optional[str] = None,
    task_id: Optional[str] = None,
) -> logging.Logger:
    """
    Returns a logger with pipeline-aware formatting.

    Args:
        name: Agent or component name shown in log output.
        project: Project name for context field (optional).
        task_id: Task ID for context field (optional).
    """
    logger = logging.getLogger(name)

    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(PipelineFormatter())
        logger.addHandler(handler)
        logger.setLevel(logging.DEBUG)
        logger.propagate = False

    # Attach pipeline context as a filter so every record carries it
    for f in list(logger.filters):
        logger.removeFilter(f)

    if project or task_id:
        logger.addFilter(_ContextFilter(name, project, task_id))

    return logger


class _ContextFilter(logging.Filter):
    def __init__(self, agent: str, project: Optional[str], task_id: Optional[str]):
        super().__init__()
        self.agent = agent
        self.project = project
        self.task_id = task_id

    def filter(self, record: logging.LogRecord) -> bool:
        record.agent = self.agent
        if self.project:
            record.project = self.project
        if self.task_id:
            record.task_id = self.task_id
        return True
