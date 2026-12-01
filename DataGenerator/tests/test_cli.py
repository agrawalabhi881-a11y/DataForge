"""Tests for DataForge Command-Line Interface (CLI)."""

from unittest.mock import patch
import pytest

from dataforge.cli import main


class TestCLI:
    """Test suite for DataForge command-line arguments and outputs."""

    def test_cli_help(self, capsys: pytest.CaptureFixture) -> None:
        """Invoking --help displays usage and exits with code 0."""
        with pytest.raises(SystemExit) as exc_info:
            main(["--help"])
        assert exc_info.value.code == 0
        captured = capsys.readouterr()
        assert "DataForge: Synthetic Cybersecurity Data Generation Engine" in captured.out

    def test_cli_version(self, capsys: pytest.CaptureFixture) -> None:
        """Invoking --version displays version and exits with code 0."""
        with pytest.raises(SystemExit) as exc_info:
            main(["--version"])
        assert exc_info.value.code == 0
        captured = capsys.readouterr()
        assert "DataForge 0.1.0" in captured.out or "DataForge 0.1.0" in captured.err

    def test_cli_run_phishing_positional(self, capsys: pytest.CaptureFixture) -> None:
        """Generates phishing records via positional data_type argument."""
        exit_code = main(["phishing", "--count", "3", "--seed", "42"])
        assert exit_code == 0

        captured = capsys.readouterr()
        assert "Data Type:         phishing" in captured.out
        assert "Records Generated: 3" in captured.out
        assert "Validation Status: VALID (Passed all checks)" in captured.out
        assert "Privacy Score:     1.00 / 1.00" in captured.out

    def test_cli_run_attack_logs_flag(self, capsys: pytest.CaptureFixture) -> None:
        """Generates attack_logs using the --type / -t flag."""
        exit_code = main(["--type", "attack_logs", "-n", "2"])
        assert exit_code == 0

        captured = capsys.readouterr()
        assert "Data Type:         attack_logs" in captured.out
        assert "Records Generated: 2" in captured.out
        assert "Validation Status: VALID" in captured.out

    def test_cli_run_code(self, capsys: pytest.CaptureFixture) -> None:
        """Generates code records."""
        exit_code = main(["code", "-n", "2", "-s", "100"])
        assert exit_code == 0

        captured = capsys.readouterr()
        assert "Data Type:         code" in captured.out
        assert "Records Generated: 2" in captured.out

    def test_cli_run_user_behavior(self, capsys: pytest.CaptureFixture) -> None:
        """Generates user_behavior records."""
        exit_code = main(["user_behavior", "-n", "2", "-s", "200"])
        assert exit_code == 0

        captured = capsys.readouterr()
        assert "Data Type:         user_behavior" in captured.out
        assert "Records Generated: 2" in captured.out

    def test_cli_missing_data_type(self, capsys: pytest.CaptureFixture) -> None:
        """Fails gracefully with informative message when data_type is omitted."""
        exit_code = main([])
        assert exit_code == 2

        captured = capsys.readouterr()
        assert "Error: data_type is required" in captured.err

    def test_cli_invalid_data_type(self, capsys: pytest.CaptureFixture) -> None:
        """Argparse rejects unrecognized data types with exit code 2."""
        with pytest.raises(SystemExit) as exc_info:
            main(["unsupported_domain"])
        assert exc_info.value.code == 2

    @pytest.mark.parametrize("invalid_count", ["0", "-1", "-10"])
    def test_cli_invalid_count(self, invalid_count: str, capsys: pytest.CaptureFixture) -> None:
        """Fails with exit code 1 when count is less than 1."""
        exit_code = main(["phishing", "--count", invalid_count])
        assert exit_code == 1

        captured = capsys.readouterr()
        assert "Error: --count must be at least 1" in captured.err

    def test_cli_handles_pipeline_exception_gracefully(self, capsys: pytest.CaptureFixture) -> None:
        """Catches and reports unexpected pipeline exceptions."""
        with patch("dataforge.cli.DataForgePipeline.run", side_effect=RuntimeError("Synthetic crash")):
            exit_code = main(["phishing", "-n", "2"])
            assert exit_code == 1

            captured = capsys.readouterr()
            assert "Pipeline Execution Error: Synthetic crash" in captured.err
