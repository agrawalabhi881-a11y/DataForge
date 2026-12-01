"""Dataset exporter module for DataForge.

Provides structured export capabilities for collections of SyntheticRecord
objects into JSON, CSV, and YAML file formats.
"""

import csv
import json
from pathlib import Path
from typing import Any, List, Optional, Sequence, Union
import yaml

from dataforge.common.config import OutputFormat
from dataforge.common.schemas import SyntheticRecord


class DatasetExporter:
    """Exports synthetic datasets to standard serialized file formats.

    Supports JSON, CSV, and YAML, ensuring complex nested metadata
    dictionaries are serialized accurately and consistently.
    """

    @staticmethod
    def _resolve_format(
        output_format: Optional[Union[OutputFormat, str]],
        filepath: Path,
    ) -> OutputFormat:
        """Resolve the target output format from the explicit argument or file extension."""
        if output_format is not None:
            try:
                return OutputFormat(output_format)
            except ValueError:
                valid = [f.value for f in OutputFormat]
                raise ValueError(
                    f"Unsupported output format '{output_format}'. Supported formats: {valid}"
                )

        suffix = filepath.suffix.lower().lstrip(".")
        if suffix == "yml":
            suffix = "yaml"

        try:
            return OutputFormat(suffix)
        except ValueError:
            valid = [f.value for f in OutputFormat]
            raise ValueError(
                f"Could not infer valid output format from extension '{filepath.suffix}'. "
                f"Supported formats: {valid}"
            )

    def export(
        self,
        records: Sequence[Any],
        filepath: Union[str, Path],
        output_format: Optional[Union[OutputFormat, str]] = None,
    ) -> Path:
        """Export a collection of SyntheticRecord instances to a specified file.

        Args:
            records: Sequence of SyntheticRecord instances to export.
            filepath: Destination file path.
            output_format: Optional explicit output format (JSON, CSV, YAML).
                           If None, the format is inferred from the file extension.

        Returns:
            The Path object of the saved file.

        Raises:
            ValueError: If records is empty, contains invalid items, or format is unsupported.
        """
        if not records or len(records) == 0:
            raise ValueError("Cannot export an empty dataset. Provide at least one SyntheticRecord.")

        for idx, r in enumerate(records):
            if not isinstance(r, SyntheticRecord):
                raise ValueError(
                    f"Expected SyntheticRecord instance at index {idx}, got {type(r).__name__}."
                )

        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)

        resolved_fmt = self._resolve_format(output_format, path)

        if resolved_fmt == OutputFormat.JSON:
            self._export_json(records, path)
        elif resolved_fmt == OutputFormat.CSV:
            self._export_csv(records, path)
        elif resolved_fmt == OutputFormat.YAML:
            self._export_yaml(records, path)

        return path

    def _export_json(self, records: Sequence[SyntheticRecord], path: Path) -> None:
        """Serialize records to formatted JSON."""
        data = [r.model_dump(mode="json") for r in records]
        with path.open("w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, default=str)

    def _export_yaml(self, records: Sequence[SyntheticRecord], path: Path) -> None:
        """Serialize records to clean YAML."""
        data = [r.model_dump(mode="json") for r in records]
        with path.open("w", encoding="utf-8") as f:
            yaml.safe_dump(data, f, sort_keys=False, default_flow_style=False)

    def _export_csv(self, records: Sequence[SyntheticRecord], path: Path) -> None:
        """Serialize records to tabular CSV, serializing nested metadata as JSON strings."""
        fieldnames = ["record_id", "data_type", "label", "generation_method", "metadata"]
        with path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for r in records:
                writer.writerow({
                    "record_id": r.record_id,
                    "data_type": str(r.data_type),
                    "label": r.label,
                    "generation_method": str(r.generation_method),
                    "metadata": json.dumps(r.metadata, default=str),
                })
