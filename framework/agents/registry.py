"""
Agent registry.

Every agent class advertises what it can handle via the @register decorator.
The Master Agent resolves capability tags to agent classes at runtime.

Adding a new agent:
    1. Create a class in the appropriate agents/<phase>/ subfolder
    2. Inherit from BaseAgent
    3. Decorate with @register(["capability:tag", ...])
    4. Import the module in agents/<phase>/__init__.py

Capability tag convention:
    <phase>:<subtype>:<detail>
    e.g.  extract:file:csv
          transform:clean
          load:database:sql
          qa:review
          qa:test
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from framework.agents.base_agent import BaseAgent

_REGISTRY: dict[str, type["BaseAgent"]] = {}


def register(capabilities: list[str]):
    """
    Class decorator that registers an agent under one or more capability tags.

    Example:
        @register(["extract:file:csv", "extract:file:tsv"])
        class CsvExtractionAgent(BaseAgent):
            ...
    """
    def decorator(cls: type["BaseAgent"]) -> type["BaseAgent"]:
        for cap in capabilities:
            if cap in _REGISTRY:
                raise ValueError(
                    f"Capability '{cap}' is already registered to "
                    f"{_REGISTRY[cap].__name__}. "
                    f"Cannot also register {cls.__name__}."
                )
            _REGISTRY[cap] = cls
        return cls

    return decorator


def get_agent_for(capability: str) -> type["BaseAgent"]:
    """
    Return the agent class registered for the given capability tag.

    Falls back to progressively shorter prefixes if an exact match is not found.
    e.g. 'extract:file:csv' → tries 'extract:file:csv', then 'extract:file', then 'extract'
    """
    parts = capability.split(":")
    for i in range(len(parts), 0, -1):
        tag = ":".join(parts[:i])
        if tag in _REGISTRY:
            return _REGISTRY[tag]

    available = sorted(_REGISTRY.keys())
    raise KeyError(
        f"No agent registered for capability '{capability}'. "
        f"Registered capabilities: {available}"
    )


def list_capabilities() -> list[str]:
    """Return all registered capability tags, sorted."""
    return sorted(_REGISTRY.keys())
