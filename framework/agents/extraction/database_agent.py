from framework.agents.base_agent import BaseAgent
from framework.agents.registry import register
from framework.models.task import Task


@register(["extract:database", "extract:database:sql", "extract:database:nosql"])
class DatabaseExtractionAgent(BaseAgent):
    """Generates Python code to extract data from SQL or NoSQL databases."""

    SYSTEM_PROMPT = """You are an expert Python data engineer specialising in database extraction.
Your job is to write clean, production-quality Python code that reads data from databases using SQLAlchemy.

Output rules:
- Return ONLY code blocks. No prose explanations outside of code comments.
- Annotate every file with its path using the format:   ## FILE: <relative/path.py>
- Use SQLAlchemy Core (not ORM) for SQL databases. Use the connection string from context.
- Never hardcode credentials. Read the connection string from the provided config or environment variable.
- Handle connection errors gracefully. Log query row counts.
- Return a pandas DataFrame.
- Include a brief docstring in every function.

Example output format:
## FILE: etl/extract.py
```python
<code>
```
"""

    def run(self, task: Task, context: dict) -> str:
        user_message = f"""Task: {task.name}
Description: {task.description}

Source configuration:
{context.get('source_config', 'Not provided')}

Generate the database extraction code for this task.
"""
        return self.llm.complete(
            system_prompt=self.SYSTEM_PROMPT,
            user_message=user_message,
            max_tokens=self.config.max_tokens,
        )
