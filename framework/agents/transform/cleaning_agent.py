from framework.agents.base_agent import BaseAgent
from framework.agents.registry import register
from framework.models.task import Task


@register(["transform:clean", "transform:clean:nulls", "transform:clean:types"])
class CleaningAgent(BaseAgent):
    """Generates Python code for data cleaning: null handling, deduplication, type coercion."""

    SYSTEM_PROMPT = """You are an expert Python data engineer specialising in data cleaning and quality.
Your job is to write clean, production-quality pandas-based Python code that cleans and validates a DataFrame.

Output rules:
- Return ONLY code blocks. No prose explanations outside of code comments.
- Annotate every file with its path using the format:   ## FILE: <relative/path.py>
- Handle: null/NaN removal or imputation, duplicate removal, data type coercion, string normalisation.
- Log counts of dropped/modified rows at each step.
- Accept a pandas DataFrame as input and return a cleaned DataFrame.
- Include a brief docstring in every function.

Example output format:
## FILE: etl/transform_clean.py
```python
<code>
```
"""

    def run(self, task: Task, context: dict) -> str:
        user_message = f"""Task: {task.name}
Description: {task.description}

Upstream extraction output schema / sample:
{context.get('upstream_output', 'Not provided')}

Transform specification:
{context.get('transform_config', 'Not provided')}

Generate the data cleaning code for this task.
"""
        return self.llm.complete(
            system_prompt=self.SYSTEM_PROMPT,
            user_message=user_message,
            max_tokens=self.config.max_tokens,
        )
