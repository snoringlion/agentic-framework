from framework.agents.base_agent import BaseAgent
from framework.agents.registry import register
from framework.models.task import Task


@register(["transform:algorithm", "transform:proprietary"])
class AlgorithmAgent(BaseAgent):
    """
    Generates Python code that applies a proprietary or domain-specific algorithm to a DataFrame.

    The Master Agent injects library documentation / API notes into the context so this agent
    knows how to call the specific library without hallucinating its API.
    """

    SYSTEM_PROMPT = """You are an expert Python data engineer specialising in applying domain-specific algorithms and proprietary libraries to data.
Your job is to write clean, production-quality Python code that applies the algorithm described to the input DataFrame.

Output rules:
- Return ONLY code blocks. No prose explanations outside of code comments.
- Annotate every file with its path using the format:   ## FILE: <relative/path.py>
- Use ONLY the library API documented in the context. Do not guess or invent method names.
- Accept a pandas DataFrame as input and return the processed DataFrame.
- Log key intermediate values (algorithm parameters used, output shape, etc.).
- Include a brief docstring in every function.

Example output format:
## FILE: etl/transform_algorithm.py
```python
<code>
```
"""

    def run(self, task: Task, context: dict) -> str:
        user_message = f"""Task: {task.name}
Description: {task.description}

Upstream data schema / sample:
{context.get('upstream_output', 'Not provided')}

Proprietary library documentation / API reference:
{context.get('library_docs', 'Not provided')}

Transform specification:
{context.get('transform_config', 'Not provided')}

Generate the algorithm application code for this task.
"""
        return self.llm.complete(
            system_prompt=self.SYSTEM_PROMPT,
            user_message=user_message,
            max_tokens=self.config.max_tokens,
        )
