"""
CLI entry point for the agentic-framework.

Usage:
    python main.py --spec specs/example_etl.yaml
    python main.py --spec specs/example_etl.yaml --config config.yaml --output-dir .
"""

import argparse
import sys

from framework.core.pipeline_runner import run_pipeline
from framework.models.pipeline import PipelineStatus


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the agentic ETL code generation pipeline.",
    )
    parser.add_argument(
        "--spec",
        required=True,
        help="Path to the YAML project spec file",
    )
    parser.add_argument(
        "--config",
        default="config.yaml",
        help="Path to model config YAML (default: config.yaml)",
    )
    parser.add_argument(
        "--output-dir",
        default=".",
        help="Root directory for generated project output (default: current directory)",
    )
    args = parser.parse_args()

    state = run_pipeline(
        spec_path=args.spec,
        config_path=args.config,
        output_dir=args.output_dir,
    )

    sys.exit(0 if state.status == PipelineStatus.COMPLETED else 1)


if __name__ == "__main__":
    main()
