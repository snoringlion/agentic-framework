from pydantic import BaseModel, Field


# Valid phase names — used to look up model config in config.yaml
AGENT_PHASES = {"master", "extraction", "transform", "load", "code_review", "test"}


class AgentConfig(BaseModel):
    name: str = Field(description="Human-readable agent name used in log output")
    phase: str = Field(description="Pipeline phase this agent belongs to (maps to model config key)")
    model: str = Field(description="litellm model string, e.g. 'anthropic/claude-3-5-sonnet-20241022'")
    max_tokens: int = 4096
