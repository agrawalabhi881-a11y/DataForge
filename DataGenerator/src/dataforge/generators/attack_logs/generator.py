"""Rule-based synthetic attack log generator.

Produces fictional cybersecurity event logs categorized as normal,
suspicious, or malicious using RFC 5737 documentation IP ranges.
"""

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from dataforge.common.base import BaseGenerator
from dataforge.common.schemas import DataType, GenerationMethod, SyntheticRecord


class AttackLogGenerator(BaseGenerator):
    """Rule-based generator for synthetic cybersecurity event and attack logs.

    Uses RFC 5737 documentation-only IP subnets (192.0.2.0/24, 198.51.100.0/24,
    203.0.113.0/24) to ensure all generated event logs are safe, fictional,
    and non-routable.
    """

    SUPPORTED_LABELS = ("normal", "suspicious", "malicious")

    # RFC 5737 Documentation IP prefixes
    DOC_SOURCE_PREFIXES = ["192.0.2.", "203.0.113."]
    DOC_DEST_PREFIXES = ["198.51.100."]

    NORMAL_EVENTS = [
        ("USER_LOGIN_SUCCESS", "INFO", 443, "User authenticated successfully"),
        ("FILE_ACCESS_READ", "INFO", 445, "Authorized read on document share"),
        ("HTTP_REQUEST_200", "INFO", 80, "Standard web page request processed"),
        ("DNS_QUERY_RESOLVED", "LOW", 53, "Internal DNS lookup succeeded"),
        ("USER_LOGOUT", "INFO", 443, "Clean session termination"),
    ]

    SUSPICIOUS_EVENTS = [
        ("MULTIPLE_FAILED_LOGINS", "MEDIUM", 443, "3 failed login attempts within 60s"),
        ("PORT_SCAN_PROBE", "LOW", 8080, "Sequential SYN packets on closed ports"),
        ("ANOMALOUS_USER_AGENT", "MEDIUM", 80, "Uncommon header in client request"),
        ("HIGH_FREQUENCY_QUERY", "MEDIUM", 53, "Rapid succession DNS requests"),
    ]

    MALICIOUS_EVENTS = [
        ("SQL_INJECTION_ATTEMPT", "HIGH", 443, "UNION SELECT pattern identified in query"),
        ("COMMAND_INJECTION_DETECTED", "CRITICAL", 80, "Semicolon shell separator in parameter"),
        ("PRIVILEGE_ESCALATION_EXPLOIT", "CRITICAL", 22, "Unauthorized SUID modification attempt"),
        ("SUSPECTED_DATA_EXFILTRATION", "HIGH", 8443, "Anomalous outbound volume to external IP"),
    ]

    def __init__(self, seed: Optional[int] = None) -> None:
        """Initialize the AttackLogGenerator.

        Args:
            seed: Optional integer seed for reproducible generation.
        """
        super().__init__(
            data_type=DataType.ATTACK_LOGS,
            generation_method=GenerationMethod.RULE_BASED,
            seed=seed,
        )
        self._record_counter = 0
        # Deterministic reference base time for event timestamps
        self._base_time = datetime(2026, 11, 19, 12, 0, 0, tzinfo=timezone.utc)

    def set_seed(self, seed: Optional[int]) -> None:
        """Set or reset the random seed and counter."""
        super().set_seed(seed)
        self._record_counter = 0

    def _random_ip(self, prefixes: List[str]) -> str:
        """Generate a documentation-reserved IP (RFC 5737)."""
        prefix = self.rng.choice(prefixes)
        host = self.rng.randint(1, 254)
        return f"{prefix}{host}"

    def _generate_event_details(self, label: str) -> Tuple[str, str, int, str]:
        """Select event type, severity, destination port, and description."""
        if label == "normal":
            return self.rng.choice(self.NORMAL_EVENTS)
        if label == "suspicious":
            return self.rng.choice(self.SUSPICIOUS_EVENTS)
        return self.rng.choice(self.MALICIOUS_EVENTS)

    def generate(self, label: Optional[str] = None, **kwargs: Any) -> SyntheticRecord:
        """Generate a single SyntheticRecord representing a cyber event log.

        Args:
            label: Target label ('normal', 'suspicious', or 'malicious').
                   If None, one is picked at random.
            **kwargs: Additional parameters (ignored or passed through).

        Returns:
            A validated SyntheticRecord containing event log attributes in metadata.

        Raises:
            ValueError: If an unsupported label is provided.
        """
        if label is None:
            chosen_label = self.rng.choice(self.SUPPORTED_LABELS)
        else:
            chosen_label = str(label).lower().strip()
            if chosen_label not in self.SUPPORTED_LABELS:
                raise ValueError(
                    f"Unsupported label '{label}'. Supported labels are: {self.SUPPORTED_LABELS}"
                )

        self._record_counter += 1
        record_id = f"log-{self._record_counter:06d}"

        event_type, severity, dest_port, message = self._generate_event_details(chosen_label)

        # Generate a realistic timestamp advancing forward
        second_offset = self._record_counter * 5 + self.rng.randint(0, 3)
        event_time = self._base_time + timedelta(seconds=second_offset)

        source_ip = self._random_ip(self.DOC_SOURCE_PREFIXES)
        dest_ip = self._random_ip(self.DOC_DEST_PREFIXES)

        metadata: Dict[str, Any] = {
            "timestamp": event_time.isoformat(),
            "source_ip": source_ip,
            "destination_ip": dest_ip,
            "destination_port": dest_port,
            "event_type": event_type,
            "severity": severity,
            "message": message,
            "protocol": "TCP" if dest_port in (80, 443, 22, 445, 8080, 8443) else "UDP",
            "bytes_transferred": self.rng.randint(64, 4096),
            "record_counter": self._record_counter,
            "seed": self.seed,
        }

        return SyntheticRecord(
            record_id=record_id,
            data_type=self.data_type,
            label=chosen_label,
            generation_method=self.generation_method,
            metadata=metadata,
        )
