"""
Pipeline Runner — top-level entry point for a pipeline execution.

Loads the spec and model config, wires up the Master Agent, runs the pipeline,
then extracts all generated files from agent outputs and writes them to disk.
"""

import re
from pathlib import Path
from typing import Any

import yaml

from framework.core.llm_client import LLMClient
from framework.core.master_agent import MasterAgent
from framework.logging.logger import get_logger
from framework.models.pipeline import PipelineState, PipelineStatus
from framework.spec.parser import load_spec

# Matches:  ## FILE: some/path.py  followed by a fenced code block
_FILE_BLOCK_PATTERN = re.compile(
    r"##\s*FILE:\s*(?P<path>[^\n]+)\n```(?:\w+)?\n(?P<code>.*?)```",
    re.DOTALL,
)


def run_pipeline(
    spec_path: str | Path,
    config_path: str | Path = "config.yaml",
    output_dir: str | Path = ".",
) -> PipelineState:
    """
    Execute the full agent pipeline for a project spec.

    Args:
        spec_path:   Path to the YAML project spec file.
        config_path: Path to config.yaml with model settings.
        output_dir:  Root directory where the generated project folder will be created.

    Returns:
        The final PipelineState after all agents have run.
    """
    spec = load_spec(spec_path)
    model_config = _load_model_config(config_path)
    project_name = spec["project"]["name"]

    log = get_logger("pipeline_runner", project=project_name)
    log.info(f"Starting pipeline for project: {project_name}")

    output_root = Path(output_dir) / project_name
    output_root.mkdir(parents=True, exist_ok=True)
    log.info(f"Output directory: {output_root}")

    state = PipelineState(
        project_name=project_name,
        spec=spec,
        output_dir=output_root,
    )

    master_model = (
        model_config.get("agents", {}).get("master")
        or model_config.get("default", "anthropic/claude-3-5-sonnet-20241022")
    )
    llm_client = LLMClient(model=master_model, project=project_name)
    master = MasterAgent(llm_client=llm_client, model_config=model_config)

    state = master.run(state)

    _write_generated_files(state, output_root, log)

    if state.status == PipelineStatus.COMPLETED:
        log.info(f"Pipeline complete. Generated files written to: {output_root}")
    else:
        log.error("Pipeline finished with one or more failures. Check logs above.")

    return state


def _load_model_config(config_path: str | Path) -> dict[str, Any]:
    path = Path(config_path)
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return data.get("models", data)


def _write_generated_files(state: PipelineState, output_root: Path, log) -> None:
    """
    Parse ## FILE: annotations from all agent outputs and write each file to disk.
    """
    written: list[Path] = []

    for task in state.tasks:
        if not task.output:
            continue
        for match in _FILE_BLOCK_PATTERN.finditer(task.output):
            relative_path = match.group("path").strip()
            code = match.group("code")
            target = output_root / relative_path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(code, encoding="utf-8")
            written.append(target)
            log.info(f"Written: {target.relative_to(output_root.parent)}")

    if not written:
        log.warning("No ## FILE: annotations found in agent outputs — no files written.")
