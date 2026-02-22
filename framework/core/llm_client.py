from typing import Any

import litellm

from framework.logging.logger import get_logger

logger = get_logger("llm_client")

# Suppress litellm's own verbose logging
litellm.suppress_debug_info = True


class LLMClient:
    """
    Thin wrapper around litellm.completion.

    Provides a simple complete() interface and logs token usage after each call.
    The model string follows litellm conventions: 'anthropic/claude-3-5-sonnet-20241022',
    'openai/gpt-4o', 'azure/gpt-4', etc.
    """

    def __init__(self, model: str, project: str | None = None):
        self.model = model
        self.project = project

    def complete(
        self,
        system_prompt: str,
        user_message: str,
        **kwargs: Any,
    ) -> str:
        """
        Send a single system + user turn to the LLM and return the text response.

        Additional litellm kwargs (temperature, max_tokens, etc.) are forwarded as-is.
        """
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ]

        response = litellm.completion(
            model=self.model,
            messages=messages,
            **kwargs,
        )

        content = response.choices[0].message.content or ""

        usage = getattr(response, "usage", None)
        if usage:
            logger.debug(
                "LLM call complete",
                extra={
                    "agent": "llm_client",
                    "project": self.project,
                    "task_id": kwargs.get("task_id"),
                },
            )
            logger.debug(
                f"Tokens — prompt: {usage.prompt_tokens}, "
                f"completion: {usage.completion_tokens}, "
                f"total: {usage.total_tokens}",
                extra={"agent": "llm_client", "project": self.project},
            )

        return content
