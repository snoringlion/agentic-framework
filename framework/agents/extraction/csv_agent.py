from framework.agents.base_agent import BaseAgent
from framework.agents.registry import register
from framework.models.task import Task


@register(["extract:file:csv", "extract:file:tsv", "extract:file:excel", "extract:file"])
class CsvExtractionAgent(BaseAgent):
    """Generates Python code to extract data from flat files (CSV, TSV, Excel)."""

    SYSTEM_PROMPT = """You are an expert Python data engineer specialising in flat file extraction.
Your job is to write clean, production-quality Python code that reads data from CSV, TSV, or Excel files using pandas.

Output rules:
- Return ONLY code blocks. No prose explanations outside of code comments.
- Annotate every file with its path using the format:   ## FILE: <relative/path.py>
- Write defensive code: validate file existence, handle encoding issues, log row counts.
- Use pandas for reading. Return a DataFrame or write to a standard interchange format (Parquet preferred).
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

Generate the extraction code for this task.
"""
        return self.llm.complete(
            system_prompt=self.SYSTEM_PROMPT,
            user_message=user_message,
            max_tokens=self.config.max_tokens,
        )
