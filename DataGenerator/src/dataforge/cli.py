"""Command-line interface (CLI) for DataForge.

Enables generation, validation, privacy evaluation, and provenance tracking
of synthetic cybersecurity datasets from the terminal.
"""

import argparse
import sys
from typing import Optional, Sequence

from dataforge.common.config import load_config
from dataforge.common.exporter import DatasetExporter
from dataforge.common.schemas import DataType
from dataforge.pipelines.pipeline import DataForgePipeline, PipelineResult


def create_parser() -> argparse.ArgumentParser:
    """Construct the command-line argument parser for DataForge."""
    parser = argparse.ArgumentParser(
        prog="dataforge",
        description="DataForge: Synthetic Cybersecurity Data Generation Engine",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )

    parser.add_argument(
        "--version",
        action="version",
        version="DataForge 0.1.0",
    )

    valid_types = [t.value for t in DataType]

    parser.add_argument(
        "data_type",
        nargs="?",
        choices=valid_types,
        help=f"Domain of synthetic data to generate ({', '.join(valid_types)})",
    )
    parser.add_argument(
        "-t",
        "--type",
        dest="data_type_flag",
        choices=valid_types,
        help="Alternative flag to specify target data type",
    )
    parser.add_argument(
        "-n",
        "--count",
        type=int,
        default=5,
        help="Number of records to generate (must be >= 1)",
    )
    parser.add_argument(
        "-s",
        "--seed",
        type=int,
        default=None,
        help="Optional random seed for reproducible generation",
    )
    parser.add_argument(
        "-c",
        "--config",
        type=str,
        default=None,
        help="Path to YAML configuration file (e.g. configs/default.yaml)",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=str,
        default=None,
        help="Optional destination path to export dataset (JSON, CSV, or YAML)",
    )

    return parser


def format_cli_output(result: PipelineResult) -> str:
    """Format the PipelineResult into a clean, human-readable terminal summary."""
    val = result.validation_report
    priv = result.privacy_report

    status_str = "VALID (Passed all checks)" if val.is_valid else f"INVALID ({len(val.errors)} errors)"
    privacy_status = "SAFE" if priv.privacy_score >= 0.8 else "REVIEW REQUIRED"

    lines = [
        "=" * 60,
        " DataForge - Synthetic Data Generation Report",
        "=" * 60,
        f"Data Type:         {result.data_type}",
        f"Records Requested: {result.requested_count}",
        f"Records Generated: {len(result.records)}",
        f"Random Seed:       {result.metadata.get('seed')}",
        "",
        "--- Validation Audit ---",
        f"Validation Status: {status_str}",
        f"Valid Records:     {val.valid_records} / {val.total_records}",
        f"Invalid Records:   {val.invalid_records}",
    ]

    if val.errors:
        lines.append(f"Validation Errors: {val.errors[:3]}")

    lines.extend([
        "",
        "--- Privacy Audit ---",
        f"Privacy Score:     {priv.privacy_score:.2f} / 1.00 ({privacy_status})",
        f"Duplicate IDs:     {priv.duplicate_ids}",
        f"Duplicate Payloads:{priv.duplicate_records}",
    ])

    if priv.privacy_warnings:
        lines.append(f"Privacy Warnings:  {priv.privacy_warnings}")

    lines.extend([
        "",
        "--- Sample Generated Record ---",
    ])

    if result.records:
        sample = result.records[0]
        lines.append(f"ID:        {sample.record_id}")
        lines.append(f"Label:     {sample.label}")
        lines.append(f"Method:    {sample.generation_method}")
        lines.append(f"Metadata:  {sample.metadata}")

    lines.append("=" * 60)
    return "\n".join(lines)


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Entry point for the DataForge CLI.

    Args:
        argv: Command-line arguments. If None, sys.argv[1:] is used.

    Returns:
        Exit code: 0 on success, non-zero on error.
    """
    parser = create_parser()
    args = parser.parse_args(argv)

    data_type = args.data_type_flag or args.data_type
    count = args.count
    seed = args.seed

    # Load from config if specified
    if args.config:
        try:
            cfg = load_config(args.config)
            if not data_type:
                data_type = cfg.data_type.value
            # Use config count if user didn't explicitly override default on CLI
            if argv is not None and not any(arg in argv for arg in ("-n", "--count")):
                count = cfg.count
            elif argv is None and not any(arg in sys.argv for arg in ("-n", "--count")):
                count = cfg.count

            if seed is None:
                seed = cfg.random_seed
        except Exception as err:
            sys.stderr.write(f"Configuration Error: {err}\n")
            return 1

    if not data_type:
        sys.stderr.write("Error: data_type is required. Choose from: phishing, attack_logs, code, user_behavior\n")
        parser.print_usage(sys.stderr)
        return 2

    # Validate count
    if count < 1:
        sys.stderr.write(f"Error: --count must be at least 1, got {count}.\n")
        return 1

    try:
        pipeline = DataForgePipeline(seed=seed)
        result = pipeline.run(data_type=data_type, count=count)
        print(format_cli_output(result))

        # Handle export if requested
        if args.output:
            exporter = DatasetExporter()
            saved_path = exporter.export(result.records, args.output)
            print(f"\n[Dataset exported successfully to: {saved_path}]")

        return 0 if result.success else 1
    except Exception as exc:
        sys.stderr.write(f"Pipeline Execution Error: {exc}\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())
