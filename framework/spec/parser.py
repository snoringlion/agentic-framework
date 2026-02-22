import os
import re
from pathlib import Path
from typing import Any

import yaml


_ENV_VAR_PATTERN = re.compile(r"\$\{([^}]+)\}")


def load_spec(path: str | Path) -> dict[str, Any]:
    """
    Load and validate a YAML project spec file.

    Resolves ${ENV_VAR} references in string values.
    Raises ValueError if required fields are missing.
    """
    spec_path = Path(path)
    if not spec_path.exists():
        raise FileNotFoundError(f"Spec file not found: {spec_path}")

    with spec_path.open("r", encoding="utf-8") as f:
        spec = yaml.safe_load(f)

    _validate(spec, spec_path)
    spec = _resolve_env_vars(spec)
    return spec


def _validate(spec: dict, path: Path) -> None:
    if not isinstance(spec, dict):
        raise ValueError(f"{path}: spec must be a YAML mapping at the top level")

    project = spec.get("project")
    if not project:
        raise ValueError(f"{path}: missing required field 'project'")
    if not project.get("name"):
        raise ValueError(f"{path}: missing required field 'project.name'")
    if not project.get("description"):
        raise ValueError(f"{path}: missing required field 'project.description'")


def _resolve_env_vars(obj: Any) -> Any:
    """Recursively resolve ${VAR} references in string values."""
    if isinstance(obj, str):
        def replacer(match: re.Match) -> str:
            var_name = match.group(1)
            value = os.environ.get(var_name)
            if value is None:
                raise EnvironmentError(
                    f"Environment variable '{var_name}' referenced in spec is not set"
                )
            return value

        return _ENV_VAR_PATTERN.sub(replacer, obj)

    if isinstance(obj, dict):
        return {k: _resolve_env_vars(v) for k, v in obj.items()}

    if isinstance(obj, list):
        return [_resolve_env_vars(item) for item in obj]

    return obj
