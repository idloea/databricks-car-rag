"""Databricks-specific secret detection for detect-secrets."""

import re
from typing import Pattern

from detect_secrets.plugins.base import RegexBasedDetector


class DatabricksSecretDetector(RegexBasedDetector):
    """Detect Databricks personal access tokens and credential assignments.

    Attributes:
        secret_type: Human-readable name for findings produced by the detector.
        denylist: Regular expressions that identify possible Databricks secrets.

    """

    secret_type: str = "Databricks Secret"  # nosec B105 - display label, not a password

    denylist: tuple[Pattern[str], ...] = (
        re.compile(r"(?<![A-Za-z0-9])dapi[A-Za-z0-9_-]{20,}(?![A-Za-z0-9_-])"),
        re.compile(
            r"(?i)(?:DATABRICKS|DBX?|DB)[A-Z0-9_-]*"
            r"(?:TOKEN|PASSWORD|(?:CLIENT[_-])?SECRET|CREDENTIAL)"
            r"[A-Z0-9_-]*\s*(?:=|:)\s*[\"']?"
            r"([A-Za-z0-9!@#$%^&*._~+/=-]{8,})[\"']?"
        ),
    )
