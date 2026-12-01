"""Rule-based synthetic user behavior telemetry generator.

Produces fictional user activity events (normal, suspicious, malicious)
using safe documentation IP addresses and fictional identifiers.
"""

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from dataforge.common.base import BaseGenerator
from dataforge.common.schemas import DataType, GenerationMethod, SyntheticRecord


class UserBehaviorGenerator(BaseGenerator):
    """Rule-based generator for synthetic user behavior telemetry.

    Generates safe, fictional user activity telemetry events representing
    normal workflows, suspicious behavioral anomalies, and simulated
    unauthorized actions.
    """

    SUPPORTED_LABELS = ("normal", "suspicious", "malicious")

    # RFC 5737 Documentation IP prefixes
    DOC_IP_PREFIXES = ["192.0.2.", "198.51.100.", "203.0.113."]

    FICTIONAL_USERS = [
        "usr_101",
        "usr_102",
        "analyst_201",
        "dev_301",
        "manager_401",
        "engineer_501",
        "auditor_601",
    ]

    NORMAL_ACTIVITIES: List[Tuple[str, str, str]] = [
        ("LOGIN_SUCCESS", "/portal/home", "Standard business hours authentication"),
        ("VIEW_DASHBOARD", "/analytics/overview", "Routine metrics review"),
        ("READ_DOCUMENT", "/shared/reports/q3_summary.pdf", "Authorized document read"),
        ("UPDATE_PROFILE", "/account/settings/preferences", "User preferences updated"),
        ("LOGOUT", "/portal/auth/logout", "Standard session logout"),
    ]

    SUSPICIOUS_ACTIVITIES: List[Tuple[str, str, str]] = [
        ("LOGIN_UNUSUAL_HOURS", "/portal/login", "Authentication at off-hours (03:15 UTC)"),
        ("REPEATED_FAILED_LOGINS", "/portal/login", "Multiple failed credentials preceding login"),
        ("UNUSUAL_RESOURCE_ACCESS", "/internal/hr/employee_records", "Access outside assigned department role"),
        ("BULK_RECORD_QUERY", "/shared/customers/contacts_list", "High-volume data extraction query"),
    ]

    MALICIOUS_ACTIVITIES: List[Tuple[str, str, str]] = [
        ("UNAUTHORIZED_VAULT_ACCESS", "/admin/security/credential_vault", "Unauthorized attempt to access API secrets"),
        ("PRIVILEGE_ESCALATION_ATTEMPT", "/iam/roles/global_admin", "Unauthorized role assignment modification"),
        ("MASS_DATA_EXFILTRATION", "/database/backups/dump_full.sql", "Unauthorized bulk database dump export"),
        ("SESSION_HIJACK_ATTEMPT", "/api/v1/session/impersonate", "Forged bearer token claims detected"),
    ]

    def __init__(self, seed: Optional[int] = None) -> None:
        """Initialize the UserBehaviorGenerator.

        Args:
            seed: Optional integer seed for reproducible generation.
        """
        super().__init__(
            data_type=DataType.USER_BEHAVIOR,
            generation_method=GenerationMethod.RULE_BASED,
            seed=seed,
        )
        self._record_counter = 0
        self._base_time = datetime(2026, 11, 19, 9, 0, 0, tzinfo=timezone.utc)

    def set_seed(self, seed: Optional[int]) -> None:
        """Set or reset the random seed and counter."""
        super().set_seed(seed)
        self._record_counter = 0

    def _generate_ip(self) -> str:
        """Generate a safe documentation-reserved IP (RFC 5737)."""
        prefix = self.rng.choice(self.DOC_IP_PREFIXES)
        host = self.rng.randint(1, 254)
        return f"{prefix}{host}"

    def _select_activity(self, label: str) -> Tuple[str, str, str]:
        """Select action, resource, and description based on target label."""
        if label == "normal":
            return self.rng.choice(self.NORMAL_ACTIVITIES)
        if label == "suspicious":
            return self.rng.choice(self.SUSPICIOUS_ACTIVITIES)
        return self.rng.choice(self.MALICIOUS_ACTIVITIES)

    def _calculate_risk_score(self, label: str) -> float:
        """Calculate a synthetic risk score aligned with behavioral severity."""
        if label == "normal":
            return round(self.rng.uniform(0.01, 0.18), 3)
        if label == "suspicious":
            return round(self.rng.uniform(0.40, 0.68), 3)
        return round(self.rng.uniform(0.80, 0.99), 3)

    def generate(self, label: Optional[str] = None, **kwargs: Any) -> SyntheticRecord:
        """Generate a single SyntheticRecord representing user behavior telemetry.

        Args:
            label: Target label ('normal', 'suspicious', or 'malicious').
                   If None, one is picked at random.
            **kwargs: Additional parameters (ignored or passed through).

        Returns:
            A validated SyntheticRecord containing user telemetry in metadata.

        Raises:
            ValueError: If an unsupported label is specified.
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
        record_id = f"user-act-{self._record_counter:06d}"

        action, resource, description = self._select_activity(chosen_label)
        risk_score = self._calculate_risk_score(chosen_label)
        user_id = self.rng.choice(self.FICTIONAL_USERS)

        # Increment time smoothly for sequential events
        seconds_offset = self._record_counter * 15 + self.rng.randint(0, 5)
        event_time = self._base_time + timedelta(seconds=seconds_offset)

        session_id = f"sess_{self.rng.randint(100000, 999999)}"
        source_ip = self._generate_ip()

        metadata: Dict[str, Any] = {
            "user_id": user_id,
            "timestamp": event_time.isoformat(),
            "action": action,
            "resource": resource,
            "source_ip": source_ip,
            "session_id": session_id,
            "risk_score": risk_score,
            "description": description,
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
