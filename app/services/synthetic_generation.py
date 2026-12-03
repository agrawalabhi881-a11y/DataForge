"""Synthetic generation adapter for the DataForge application pipeline.

Uses the shared multi-provider LLM client when configured, with the existing
DataGenerator rule-based engines available for compatible requests.
"""
from __future__ import annotations

import ipaddress
import logging
import os
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

_DOMAIN_MAP = {
    "phishing": "phishing",
    "phishing_urls": "phishing",
    "attack_logs": "attack_logs",
    "vulnerable_code": "code",
    "user_behavior": "user_behavior",
}

# These aliases are used only by the rule-based generator. LLM generation
# preserves request labels exactly and does not silently reinterpret them.
_LABEL_ALIASES = {
    "phishing": {"phishing": "malicious", "legitimate": "benign"},
    "phishing_urls": {"phishing": "malicious", "legitimate": "benign"},
    "attack_logs": {"benign": "normal", "attack": "malicious"},
    "vulnerable_code": {"insecure": "vulnerable", "safe": "secure"},
    "user_behavior": {"benign": "normal", "attack": "malicious"},
}


def _hostname_uses_ip(hostname: str) -> bool:
    if not hostname:
        return False
    try:
        ipaddress.ip_address(hostname)
        return True
    except ValueError:
        pass
    for candidate in re.findall(r"(?:\d{1,3}\.){3}\d{1,3}", hostname):
        try:
            ipaddress.ip_address(candidate)
            return True
        except ValueError:
            continue
    return False


def _validate_synthetic_phishing_url(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme.lower() not in {"http", "https"} or not parsed.hostname:
        raise ValueError("LLM phishing records must contain a valid HTTP(S) URL.")
    hostname = parsed.hostname.casefold()
    documentation_networks = (
        ipaddress.ip_network("192.0.2.0/24"),
        ipaddress.ip_network("198.51.100.0/24"),
        ipaddress.ip_network("203.0.113.0/24"),
    )
    try:
        address = ipaddress.ip_address(hostname)
    except ValueError:
        allowed_suffixes = (".example.com", ".example.org", ".example.net", ".test")
        if not (
            hostname in {"example.com", "example.org", "example.net"}
            or hostname.endswith(allowed_suffixes)
        ):
            raise ValueError(
                "LLM phishing generation produced a non-reserved hostname; "
                "only example domains, .test hosts, and documentation IPs are allowed."
            )
        for candidate in re.findall(r"(?:\d{1,3}\.){3}\d{1,3}", hostname):
            embedded_address = ipaddress.ip_address(candidate)
            if not any(embedded_address in network for network in documentation_networks):
                raise ValueError(
                    "LLM phishing generation embedded a non-documentation IP address."
                )
    else:
        if not any(address in network for network in documentation_networks):
            raise ValueError(
                "LLM phishing generation produced a non-documentation IP address."
            )


def _rows_from_records(records, request) -> list[dict[str, Any]]:
    rows = []
    for record in records:
        metadata = dict(record.metadata or {})
        row = {
            **metadata,
            "record_id": record.record_id,
            "label": record.label,
            "generation_method": record.generation_method.value,
            "data_type": record.data_type.value,
        }
        if request.domain == "vulnerable_code" and "code_sample" in row:
            row["code_snippet"] = row.pop("code_sample")
        if request.domain in {"phishing", "phishing_urls"} and isinstance(row.get("url"), str):
            if record.generation_method.value == "llm":
                _validate_synthetic_phishing_url(row["url"])
            parsed_url = urlparse(row["url"])
            hostname = parsed_url.hostname or ""
            https_value = parsed_url.scheme.lower() == "https"
            ip_value = _hostname_uses_ip(hostname)
            # Derive URL facts deterministically rather than trusting generated claims.
            domain_length = len(hostname)
            dot_count = hostname.count(".")
            # All aliases are derived from the parsed URL, never trusted from model output.
            row.update({
                "domain": hostname,
                "domain_length": domain_length,
                "url_length": len(row["url"]),
                "https_status": https_value,
                "https_usage": https_value,
                "ip_address_usage": ip_value,
                "ip_based_urls": ip_value,
                "https": https_value,
                "has_https": https_value,
                "has_ip": ip_value,
                "dot_count": dot_count,
                "number_of_dots": dot_count,
            })
        rows.append(row)
    return rows


def generate_synthetic_records(request, count: int, plan: Any = None):
    """Return validated synthetic rows plus generation and privacy metadata."""
    if count <= 0:
        raise ValueError("Synthetic generation count must be greater than zero.")

    project_root = Path(__file__).resolve().parents[2]
    package_src = project_root / "DataGenerator" / "src"
    llm_root = project_root / "llm"
    if not package_src.is_dir():
        raise RuntimeError(f"DataGenerator package was not found at {package_src}")
    if str(package_src) not in sys.path:
        sys.path.insert(0, str(package_src))
    if llm_root.is_dir() and str(llm_root) not in sys.path:
        sys.path.insert(0, str(llm_root))

    try:
        from dataforge.engines.generation_engine import GenerationEngine
        from dataforge.common.schemas import DataType, GenerationMethod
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

    method_preference = os.getenv(
        "DATAFORGE_SYNTHETIC_GENERATION_METHOD", "auto"
    ).strip().lower()
    if method_preference not in {"auto", "llm", "rule_based", "hybrid"}:
        raise ValueError(
            "DATAFORGE_SYNTHETIC_GENERATION_METHOD must be one of: auto, llm, rule_based, hybrid."
        )

    records = None
    provider_names = ""
    model_names = ""
    generation_method = "rule_based"

    llm_request_count = count
    if method_preference == "hybrid":
        if count < 2:
            raise ValueError("Hybrid generation requires at least 2 records so both generators contribute.")
        ratio = float(os.getenv("DATAFORGE_SYNTHETIC_HYBRID_LLM_RATIO", "0.7"))
        if not 0.0 < ratio < 1.0:
            raise ValueError("DATAFORGE_SYNTHETIC_HYBRID_LLM_RATIO must be greater than 0 and less than 1.")
        llm_request_count = max(1, min(count - 1, round(count * ratio)))

    if method_preference != "rule_based":
        from app.services.llm_synthetic_generation import (
            NoLLMProvidersConfigured,
            generate_llm_records,
        )
        from dataforge.common.schemas import SyntheticRecord

        try:
            records, provider_names, model_names = generate_llm_records(
                request=request,
                count=llm_request_count,
                plan=plan,
                data_type=DataType(domain),
                generation_method=GenerationMethod.LLM,
                record_model=SyntheticRecord,
                default_labels=list(getattr(generator, "SUPPORTED_LABELS", ())),
            )
            generation_method = "hybrid" if method_preference == "hybrid" else "llm"
        except NoLLMProvidersConfigured:
            if method_preference in {"llm", "hybrid"}:
                raise
            logger.warning(
                "No LLM provider is configured for synthetic generation; "
                "using the domain rule-based generator."
            )

    if records is None:
        supported_labels = tuple(getattr(generator, "SUPPORTED_LABELS", ()))
        aliases = _LABEL_ALIASES.get(request.domain, {})
        generator_labels: dict[str, str] = {}
        for label in requested_labels:
            normalized = label.casefold()
            generator_label = aliases.get(normalized, normalized)
            if generator_label not in supported_labels:
                raise ValueError(
                    f"Unsupported label '{label}' for domain '{request.domain}' "
                    f"and no configured LLM generator is available. "
                    f"Rule-based labels are: {supported_labels}; "
                    f"recognized aliases are: {sorted(aliases)}"
                )
            generator_labels[label] = generator_label

        minimums = dict(getattr(plan, "class_minimums", None) or {})
        label_counts: dict[str, int] = {}
        remaining = count
        for label in requested_labels:
            amount = min(max(0, int(minimums.get(label, 0))), remaining)
            if amount:
                label_counts[label] = amount
                remaining -= amount
        if remaining and requested_labels:
            for index in range(remaining):
                label = requested_labels[index % len(requested_labels)]
                label_counts[label] = label_counts.get(label, 0) + 1

        if label_counts:
            records = []
            for requested_label, amount in label_counts.items():
                batch = engine.generate(
                    domain, count=amount, label=generator_labels[requested_label]
                )
                for record in batch:
                    record.label = requested_label
                records.extend(batch)
        elif requested_labels:
            raise ValueError("Requested label distribution could not be generated.")
        else:
            records = engine.generate(domain, count=count)

    if method_preference == "hybrid":
        # Keep the actual provider-generated share and fill the remaining count with rules.
        rule_count = count - len(records)
        supported_labels = tuple(getattr(generator, "SUPPORTED_LABELS", ()))
        aliases = _LABEL_ALIASES.get(request.domain, {})
        if requested_labels:
            llm_label_counts = {
                label: sum(1 for record in records if str(record.label) == label)
                for label in requested_labels
            }
            total_weight = sum(llm_label_counts.values())
            if total_weight <= 0:
                raise RuntimeError("Hybrid LLM phase returned no records for the requested labels.")
            quotas = {
                label: (rule_count * weight / total_weight)
                for label, weight in llm_label_counts.items()
            }
            label_counts = {label: int(quota) for label, quota in quotas.items()}
            remainder = rule_count - sum(label_counts.values())
            for label in sorted(
                requested_labels,
                key=lambda item: (quotas[item] - label_counts[item], -requested_labels.index(item)),
                reverse=True,
            )[:remainder]:
                label_counts[label] += 1
            for requested_label, amount in label_counts.items():
                if amount <= 0:
                    continue
                generator_label = aliases.get(requested_label.casefold(), requested_label.casefold())
                if generator_label not in supported_labels:
                    raise ValueError(
                        f"Rule-based hybrid generation does not support label '{requested_label}'. "
                        f"Supported labels: {supported_labels}."
                    )
                batch = engine.generate(domain, count=amount, label=generator_label)
                for record in batch:
                    record.label = requested_label
                records.extend(batch)
        else:
            records.extend(engine.generate(domain, count=rule_count))
        generation_method = "hybrid"

    # Enforce URL uniqueness across provider batches and rule-based output.
    if request.domain in {"phishing", "phishing_urls"}:
        seen_urls: set[str] = set()
        unique_records = []
        duplicate_labels = []
        for record in records:
            url = str((record.metadata or {}).get("url", "")).strip().casefold()
            if not url:
                raise RuntimeError("Synthetic phishing record is missing its URL.")
            if url in seen_urls:
                if generation_method == "llm":
                    raise RuntimeError(
                        "LLM generation produced duplicate phishing URLs. "
                        "The dataset was rejected; use Hybrid mode to replace duplicates with rule-based records."
                    )
                duplicate_labels.append(str(record.label))
                continue
            seen_urls.add(url)
            unique_records.append(record)

        # Hybrid/rule-only runs replace duplicates with fresh rule-based records.
        for requested_label in duplicate_labels:
            generator_label = _LABEL_ALIASES.get(request.domain, {}).get(
                requested_label.casefold(), requested_label.casefold()
            )
            replacement = None
            for _attempt in range(50):
                candidate = generator.generate(label=generator_label)
                candidate_url = str((candidate.metadata or {}).get("url", "")).strip().casefold()
                if candidate_url and candidate_url not in seen_urls:
                    candidate.label = requested_label
                    seen_urls.add(candidate_url)
                    replacement = candidate
                    break
            if replacement is None:
                raise RuntimeError(
                    "Could not replace duplicate phishing URLs with unique rule-based records "
                    "after 50 attempts; refusing to export a dataset with duplicates."
                )
            unique_records.append(replacement)
        records = unique_records
    if len(records) != count:
        raise RuntimeError(
            f"Synthetic generator returned {len(records)} records; expected exactly {count}."
        )

    validation_report = DataValidator().validate_batch(records)
    if not validation_report.is_valid:
        raise RuntimeError(
            "Synthetic record validation failed: "
            + "; ".join(validation_report.errors[:5])
        )
    privacy_report = PrivacyEvaluator().evaluate(records)

    import pandas as pd

    frame = pd.DataFrame(_rows_from_records(records, request))
    if request.domain in {"phishing", "phishing_urls"}:
        for feature in ("https_status", "ip_address_usage"):
            if feature in frame.columns:
                frame[feature] = pd.array(frame[feature], dtype="boolean")
    frame["_dataforge_source_type"] = "synthetic"
    frame["_dataforge_generation_method"] = generation_method
    # The pipeline derives the exported dataforge_record_source column from
    # _dataforge_source_type for both real and synthetic rows. Do not create
    # the public column here, or export preparation would see a collision.
    frame["_dataforge_record_generation_method"] = frame["generation_method"].astype(str)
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

    if generation_method == "llm":
        generator_name = f"LLMSyntheticGenerator[{provider_names}; {model_names}]"
    elif generation_method == "hybrid":
        generator_name = f"HybridSyntheticGenerator[LLM={provider_names}; models={model_names}; rule_based={type(generator).__name__}]"
    else:
        generator_name = type(generator).__name__
    return {
        "dataframe": frame,
        "generated_count": len(frame),
        "generation_method": generation_method,
        "label_counts": {
            str(key): int(value) for key, value in frame["label"].value_counts().items()
        },
        "validation_report": {
            **validation_report.model_dump(),
            "is_valid": validation_report.is_valid,
        },
        "privacy_report": privacy_report.model_dump(),
        "warnings": warnings,
        "generator": generator_name,
    }
