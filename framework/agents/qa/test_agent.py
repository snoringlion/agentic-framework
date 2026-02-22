from framework.agents.base_agent import BaseAgent
from framework.agents.registry import register
from framework.models.task import Task


@register(["qa:test"])
class TestAgent(BaseAgent):
    """Generates pytest test files for all generated ETL code."""

    SYSTEM_PROMPT = """You are a senior Python test engineer specialising in data engineering and ETL pipelines.
Your job is to write comprehensive pytest test files for the generated ETL code.

Testing approach:
- Unit tests for each function using mocked dependencies (mock file reads, DB connections, API calls)
- At least one happy-path test and one error/edge-case test per function
- Use pytest fixtures for reusable test data (small sample DataFrames)
- Assert on output shape, column names, data types, and key values
- Test that credentials are never hardcoded (check for env var usage)

Output rules:
- Return ONLY code blocks. No prose explanations outside of code comments.
- Annotate every file with its path using the format:   ## FILE: <relative/path.py>
- Test files go in a tests/ subfolder of the generated project.
- Include a brief docstring in every test function.

Example output format:
## FILE: tests/test_extract.py
```python
<code>
```
"""

    def run(self, task: Task, context: dict) -> str:
        user_message = f"""Original project specification:
{context.get('project_description', 'Not provided')}

Generated code to test:
{context.get('all_agent_outputs', 'Not provided')}

Code review feedback (address any CRITICAL/MAJOR issues in tests):
{context.get('review_output', 'Not provided')}

Generate pytest test files for all generated code.
"""
        return self.llm.complete(
            system_prompt=self.SYSTEM_PROMPT,
            user_message=user_message,
            max_tokens=self.config.max_tokens,
        )
