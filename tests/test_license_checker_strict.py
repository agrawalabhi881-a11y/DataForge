import pytest

from data_acquisition.metadata.license_checker import LicenseChecker


@pytest.mark.parametrize(
    "license_name",
    [
        "MIT",
        "MIT License",
        "Apache-2.0",
        "Apache License 2.0",
        "CC0-1.0",
        "CC BY 4.0",
        "ODC-BY-1.0",
        "Public Domain",
    ],
)
def test_strict_checker_accepts_allowlisted_license_identifiers(license_name):
    assert LicenseChecker(strict_mode=True).is_license_compliant(license_name)


@pytest.mark.parametrize(
    "license_name",
    [
        "limited use",
        "MIT-like custom terms",
        "GPL-3.0",
        "unknown",
        "",
    ],
)
def test_strict_checker_rejects_unknown_or_non_allowlisted_licenses(license_name):
    assert not LicenseChecker(strict_mode=True).is_license_compliant(license_name)


def test_non_strict_checker_keeps_unknown_license_compatibility():
    assert LicenseChecker(strict_mode=False).is_license_compliant("unknown")
