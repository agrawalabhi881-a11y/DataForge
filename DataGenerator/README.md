# DataForge

**DataForge** is a modular ML and Synthetic Data Generation engine designed to produce realistic cybersecurity datasets with provenance tracking and quality evaluation.

---

## Capabilities Roadmap

1. **Phishing URL Generation:** Realistic benign and malicious URL generation.
2. **Multi-Stage Attack Log Generation:** Synthetic event logs simulating multi-step cyber attacks.
3. **Vulnerable & Secure Code Generation:** Code snippet pairs demonstrating secure vs. insecure patterns.
4. **User Behavior Simulation:** Synthetic user activity and endpoint telemetry.
5. **Generation Engines:** Support for Rule-Based, LLM-Based, and Hybrid generation strategies.
6. **Data Validation & Quality:** Realism, format validation, and quality benchmarks.
7. **ML Utility & Privacy Evaluation:** Model performance benchmarks and privacy leak detection.
8. **Provenance & Reproducibility:** Deterministic seeding, configuration hashing, and metadata tracking.

---

## Project Structure

```text
DataForge/
├── configs/                     # Configuration files for runs (YAML/JSON)
├── data/                        # Local data storage (raw, processed, synthetic)
├── src/
│   └── dataforge/
│       ├── common/              # Shared utilities, schemas, and base classes
│       ├── engines/             # Rule-based, LLM, and hybrid generation engines
│       ├── generators/          # Domain-specific synthetic data generators
│       ├── evaluation/          # Quality, utility, and privacy metrics
│       ├── provenance/          # Metadata tracking, seeds, and reproducibility
│       └── pipelines/           # End-to-end workflows
├── tests/                       # Unit and integration test suite
├── pyproject.toml               # Build configuration and dependencies
├── main.py                      # CLI entry point
└── README.md                    # Project documentation
```

---

## Getting Started

### 1. Create and Activate Virtual Environment (macOS)

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install in Editable Mode

```bash
pip install -e ".[dev]"
```

### 3. Run the CLI

```bash
python main.py --help
```
