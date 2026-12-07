"""Best-effort redaction before persistence, retrieval, or model requests.

This is intentionally transparent pattern matching, not a claim of complete DLP.
"""

import re


def _mask_assignment(match):
    value = match[2]
    if value.startswith("[REDACTED]") or value.strip("\"'") in {"[REDACTED]", "[TOKEN]"}:
        return match[0]
    quote = value[0] if value.startswith(('"', "'")) else ""
    return match[1] + quote + "[REDACTED]" + quote


PATTERNS = [
    (
        re.compile(
            r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----.*?-----END (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
            re.S,
        ),
        lambda match: "[PRIVATE_KEY]" + "".join(re.findall(r"\r\n|\r|\n", match[0])),
    ),
    (
        re.compile(
            r"\b(?:sk-(?:proj-)?[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b"
        ),
        "[TOKEN]",
    ),
    (
        re.compile(r"(?i)(\b(?:authorization\s*[:=]\s*)?bearer\s+)[A-Za-z0-9._~+/=-]+"),
        r"\1[REDACTED]",
    ),
    (
        re.compile(
            r"""(?i)(["']?\b(?:api[_-]?key|password|passwd|secret|access[_-]?token|refresh[_-]?token|token)["']?\s*[:=]\s*)("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|[^\s,;}\]]+)"""
        ),
        _mask_assignment,
    ),
    (re.compile(r"(?i)([a-z][a-z0-9+.-]*://)[^\s/@]+:[^\s/@]+@"), r"\1[REDACTED]@"),
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[EMAIL]"),
    (re.compile(r"(?i)([A-Z]:\\{1,2}Users\\{1,2})[^\\\r\n\"']+"), r"\1[USER]"),
    (re.compile(r"(/(?:home|Users)/)[^/\s\"']+"), r"\1[USER]"),
]


def redact(text: str) -> tuple[str, int]:
    total = 0
    for pattern, replacement in PATTERNS:

        def replace(match, replacement=replacement):
            nonlocal total
            masked = replacement(match) if callable(replacement) else match.expand(replacement)
            total += int(masked != match[0])
            return masked

        text = pattern.sub(replace, text)
    # Preserve line numbers; remove terminal control sequences and unsafe controls.
    text = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", text)
    text = "".join(c for c in text if c in "\n\r\t" or ord(c) >= 32)
    return text, total
