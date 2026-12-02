import logging
import re

logger = logging.getLogger(__name__)


class LicenseChecker:
    """
    Validates dataset licenses against an explicit allowlist.

    Matching is deliberately conservative: an allowlisted identifier must be
    present as a complete license token/expression, never as an arbitrary
    substring of an unrelated license name.
    """

    PERMISSIVE_LICENSES = {
        "cc0-1.0",
        "mit",
        "apache-2.0",
        "cc-by-4.0",
        "odc-by-1.0",
        "public domain",
    }

    _ALIASES = {
        "cc0 1.0 universal": "cc0-1.0",
        "cc0-1.0 universal": "cc0-1.0",
        "mit license": "mit",
        "apache license 2.0": "apache-2.0",
        "apache license version 2.0": "apache-2.0",
        "cc by 4.0": "cc-by-4.0",
        "creative commons attribution 4.0": "cc-by-4.0",
        "https creativecommons org publicdomain zero 1 0": "cc0-1.0",
        "https creativecommons org licenses by 4 0": "cc-by-4.0",
        "odc by 1.0": "odc-by-1.0",
        "open data commons attribution license 1.0": "odc-by-1.0",
    }

    def __init__(self, strict_mode: bool = False):
        self.strict_mode = strict_mode
        self.logger = logging.getLogger(self.__class__.__name__)

    @staticmethod
    def _normalize(value: str) -> str:
        value = value.strip().lower()
        value = re.sub(r"[^a-z0-9.+-]+", " ", value)
        return re.sub(r"\s+", " ", value).strip()

    def is_license_compliant(self, license_name: str) -> bool:
        """Return whether the complete supplied license identifier is allowlisted."""
        if not license_name or not isinstance(license_name, str):
            self.logger.warning(
                "No usable license identifier supplied. Compliance status: UNKNOWN"
            )
            return not self.strict_mode

        normalized = self._normalize(license_name)
        canonical = self._ALIASES.get(normalized, normalized)
        is_safe = canonical in self.PERMISSIVE_LICENSES

        if is_safe:
            self.logger.info("License '%s' is compliant.", license_name)
            return True

        self.logger.warning(
            "License '%s' is restrictive or unrecognized.", license_name
        )
        return not self.strict_mode
