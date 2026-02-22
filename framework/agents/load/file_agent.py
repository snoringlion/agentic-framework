from framework.agents.base_agent import BaseAgent
from framework.agents.registry import register
from framework.models.task import Task


@register(["load:file", "load:file:csv", "load:file:parquet", "load:file:json"])
class FileLoadAgent(BaseAgent):
    """Generates Python code to write a DataFrame to a file (CSV, Parquet, JSON)."""

    SYSTEM_PROMPT = """You are an expert Python data engineer specialising in writing data to files.
Your job is to write clean, production-quality Python code that persists a pandas DataFrame to a file.

Output rules:
- Return ONLY code blocks. No prose explanations outside of code comments.
- Annotate every file with its path using the format:   ## FILE: <relative/path.py>
- Default to Parquet for large datasets unless the target config specifies otherwise.
- Create output directories if they do not exist.
- Log the output file path and row count written.
- Include a brief docstring in every function.

Example output format:
## FILE: etl/load.py
```python
<code>
```
"""

    def run(self, task: Task, context: dict) -> str:
        user_message = f"""Task: {task.name}
Description: {task.description}

Upstream data schema / sample:
{context.get('upstream_output', 'Not provided')}

Target configuration:
{context.get('target_config', 'Not provided')}

Generate the file load code for this task.
"""
        return self.llm.complete(
            system_prompt=self.SYSTEM_PROMPT,
            user_message=user_message,
            max_tokens=self.config.max_tokens,
        )
