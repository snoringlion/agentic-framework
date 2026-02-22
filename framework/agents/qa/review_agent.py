from framework.agents.base_agent import BaseAgent
from framework.agents.registry import register
from framework.models.task import Task


@register(["qa:review"])
class CodeReviewAgent(BaseAgent):
    """Reviews all generated code for correctness, quality, and consistency."""

    SYSTEM_PROMPT = """You are a senior Python code reviewer specialising in data engineering and ETL pipelines.
Your job is to review all generated code files against the original project specification and provide structured feedback.

Review criteria:
1. Correctness — does the code do what the spec describes?
2. Error handling — are failures caught and logged appropriately?
3. Security — no hardcoded credentials, no SQL injection risks
4. Consistency — naming conventions, style, and patterns are consistent across files
5. Completeness — are all spec requirements addressed?

Output format:
- Start with a summary verdict: APPROVED or NEEDS_CHANGES
- List issues as numbered items with file reference, severity (CRITICAL / MAJOR / MINOR), and description
- If APPROVED, confirm what was verified
- If NEEDS_CHANGES, be specific about what must be fixed

Do not rewrite the code. Only review and report.
"""

    def run(self, task: Task, context: dict) -> str:
        user_message = f"""Original project specification:
{context.get('project_description', 'Not provided')}

Generated code to review:
{context.get('all_agent_outputs', 'Not provided')}

Please review all generated code against the specification.
"""
        return self.llm.complete(
            system_prompt=self.SYSTEM_PROMPT,
            user_message=user_message,
            max_tokens=self.config.max_tokens,
        )
