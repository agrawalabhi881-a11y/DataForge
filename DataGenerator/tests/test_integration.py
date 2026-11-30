"""End-to-end integration test suite for the DataForge system.

Verifies the end-to-end workflow:
1. Loading YAML configurations.
2. Generating synthetic data across all four cybersecurity domains.
3. Quality and schema validation.
4. Privacy audits (memorization and mode collapse detection).
5. Lineage and provenance recording.
6. ML utility evaluation via TSTR.
7. Exporting to JSON, CSV, and YAML.
8. CLI command execution with configuration loading and export flags.
"""

import csv
import json
from pathlib import Path
import pytest
import yaml

from dataforge.cli import main
from dataforge.common.config import DataForgeConfig, OutputFormat, load_config
from dataforge.common.exporter import DatasetExporter
from dataforge.common.schemas import DataType
from dataforge.evaluation.privacy import PrivacyEvaluator
from dataforge.evaluation.utility import UtilityEvaluator
from dataforge.evaluation.validator import DataValidator
from dataforge.pipelines.pipeline import DataForgePipeline, PipelineResult
from dataforge.provenance.tracker import ProvenanceTracker


class TestDataForgeIntegration:
    """End-to-end integration test suite verifying full system interoperability."""

    def test_yaml_config_to_pipeline_execution(self) -> None:
        """Loads configs/default.yaml and executes pipeline through run_from_config."""
        config_path = Path("configs/default.yaml")
        assert config_path.exists(), "configs/default.yaml must exist"

        config = load_config(config_path)
        assert isinstance(config, DataForgeConfig)
        assert config.data_type == DataType.PHISHING
        assert config.count == 10

        pipeline = DataForgePipeline()
        result = pipeline.run_from_config(config)

        assert isinstance(result, PipelineResult)
        assert result.success is True
        assert len(result.records) == 10
        assert result.validation_report.is_valid is True
        assert result.privacy_report.privacy_score == 1.0

        # Verify provenance was tracked
        assert len(pipeline.tracker) == 10
        for rec in result.records:
            assert pipeline.tracker.has(rec.record_id) is True

    @pytest.mark.parametrize(
        "domain",
        [
            DataType.PHISHING,
            DataType.ATTACK_LOGS,
            DataType.CODE,
            DataType.USER_BEHAVIOR,
        ],
    )
    def test_all_four_data_types_lifecycle(self, domain: DataType, tmp_path: Path) -> None:
        """Every data domain runs through generation, validation, privacy, provenance, and export."""
        pipeline = DataForgePipeline(seed=123)
        result = pipeline.run(data_type=domain, count=5)

        # 1. Generation & Validation check
        assert result.success is True
        assert len(result.records) == 5
        assert result.validation_report.is_valid is True
        assert result.validation_report.valid_records == 5
        assert result.validation_report.invalid_records == 0

        # 2. Privacy check
        assert result.privacy_report.privacy_score > 0.0
        assert result.privacy_report.duplicate_records == 0

        # 3. Provenance check
        assert len(pipeline.tracker) == 5
        prov_file = tmp_path / f"provenance_{domain.value}.json"
        pipeline.tracker.export_json(filepath=str(prov_file))
        assert prov_file.exists()

        # 4. Multi-format Dataset Export check
        exporter = DatasetExporter()
        for fmt, ext in [(OutputFormat.JSON, "json"), (OutputFormat.CSV, "csv"), (OutputFormat.YAML, "yaml")]:
            out_file = tmp_path / f"export_{domain.value}.{ext}"
            saved_path = exporter.export(result.records, out_file, output_format=fmt)
            assert saved_path.exists()
            assert saved_path.stat().st_size > 0

    def test_dataset_export_roundtrip_all_formats(self, tmp_path: Path) -> None:
        """Exported records can be parsed back from JSON, CSV, and YAML without loss."""
        pipeline = DataForgePipeline(seed=999)
        result = pipeline.run(data_type=DataType.PHISHING, count=3)

        exporter = DatasetExporter()

        # JSON Roundtrip
        json_path = tmp_path / "dataset.json"
        exporter.export(result.records, json_path)
        with json_path.open("r", encoding="utf-8") as f:
            json_data = json.load(f)
        assert len(json_data) == 3
        assert json_data[0]["record_id"] == result.records[0].record_id

        # YAML Roundtrip
        yaml_path = tmp_path / "dataset.yaml"
        exporter.export(result.records, yaml_path)
        with yaml_path.open("r", encoding="utf-8") as f:
            yaml_data = yaml.safe_load(f)
        assert len(yaml_data) == 3
        assert yaml_data[0]["record_id"] == result.records[0].record_id

        # CSV Roundtrip
        csv_path = tmp_path / "dataset.csv"
        exporter.export(result.records, csv_path)
        with csv_path.open("r", encoding="utf-8") as f:
            csv_rows = list(csv.DictReader(f))
        assert len(csv_rows) == 3
        assert csv_rows[0]["record_id"] == result.records[0].record_id
        # Parse nested metadata back from CSV
        decoded_meta = json.loads(csv_rows[0]["metadata"])
        assert decoded_meta["url"] == result.records[0].metadata["url"]

    def test_cli_end_to_end_with_config_and_output(self, tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
        """CLI runs end-to-end with --config and --output flags."""
        config_file = tmp_path / "test_config.yaml"
        config_file.write_text(
            "data_type: attack_logs\n"
            "count: 4\n"
            "random_seed: 50\n"
            "generation_method: rule_based\n"
            "output_format: json\n",
            encoding="utf-8",
        )

        output_file = tmp_path / "cli_generated.json"

        exit_code = main(["-c", str(config_file), "-o", str(output_file)])
        assert exit_code == 0
        assert output_file.exists()

        captured = capsys.readouterr()
        assert "Data Type:         attack_logs" in captured.out
        assert "Records Generated: 4" in captured.out
        assert "Validation Status: VALID" in captured.out
        assert f"Dataset exported successfully to: {output_file}" in captured.out

        # Verify output content
        parsed = json.loads(output_file.read_text(encoding="utf-8"))
        assert len(parsed) == 4
        assert parsed[0]["data_type"] == "attack_logs"

    def test_ml_utility_evaluation_on_synthetic_features(self) -> None:
        """Synthetic records can be feature-extracted and evaluated with UtilityEvaluator."""
        pipeline = DataForgePipeline(seed=42)
        # Generate phishing records
        records = pipeline.run(data_type=DataType.PHISHING, count=20).records

        # Extract simple numerical features: (risk_score, url_length) and numeric target (0 for benign, 1 for mal/susp)
        X_syn = [
            [r.metadata.get("risk_score", 0.0), len(r.metadata.get("url", ""))]
            for r in records
        ]
        y_syn = [0 if r.label == "benign" else 1 for r in records]

        # Holdout test set
        X_real = [[0.05, 30], [0.88, 75], [0.08, 25], [0.92, 80]]
        y_real = [0, 1, 0, 1]

        evaluator = UtilityEvaluator(seed=42)
        report = evaluator.evaluate_tstr(X_syn, y_syn, X_real, y_real)

        assert report.synthetic_sample_count == 20
        assert report.real_sample_count == 4
        assert 0.0 <= report.accuracy <= 1.0
        assert 0.0 <= report.f1_score <= 1.0

    def test_full_pipeline_seed_determinism(self, tmp_path: Path) -> None:
        """Running the full pipeline with identical seeds produces identical export files."""
        pipe1 = DataForgePipeline(seed=314)
        pipe2 = DataForgePipeline(seed=314)

        res1 = pipe1.run(DataType.USER_BEHAVIOR, count=5)
        res2 = pipe2.run(DataType.USER_BEHAVIOR, count=5)

        exporter = DatasetExporter()
        file1 = tmp_path / "run1.json"
        file2 = tmp_path / "run2.json"

        exporter.export(res1.records, file1)
        exporter.export(res2.records, file2)

        assert file1.read_text(encoding="utf-8") == file2.read_text(encoding="utf-8")
