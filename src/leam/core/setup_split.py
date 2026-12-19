"""Split a generated simulation-setup script into setup and result-template parts."""

from __future__ import annotations

import re
from typing import Tuple

RESULT_TEMPLATE_MARKER_TEXT = "=== RESULT TEMPLATES ==="

_MARKER_PATTERN = re.compile(
    r"^\s*(?:'|#|REM\s)\s*" + re.escape(RESULT_TEMPLATE_MARKER_TEXT) + r"\s*$",
    flags=re.IGNORECASE | re.MULTILINE,
)


def split_result_templates(code: str) -> Tuple[str, str]:
    """Return ``(setup_code, result_template_code)``.

    The generated script is expected to contain one marker line such as
    ``' === RESULT TEMPLATES ===`` (VBA) or ``# === RESULT TEMPLATES ===``
    (Python). Everything before it is port/solver setup and everything after
    it is result-template code. Without the marker the whole script is treated
    as setup code and the template part is empty.
    """
    text = code or ""
    match = _MARKER_PATTERN.search(text)
    if not match:
        return text.strip(), ""
    setup = text[: match.start()].strip()
    templates = text[match.end():].strip()
    return setup, templates
