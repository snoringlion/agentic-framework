import os
import pytest
from pathlib import Path
from framework.spec.parser import load_spec


@pytest.fixture
def tmp_spec(tmp_path):
    """Helper to write a spec file and return its path."""
    def _write(content: str) -> Path:
        p = tmp_path / "spec.yaml"
        p.write_text(content, encoding="utf-8")
        return p
    return _write


def test_load_valid_spec(tmp_spec):
    path = tmp_spec("""
project:
  name: test-etl
  description: A test pipeline
connections:
  source:
    type: file
""")
    spec = load_spec(path)
    assert spec["project"]["name"] == "test-etl"


def test_missing_project_name_raises(tmp_spec):
    path = tmp_spec("""
project:
  description: Missing name
""")
    with pytest.raises(ValueError, match="project.name"):
        load_spec(path)


def test_missing_description_raises(tmp_spec):
    path = tmp_spec("""
project:
  name: test-etl
""")
    with pytest.raises(ValueError, match="project.description"):
        load_spec(path)


def test_env_var_resolution(tmp_spec, monkeypatch):
    monkeypatch.setenv("DB_URL", "postgresql://user:pass@localhost/db")
    path = tmp_spec("""
project:
  name: test-etl
  description: Test
connections:
  target:
    connection_string: "${DB_URL}"
""")
    spec = load_spec(path)
    assert spec["connections"]["target"]["connection_string"] == "postgresql://user:pass@localhost/db"


def test_missing_env_var_raises(tmp_spec):
    path = tmp_spec("""
project:
  name: test-etl
  description: Test
connections:
  target:
    connection_string: "${UNDEFINED_VAR_XYZ}"
""")
    with pytest.raises(EnvironmentError, match="UNDEFINED_VAR_XYZ"):
        load_spec(path)


def test_file_not_found_raises():
    with pytest.raises(FileNotFoundError):
        load_spec("/nonexistent/path/spec.yaml")
