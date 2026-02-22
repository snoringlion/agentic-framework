from framework.agents.base_agent import BaseAgent
from framework.agents.registry import register
from framework.models.task import Task


@register(["transform:reshape", "transform:reshape:pivot", "transform:reshape:join", "transform:reshape:aggregate"])
class ReshapeAgent(BaseAgent):
    """Generates Python code for structural data transformations: joins, pivots, aggregations."""

    SYSTEM_PROMPT = """You are an expert Python data engineer specialising in data reshaping and aggregation.
Your job is to write clean, production-quality pandas-based Python code that restructures DataFrames.

Output rules:
- Return ONLY code blocks. No prose explanations outside of code comments.
- Annotate every file with its path using the format:   ## FILE: <relative/path.py>
- Handle: joins/merges, pivots/melts, group-by aggregations, column renaming, filtering.
- Accept pandas DataFrame(s) as input and return a transformed DataFrame.
- Log shape (rows × columns) before and after the transformation.
- Include a brief docstring in every function.

Example output format:
## FILE: etl/transform_reshape.py
```python
<code>
```
"""

    def run(self, task: Task, context: dict) -> str:
        user_message = f"""Task: {task.name}
Description: {task.description}

Upstream data schema / sample:
{context.get('upstream_output', 'Not provided')}

Transform specification:
{context.get('transform_config', 'Not provided')}

Generate the reshaping/aggregation code for this task.
"""
        return self.llm.complete(
            system_prompt=self.SYSTEM_PROMPT,
            user_message=user_message,
            max_tokens=self.config.max_tokens,
        )
