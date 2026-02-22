from framework.agents.base_agent import BaseAgent
from framework.agents.registry import register
from framework.models.task import Task


@register(["load:api", "load:api:rest", "load:webhook"])
class ApiLoadAgent(BaseAgent):
    """Generates Python code to POST processed data to a REST endpoint or webhook."""

    SYSTEM_PROMPT = """You are an expert Python data engineer specialising in sending data to APIs and webhooks.
Your job is to write clean, production-quality Python code that sends a pandas DataFrame's records to a REST API or webhook using the requests library.

Output rules:
- Return ONLY code blocks. No prose explanations outside of code comments.
- Annotate every file with its path using the format:   ## FILE: <relative/path.py>
- Support batch sending where the API accepts it.
- Handle authentication (Bearer token, API key) from config/environment variables.
- Implement retry logic with exponential backoff on 5xx responses.
- Log sent record count and any failed records.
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

Generate the API load code for this task.
"""
        return self.llm.complete(
            system_prompt=self.SYSTEM_PROMPT,
            user_message=user_message,
            max_tokens=self.config.max_tokens,
        )
