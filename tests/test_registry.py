import pytest
import framework.agents  # noqa: F401 — triggers all @register decorators
from framework.agents.registry import get_agent_for, list_capabilities, _REGISTRY


def test_all_expected_capabilities_registered():
    caps = list_capabilities()
    expected = [
        "extract:file:csv",
        "extract:database",
        "extract:api",
        "transform:clean",
        "transform:reshape",
        "transform:algorithm",
        "load:file",
        "load:database",
        "load:api",
        "qa:review",
        "qa:test",
    ]
    for cap in expected:
        assert cap in caps, f"Expected capability '{cap}' not registered"


def test_exact_capability_lookup():
    agent_class = get_agent_for("extract:file:csv")
    assert agent_class.__name__ == "CsvExtractionAgent"


def test_prefix_fallback_lookup():
    # 'extract:file:unknown' should fall back to 'extract:file' → CsvExtractionAgent
    agent_class = get_agent_for("extract:file:unknown_format")
    assert agent_class.__name__ == "CsvExtractionAgent"


def test_unknown_capability_raises():
    with pytest.raises(KeyError, match="No agent registered"):
        get_agent_for("unknown:totally:made:up")


def test_duplicate_registration_raises():
    from framework.agents.registry import register
    from framework.agents.base_agent import BaseAgent
    from framework.models.task import Task

    # Pick a tag that is not yet registered
    tag = "test:duplicate:sentinel"

    @register([tag])
    class AgentA(BaseAgent):
        def run(self, task: Task, context: dict) -> str:
            return ""

    with pytest.raises(ValueError, match="already registered"):
        @register([tag])
        class AgentB(BaseAgent):
            def run(self, task: Task, context: dict) -> str:
                return ""

    # Clean up so other tests are not affected
    del _REGISTRY[tag]
