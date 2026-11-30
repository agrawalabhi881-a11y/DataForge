"""Tests for DatasetExporter."""

import csv
import json
from pathlib import Path
import pytest
import yaml

from dataforge.common.config import OutputFormat
from dataforge.common.exporter import DatasetExporter
from dataforge.common.schemas import DataType, GenerationMethod, SyntheticRecord
from dataforge.generators.phishing import PhishingGenerator


class TestDatasetExporter:
    """Test suite for DatasetExporter format serialization, nested metadata, and error handling."""

    @pytest.fixture
    def sample_records(self) -> list:
        """Fixture providing a list of reproducible SyntheticRecord instances."""
        generator = PhishingGenerator(seed=42)
        return generator.generate_batch(count=3)

    def test_export_to_json(self, tmp_path: Path, sample_records: list) -> None:
        """Exports records to valid formatted JSON file."""
        exporter = DatasetExporter()
        out_file = tmp_path / "output.json"

        saved_path = exporter.export(sample_records, out_file)
        assert saved_path.exists()

        content = json.loads(saved_path.read_text(encoding="utf-8"))
        assert isinstance(content, list)
        assert len(content) == 3
        assert content[0]["record_id"] == sample_records[0].record_id
        assert "url" in content[0]["metadata"]

    def test_export_to_yaml(self, tmp_path: Path, sample_records: list) -> None:
        """Exports records to valid YAML file."""
        exporter = DatasetExporter()
        out_file = tmp_path / "output.yaml"

        saved_path = exporter.export(sample_records, out_file)
        assert saved_path.exists()

        content = yaml.safe_load(saved_path.read_text(encoding="utf-8"))
        assert isinstance(content, list)
        assert len(content) == 3
        assert content[1]["record_id"] == sample_records[1].record_id

    def test_export_to_yaml_yml_suffix(self, tmp_path: Path, sample_records: list) -> None:
        """Auto-detects YAML format when extension is .yml."""
        exporter = DatasetExporter()
        out_file = tmp_path / "output.yml"

        saved_path = exporter.export(sample_records, out_file)
        assert saved_path.exists()

        content = yaml.safe_load(saved_path.read_text(encoding="utf-8"))
        assert len(content) == 3

    def test_export_to_csv(self, tmp_path: Path, sample_records: list) -> None:
        """Exports records to CSV, serializing nested metadata accurately into JSON."""
        exporter = DatasetExporter()
        out_file = tmp_path / "output.csv"

        saved_path = exporter.export(sample_records, out_file)
        assert saved_path.exists()

        with saved_path.open("r", encoding="utf-8") as f:
            reader = list(csv.DictReader(f))

        assert len(reader) == 3
        assert list(reader[0].keys()) == ["record_id", "data_type", "label", "generation_method", "metadata"]

        # Verify nested metadata decodes back accurately
        first_meta = json.loads(reader[0]["metadata"])
        assert isinstance(first_meta, dict)
        assert first_meta["url"] == sample_records[0].metadata["url"]

    def test_explicit_format_override(self, tmp_path: Path, sample_records: list) -> None:
        """Explicitly passed output_format overrides extension inference."""
        exporter = DatasetExporter()
        out_file = tmp_path / "output.data"  # Ambiguous extension

        saved_path = exporter.export(sample_records, out_file, output_format=OutputFormat.JSON)
        assert saved_path.exists()

        content = json.loads(saved_path.read_text(encoding="utf-8"))
        assert len(content) == 3

    def test_export_empty_dataset_raises_value_error(self, tmp_path: Path) -> None:
        """Attempting to export an empty list raises ValueError."""
        exporter = DatasetExporter()
        with pytest.raises(ValueError, match="Cannot export an empty dataset"):
            exporter.export([], tmp_path / "empty.json")

    def test_export_non_synthetic_record_raises_value_error(self, tmp_path: Path) -> None:
        """Datasets containing non-SyntheticRecord items raise ValueError."""
        exporter = DatasetExporter()
        with pytest.raises(ValueError, match="Expected SyntheticRecord instance at index 0"):
            exporter.export([{"invalid": "item"}], tmp_path / "test.json")

    def test_unsupported_format_raises_value_error(self, tmp_path: Path, sample_records: list) -> None:
        """Unrecognized output formats or extensions raise ValueError."""
        exporter = DatasetExporter()

        with pytest.raises(ValueError, match="Could not infer valid output format"):
            exporter.export(sample_records, tmp_path / "output.parquet")

        with pytest.raises(ValueError, match="Unsupported output format"):
            exporter.export(sample_records, tmp_path / "output.json", output_format="xml_format")

    def test_nested_metadata_roundtrip(self, tmp_path: Path) -> None:
        """Complex nested metadata (lists, sub-dicts, numbers, booleans) serializes cleanly."""
        complex_record = SyntheticRecord(
            record_id="complex-01",
            data_type=DataType.ATTACK_LOGS,
            label="malicious",
            generation_method=GenerationMethod.RULE_BASED,
            metadata={
                "tactics": ["initial_access", "privilege_escalation"],
                "network": {"port": 443, "flags": ["SYN", "ACK"]},
                "score": 0.95,
                "flagged": True,
            },
        )

        exporter = DatasetExporter()
        json_path = exporter.export([complex_record], tmp_path / "complex.json")
        csv_path = exporter.export([complex_record], tmp_path / "complex.csv")

        # JSON roundtrip
        json_data = json.loads(json_path.read_text(encoding="utf-8"))[0]
        assert json_data["metadata"]["tactics"] == ["initial_access", "privilege_escalation"]
        assert json_data["metadata"]["network"]["port"] == 443

        # CSV roundtrip
        with csv_path.open("r", encoding="utf-8") as f:
            csv_row = list(csv.DictReader(f))[0]
        csv_meta = json.loads(csv_row["metadata"])
        assert csv_meta["tactics"] == ["initial_access", "privilege_escalation"]
        assert csv_meta["score"] == 0.95
