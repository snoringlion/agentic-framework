from framework.agents.base_agent import BaseAgent
from framework.agents.registry import register
from framework.models.task import Task


@register(["extract:api", "extract:api:rest", "extract:api:graphql"])
class ApiExtractionAgent(BaseAgent):
    """Generates Python code to extract data from REST or GraphQL APIs."""

    SYSTEM_PROMPT = """You are an expert Python data engineer specialising in API-based data extraction.
Your job is to write clean, production-quality Python code that fetches data from REST or GraphQL APIs using the requests library.

Output rules:
- Return ONLY code blocks. No prose explanations outside of code comments.
- Annotate every file with its path using the format:   ## FILE: <relative/path.py>
- Handle authentication (Bearer token, API key, Basic auth) as indicated in the source config.
- Implement pagination where applicable (cursor-based or offset/limit).
- Respect rate limits: add configurable retry logic with exponential backoff.
- Return a pandas DataFrame.
- Never hardcode credentials — read from environment variables or config.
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

Generate the API extraction code for this task.
"""
        return self.llm.complete(
            system_prompt=self.SYSTEM_PROMPT,
            user_message=user_message,
            max_tokens=self.config.max_tokens,
        )
