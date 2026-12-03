"""Rule-based synthetic phishing URL generator.

Generates safe, fictional URLs categorized as benign, suspicious, or malicious
using reserved documentation domains (RFC 2606 / RFC 6761).
"""

from typing import Any, Dict, Optional, Tuple, Union

from dataforge.common.base import BaseGenerator
from dataforge.common.schemas import DataType, GenerationMethod, SyntheticRecord


class PhishingGenerator(BaseGenerator):
    """Rule-based generator for synthetic phishing, suspicious, and benign URLs.

    Uses RFC-reserved domains (e.g. example.com, example.org, .test) to ensure all
    generated URLs are safe, non-routable, and strictly fictional.
    """

    SUPPORTED_LABELS = ("benign", "suspicious", "malicious")

    # Safe RFC 2606 / RFC 6761 reserved domains
    BENIGN_DOMAINS = [
        "example.com",
        "example.org",
        "example.net",
        "portal.example.test",
        "services.example.test",
    ]

    BENIGN_PATHS = [
        "/home",
        "/about-us",
        "/contact",
        "/dashboard",
        "/products/items",
        "/docs/index.html",
        "/help/faq",
    ]

    SUSPICIOUS_SUBDOMAINS = [
        "login.verify.example.org",
        "secure-portal.account.example.net",
        "auth.security.example.test",
        "notification-center.example.test",
    ]

    SUSPICIOUS_PATHS = [
        "/login/auth-check",
        "/account/review-activity",
        "/session/extend-timeout",
        "/portal/security-notice",
    ]

    MALICIOUS_PATTERNS = [
        # Typosquatting / subdomain deception simulation on reserved .test
        ("login-example-security.test", "/update-password/urgent", "typosquatting_simulation"),
        ("example.com.auth-check.test", "/signin/verify-identity", "subdomain_deception"),
        ("secure-account-verification.test", "/billing/resolve-hold", "credential_harvesting_lure"),
        ("192.0.2.1.example.test", "/urgent-action/reset-pin", "ip_in_subdomain_simulation"),
        ("security-alert-example.test", "/auth/confirm-session?token=mock_xyz", "urgency_lure"),
    ]

    def __init__(
        self,
        seed: Optional[int] = None,
    ) -> None:
        """Initialize the PhishingGenerator.

        Args:
            seed: Optional integer seed for reproducible generation.
        """
        super().__init__(
            data_type=DataType.PHISHING,
            generation_method=GenerationMethod.RULE_BASED,
            seed=seed,
        )
        self._record_counter = 0

    def set_seed(self, seed: Optional[int]) -> None:
        """Set or reset the random seed and counter."""
        super().set_seed(seed)
        self._record_counter = 0

    def _generate_benign(self) -> Tuple[str, Dict[str, Any]]:
        """Generate a safe, standard benign URL."""
        protocol = self.rng.choice(["https://", "http://"])
        domain = self.rng.choice(self.BENIGN_DOMAINS)
        path = self.rng.choice(self.BENIGN_PATHS)
        query = (
            f"?page={self.rng.randint(1, 10)}&ref={self.rng.randint(1, 2_147_483_647)}"
            if self.rng.random() > 0.6
            else f"?ref={self.rng.randint(1, 2_147_483_647)}"
        )
        url = f"{protocol}{domain}{path}{query}"
        metadata = {
            "url": url,
            "domain": domain,
            "path": path,
            "technique": "standard_web_navigation",
            "risk_score": round(self.rng.uniform(0.01, 0.15), 3),
        }
        return url, metadata

    def _generate_suspicious(self) -> Tuple[str, Dict[str, Any]]:
        """Generate a suspicious URL exhibiting mild evasive traits."""
        protocol = "https://"
        domain = self.rng.choice(self.SUSPICIOUS_SUBDOMAINS)
        path = self.rng.choice(self.SUSPICIOUS_PATHS)
        port = f":{self.rng.choice([8080, 8443])}" if self.rng.random() > 0.5 else ""
        session_id = f"sess_{self.rng.randint(1, 2_147_483_647)}"
        url = f"{protocol}{domain}{port}{path}?session={session_id}"
        metadata = {
            "url": url,
            "domain": domain,
            "path": path,
            "technique": "subdomain_stuffing_and_port_variance",
            "risk_score": round(self.rng.uniform(0.40, 0.65), 3),
        }
        return url, metadata

    def _generate_malicious(self) -> Tuple[str, Dict[str, Any]]:
        """Generate a simulated phishing URL using deceptive patterns on safe domains."""
        protocol = self.rng.choice(["http://", "https://"])
        domain, path, technique = self.rng.choice(self.MALICIOUS_PATTERNS)
        token = f"tok_{self.rng.randint(1, 2_147_483_647)}"
        url = f"{protocol}{domain}{path}?redirect=false&auth_token={token}"
        metadata = {
            "url": url,
            "domain": domain,
            "path": path,
            "technique": technique,
            "risk_score": round(self.rng.uniform(0.80, 0.99), 3),
        }
        return url, metadata

    def generate(self, label: Optional[str] = None, **kwargs: Any) -> SyntheticRecord:
        """Generate a single SyntheticRecord containing a synthetic URL.

        Args:
            label: Target label ('benign', 'suspicious', or 'malicious').
                   If None, one is chosen at random.
            **kwargs: Additional parameters (ignored or passed through).

        Returns:
            A validated SyntheticRecord with the generated URL in metadata.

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

        if chosen_label == "benign":
            url, meta = self._generate_benign()
        elif chosen_label == "suspicious":
            url, meta = self._generate_suspicious()
        else:
            url, meta = self._generate_malicious()

        self._record_counter += 1
        record_id = f"phish-{self._record_counter:06d}"

        meta["record_counter"] = self._record_counter
        meta["seed"] = self.seed

        return SyntheticRecord(
            record_id=record_id,
            data_type=self.data_type,
            label=chosen_label,
            generation_method=self.generation_method,
            metadata=meta,
        )
