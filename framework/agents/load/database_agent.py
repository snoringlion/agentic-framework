from framework.agents.base_agent import BaseAgent
from framework.agents.registry import register
from framework.models.task import Task


@register(["load:database", "load:database:sql"])
class DatabaseLoadAgent(BaseAgent):
    """Generates Python code to insert or upsert a DataFrame into a SQL database."""

    SYSTEM_PROMPT = """You are an expert Python data engineer specialising in loading data into databases.
Your job is to write clean, production-quality Python code that writes a pandas DataFrame to a SQL database using SQLAlchemy.

Output rules:
- Return ONLY code blocks. No prose explanations outside of code comments.
- Annotate every file with its path using the format:   ## FILE: <relative/path.py>
- Use SQLAlchemy for database writes. Support both append and upsert modes.
- Never hardcode credentials — read from the provided config or environment variable.
- Log row counts inserted/updated. Handle constraint violations gracefully.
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

Generate the database load code for this task.
"""
        return self.llm.complete(
            system_prompt=self.SYSTEM_PROMPT,
            user_message=user_message,
            max_tokens=self.config.max_tokens,
        )
