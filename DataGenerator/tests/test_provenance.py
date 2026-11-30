"""Tests for ProvenanceTracker and ProvenanceEntry."""

import json
from pathlib import Path
import pytest

from dataforge.common.schemas import DataType, GenerationMethod, SyntheticRecord
from dataforge.generators.phishing import PhishingGenerator
from dataforge.provenance.tracker import ProvenanceEntry, ProvenanceTracker


class TestProvenanceTracker:
    """Test suite for ProvenanceTracker registration, querying, and JSON export."""

    def test_record_single_entry(self) -> None:
        """Recording provenance stores all mandatory lineage metadata fields."""
        tracker = ProvenanceTracker()
        generator = PhishingGenerator(seed=123)
        record = generator.generate(label="benign")

        config = {"label": "benign", "format": "url"}
        entry = tracker.record(
            record=record,
            generator_name="PhishingGenerator",
            seed=123,
            configuration=config,
        )

        assert isinstance(entry, ProvenanceEntry)
        assert entry.record_id == record.record_id
        assert entry.data_type == str(DataType.PHISHING)
        assert entry.generation_method == str(GenerationMethod.RULE_BASED)
        assert entry.generator_name == "PhishingGenerator"
        assert entry.random_seed == 123
        assert entry.generation_configuration == config
        assert len(tracker) == 1

    def test_get_entry_by_id(self) -> None:
        """Stored provenance can be retrieved by record_id."""
        tracker = ProvenanceTracker()
        record = SyntheticRecord(
            record_id="prov-test-01",
            data_type=DataType.CODE,
            label="secure",
            generation_method=GenerationMethod.RULE_BASED,
        )

        tracker.record(record, generator_name="CodeGenerator")
        retrieved = tracker.get("prov-test-01")

        assert retrieved.record_id == "prov-test-01"
        assert retrieved.generator_name == "CodeGenerator"
        assert tracker.has("prov-test-01") is True
        assert tracker.has("non-existent-id") is False

    def test_get_missing_id_raises_key_error(self) -> None:
        """Querying a non-existent record_id raises KeyError."""
        tracker = ProvenanceTracker()
        with pytest.raises(KeyError, match="No provenance entry found for record_id 'missing-id'"):
            tracker.get("missing-id")

    @pytest.mark.parametrize("blank_id", ["", "   "])
    def test_get_empty_id_raises_value_error(self, blank_id: str) -> None:
        """Blank or empty record_id raises ValueError."""
        tracker = ProvenanceTracker()
        with pytest.raises(ValueError, match="record_id cannot be empty or whitespace"):
            tracker.get(blank_id)

    def test_record_non_synthetic_record_raises_type_error(self) -> None:
        """Attempting to track non-SyntheticRecord types raises TypeError."""
        tracker = ProvenanceTracker()
        with pytest.raises(TypeError, match="Expected SyntheticRecord instance"):
            tracker.record({"record_id": "bad"}, generator_name="TestGen")

    @pytest.mark.parametrize("blank_name", ["", "   "])
    def test_record_empty_generator_name_raises_value_error(self, blank_name: str) -> None:
        """Blank or empty generator_name raises ValueError."""
        tracker = ProvenanceTracker()
        record = PhishingGenerator().generate()
        with pytest.raises(ValueError, match="generator_name cannot be empty or whitespace"):
            tracker.record(record, generator_name=blank_name)

    def test_record_batch(self) -> None:
        """record_batch registers multiple records under common settings."""
        tracker = ProvenanceTracker()
        generator = PhishingGenerator(seed=42)
        records = generator.generate_batch(count=4)

        entries = tracker.record_batch(
            records=records,
            generator_name="PhishingGenerator",
            seed=42,
            configuration={"batch_size": 4},
        )

        assert len(entries) == 4
        assert len(tracker) == 4
        for r in records:
            assert tracker.has(r.record_id) is True

    def test_export_json_string(self) -> None:
        """export_json returns a valid JSON array of provenance dictionaries."""
        tracker = ProvenanceTracker()
        record = PhishingGenerator().generate()
        tracker.record(record, generator_name="PhishingGenerator", seed=99)

        json_str = tracker.export_json()
        assert isinstance(json_str, str)

        parsed = json.loads(json_str)
        assert isinstance(parsed, list)
        assert len(parsed) == 1
        assert parsed[0]["record_id"] == record.record_id
        assert parsed[0]["random_seed"] == 99

    def test_export_json_to_file(self, tmp_path: Path) -> None:
        """export_json writes formatted JSON output to disk."""
        tracker = ProvenanceTracker()
        record = PhishingGenerator().generate()
        tracker.record(record, generator_name="PhishingGenerator", seed=777)

        output_file = tmp_path / "metadata" / "provenance.json"
        json_str = tracker.export_json(filepath=str(output_file))

        assert output_file.exists()
        file_content = output_file.read_text(encoding="utf-8")
        assert file_content == json_str

    def test_custom_timestamp_parameter(self) -> None:
        """Custom ISO timestamps can be explicitly supplied."""
        tracker = ProvenanceTracker()
        record = PhishingGenerator().generate()
        custom_ts = "2026-11-19T08:30:00+00:00"

        entry = tracker.record(
            record=record,
            generator_name="PhishingGenerator",
            timestamp=custom_ts,
        )
        assert entry.generation_timestamp == custom_ts
