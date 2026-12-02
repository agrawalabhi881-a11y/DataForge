"""Adapter for the DataGenerator package used by the application pipeline.

Only rule-based generation is enabled: the current GenerationEngine registers
rule-based generators, while its LLM and hybrid modes are not implemented.
"""
from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

_DOMAIN_MAP = {
    "phishing": "phishing",
    "attack_logs": "attack_logs",
    "vulnerable_code": "code",
    "user_behavior": "user_behavior",
}

# Request-facing labels may be broader than the generator's internal classes.
# The generated record keeps the exact requested label while its content is
# produced from the closest explicitly supported class.
_LABEL_ALIASES = {
    "phishing": {"phishing": "malicious", "legitimate": "benign"},
    "attack_logs": {"benign": "normal", "attack": "malicious"},
    "vulnerable_code": {"insecure": "vulnerable", "safe": "secure"},
    "user_behavior": {"benign": "normal", "attack": "malicious"},
}


def generate_synthetic_records(request, count: int, plan: Any = None):
    """Return a DataFrame of real SyntheticRecord outputs plus generation metadata."""
    if count <= 0:
        raise ValueError("Synthetic generation count must be greater than zero.")

    project_root = Path(__file__).resolve().parents[2]
    package_src = project_root / "DataGenerator" / "src"
    if not package_src.is_dir():
        raise RuntimeError(f"DataGenerator package was not found at {package_src}")
    if str(package_src) not in sys.path:
        sys.path.insert(0, str(package_src))

    try:
        from dataforge.engines.generation_engine import GenerationEngine
        from dataforge.evaluation.validator import DataValidator
        from dataforge.evaluation.privacy import PrivacyEvaluator
    except Exception as exc:
        raise RuntimeError(f"Could not load DataGenerator package: {exc}") from exc

    domain = _DOMAIN_MAP.get(request.domain)
    if domain is None:
        raise ValueError(f"No synthetic generator is registered for domain '{request.domain}'.")

    seed = getattr(request, "id", None)
    engine = GenerationEngine(seed=seed)
    generator = engine.get_generator(domain)

    requested_labels = [
        str(label).strip()
        for label in (getattr(plan, "required_labels", None) or request.required_labels or [])
    ]
    if any(not label for label in requested_labels):
        raise ValueError("Requested labels must not be empty.")

    supported_labels = tuple(getattr(generator, "SUPPORTED_LABELS", ()))
    aliases = _LABEL_ALIASES.get(request.domain, {})
    generator_labels: dict[str, str] = {}
    for label in requested_labels:
        normalized = label.casefold()
        generator_label = aliases.get(normalized, normalized)
        if generator_label not in supported_labels:
            raise ValueError(
                f"Unsupported label '{label}' for domain '{request.domain}'. "
                f"Supported labels are: {supported_labels}; "
                f"recognized aliases are: {sorted(aliases)}"
            )
        generator_labels[label] = generator_label

    minimums = dict(getattr(plan, "class_minimums", None) or {})
    label_counts: dict[str, int] = {}
    remaining = count

    # Honour planned per-requested-class minimums first, without exceeding count.
    for label in requested_labels:
        amount = max(0, int(minimums.get(label, 0)))
        amount = min(amount, remaining)
        if amount:
            label_counts[label] = amount
            remaining -= amount
    # Distribute remaining records evenly across requested labels.
    if remaining and requested_labels:
        for index in range(remaining):
            label = requested_labels[index % len(requested_labels)]
            label_counts[label] = label_counts.get(label, 0) + 1
        remaining = 0

    records = []
    if label_counts:
        for requested_label, amount in label_counts.items():
            generated_batch = engine.generate(
                domain, count=amount, label=generator_labels[requested_label]
            )
            # Preserve the request-facing label (e.g. "phishing") in the dataset.
            for record in generated_batch:
                record.label = requested_label
            records.extend(generated_batch)
    elif requested_labels:
        raise ValueError("Requested label distribution could not be generated.")
    else:
        records = engine.generate(domain, count=count)

    if len(records) != count:
        raise RuntimeError(f"Generator returned {len(records)} records; expected exactly {count}.")

    validation_report = DataValidator().validate_batch(records)
    if not validation_report.is_valid:
        raise RuntimeError(
            "Synthetic record validation failed: " + "; ".join(validation_report.errors[:5])
        )
    privacy_report = PrivacyEvaluator().evaluate(records)

    rows = []
    for record in records:
        metadata = dict(record.metadata or {})
        row = {
            "record_id": record.record_id,
            "label": record.label,
            "generation_method": record.generation_method.value,
            "data_type": record.data_type.value,
            **metadata,
        }
        if request.domain == "vulnerable_code" and "code_sample" in row:
            row["code_snippet"] = row.pop("code_sample")
        if request.domain == "phishing" and isinstance(row.get("url"), str):
            from urllib.parse import urlparse
            import ipaddress
            parsed_url = urlparse(row["url"])
            row["url_length"] = len(row["url"])
            row["https"] = parsed_url.scheme.lower() == "https"
            row["has_https"] = row["https"]
            row["dot_count"] = (parsed_url.hostname or "").count(".")
            try:
                ipaddress.ip_address(parsed_url.hostname or "")
                row["has_ip"] = True
            except ValueError:
                row["has_ip"] = False
        rows.append(row)

    import pandas as pd

    frame = pd.DataFrame(rows)
    frame["_dataforge_source_type"] = "synthetic"
    frame["_dataforge_generation_method"] = "rule_based"
    frame["_dataforge_record_id"] = frame["record_id"].astype(str)

    requested_features = set(request.required_features or [])
    available = set(frame.columns)
    missing = sorted(requested_features - available)
    warnings = list(validation_report.warnings) + list(privacy_report.privacy_warnings)
    if missing:
        warnings.append(
            "Synthetic generator does not currently produce these requested features: "
            + ", ".join(missing)
        )

    return {
        "dataframe": frame,
        "generated_count": len(frame),
        "generation_method": "rule_based",
        "label_counts": {str(k): int(v) for k, v in frame["label"].value_counts().items()},
        "validation_report": {**validation_report.model_dump(), "is_valid": validation_report.is_valid},
        "privacy_report": privacy_report.model_dump(),
        "warnings": warnings,
        "generator": type(generator).__name__,
    }
