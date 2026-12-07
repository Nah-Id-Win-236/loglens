"""Deterministic exception extraction and conservative debugging guidance."""

import hashlib
import json
import re
from uuid import uuid4

from .schemas import Evidence, Incident

EXCEPTION = re.compile(
    r"(?:^|[\s\]])(?P<kind>(?:[A-Za-z_]\w*\.)*[A-Za-z_]\w*(?:Error|Exception)|Exception|SystemExit|KeyboardInterrupt)(?::\s*(?P<message>.*))?$"
)
LEVEL = re.compile(r"\b(ERROR|CRITICAL|FATAL|WARNING|WARN)\b[\s:\]-]*(.*)")

GUIDANCE = {
    "KeyError": (
        "A mapping lookup requested a key that was absent.",
        "An input payload or configuration may be missing a required field.",
        [
            "Inspect the mapping and requested key at the cited frame.",
            "Validate required fields at the input boundary; use a default only if absence is valid.",
        ],
    ),
    "TypeError": (
        "Python rejected an operation or call because its types or arguments were incompatible.",
        "An unexpected input type or a mismatched function signature may have reached this code.",
        [
            "Inspect argument types and the function signature at the cited frame.",
            "Check upstream parsing and distinguish None from a valid value.",
        ],
    ),
    "ValueError": (
        "An operation received a value it could not accept.",
        "Parsing or validation may be receiving malformed or out-of-range input.",
        [
            "Inspect the failing value and the operation's accepted format.",
            "Add boundary validation and a regression case for this input.",
        ],
    ),
    "ModuleNotFoundError": (
        "Python could not locate an imported module.",
        "The active interpreter may differ from the project's environment, or a dependency is missing.",
        [
            "Compare the running interpreter with the project's virtual environment.",
            "Check declared dependencies and installation in that environment.",
        ],
    ),
    "FileNotFoundError": (
        "A requested filesystem path was not found.",
        "The configured path, working directory, or expected input file may be incorrect.",
        [
            "Check the resolved path and current working directory.",
            "Confirm the file exists in this environment; avoid assuming a developer-specific path.",
        ],
    ),
    "PermissionError": (
        "The operating system denied the requested access.",
        "The process may lack access to the target resource, or another process may hold it.",
        [
            "Inspect the target resource and the process identity.",
            "Check permissions and file locks before changing access settings.",
        ],
    ),
    "ZeroDivisionError": (
        "An arithmetic operation attempted division by zero.",
        "A denominator derived from empty or unexpected input may have reached this operation.",
        [
            "Trace the denominator at the failing frame.",
            "Define the intended behaviour for zero or empty input and add a regression test.",
        ],
    ),
    "IndexError": (
        "A sequence access used an index outside its valid range.",
        "A sequence may be empty or shorter than the calling code expects.",
        [
            "Inspect sequence length and the index at the cited frame.",
            "Check loop boundaries and validate empty-input behaviour.",
        ],
    ),
    "AttributeError": (
        "An object did not provide the requested attribute.",
        "An unexpected object type, including None, may have reached this code.",
        [
            "Inspect the object's type and the attribute at the cited frame.",
            "Trace the return value that produced this object and validate the boundary.",
        ],
    ),
    "JSONDecodeError": (
        "The JSON decoder rejected the input document.",
        "The response or file may contain malformed JSON, an empty body, or non-JSON content.",
        [
            "Inspect the input and response content type without exposing secrets.",
            "Check HTTP status before decoding and handle malformed responses explicitly.",
        ],
    ),
    "ConnectionRefusedError": (
        "A network connection attempt was refused.",
        "The destination service may be stopped, listening elsewhere, or blocked.",
        [
            "Check the configured host and port and whether the service is listening.",
            "Inspect service health and network reachability before adding retries.",
        ],
    ),
    "TimeoutError": (
        "An operation exceeded its allowed waiting time.",
        "A slow dependency, resource contention, or unsuitable timeout may be involved.",
        [
            "Identify the timed-out operation and inspect dependency latency.",
            "Check resource saturation and retry behaviour before increasing the timeout.",
        ],
    ),
    "OperationalError": (
        "A database operation failed at runtime.",
        "Database availability, locking, schema state, or connection configuration may be involved.",
        [
            "Read the exact database error and check connection health.",
            "Check locks, schema migrations and transaction lifetime as appropriate.",
        ],
    ),
}


def normalize(message: str) -> str:
    message = re.sub(r"\b[0-9a-f]{8}-[0-9a-f-]{27,}\b", "<id>", message, flags=re.I)
    message = re.sub(r"\b0x[0-9a-f]+\b", "<address>", message, flags=re.I)
    return re.sub(r"\b\d+(?:\.\d+)?\b", "<n>", message).strip().lower()


def _logical_lines(text: str) -> tuple[list[str], list[int]]:
    """Decode common JSONL records while retaining physical source line numbers."""
    logical, origins = [], []
    for index, source in enumerate(text.splitlines()):
        decoded = None
        if source.lstrip().startswith("{"):
            try:
                decoded = json.loads(source)
            except (ValueError, TypeError):
                pass
        if not isinstance(decoded, dict):
            logical.append(source)
            origins.append(index)
            continue
        level = str(
            decoded.get("level", decoded.get("levelname", decoded.get("severity", "")))
        ).upper()
        message = decoded.get("message", decoded.get("msg", ""))
        exception = decoded.get("exc_info", decoded.get("exception", decoded.get("traceback", "")))
        if isinstance(exception, dict):
            stack = exception.get("stacktrace", exception.get("stack", ""))
            kind = exception.get("type", "Exception")
            detail = exception.get("message", "")
            exception = f"{stack}\n{kind}: {detail}"
        # An explicit informational level must not become an error merely because
        # the message quotes the word ERROR. Exception fields remain meaningful.
        if level and level not in {"ERROR", "CRITICAL", "FATAL", "WARNING", "WARN"}:
            message = ""
        parts = []
        if isinstance(message, str) and message and not exception:
            parts.append(f"{level} {message}" if level else message)
        if isinstance(exception, str) and exception:
            parts.append(exception)
        if not parts:
            continue
        for line in "\n".join(parts).splitlines():
            logical.append(line)
            origins.append(index)
    return logical, origins


def extract_incidents(text: str) -> list[Incident]:
    groups: dict[str, Incident] = {}
    source_lines = text.splitlines()
    lines, origins = _logical_lines(text)
    trace_start: int | None = None
    trace_frame: int | None = None
    for index, line in enumerate(lines):
        if "Traceback (most recent call last):" in line:
            trace_start, trace_frame = index, None
            continue
        if trace_start is not None and re.search(r'\bFile ".*", line \d+', line):
            trace_frame = index
        match = EXCEPTION.search(line.strip())
        level = LEVEL.search(line)
        if (
            level
            and not match
            and index + 1 < len(lines)
            and "Traceback (most recent call last):" in lines[index + 1]
        ):
            # A log preamble followed by a traceback describes the same event.
            continue
        if match:
            kind = match["kind"].split(".")[-1]
            message = match["message"] or kind
            severity = "error"
        elif level:
            kind = "LogWarning" if level[1] in {"WARNING", "WARN"} else "LogError"
            message = level[2] or level[1]
            severity = "warning" if kind == "LogWarning" else "error"
        else:
            # Avoid attaching a stale traceback frame to an unrelated later log entry.
            if not line.strip() and trace_start is not None and index - trace_start > 80:
                trace_start, trace_frame = None, None
            continue
        frame_text = lines[trace_frame].strip() if match and trace_frame is not None else ""
        fingerprint = hashlib.sha256(
            f"{kind}|{normalize(message)}|{frame_text}".encode()
        ).hexdigest()[:16]
        evidence_indices = [index]
        if match and trace_frame is not None:
            evidence_indices = [trace_frame, index]
            if trace_frame + 1 < index and lines[trace_frame + 1].strip():
                evidence_indices.insert(1, trace_frame + 1)
        source_indices = list(dict.fromkeys(origins[i] for i in evidence_indices))
        evidence = [Evidence(line=i + 1, text=source_lines[i][:1500]) for i in source_indices]
        if fingerprint in groups:
            groups[fingerprint].occurrences += 1
            if len(groups[fingerprint].evidence) < 8:
                groups[fingerprint].evidence.append(evidence[-1])
        else:
            observation, hypothesis, checks = GUIDANCE.get(
                kind,
                (
                    "The log contains an explicit warning or failure message.",
                    "The available message is insufficient to establish a root cause.",
                    [
                        "Inspect the cited lines and surrounding execution context.",
                        "Reproduce the failure in a controlled environment and collect a full traceback.",
                    ],
                ),
            )
            groups[fingerprint] = Incident(
                id=uuid4().hex,
                fingerprint=fingerprint,
                kind=kind,
                severity=severity,
                message=message[:1500],
                occurrences=1,
                evidence=evidence,
                observation=observation,
                hypothesis=hypothesis,
                checks=checks,
            )
        if match:
            trace_start, trace_frame = None, None
    return sorted(groups.values(), key=lambda x: (x.severity != "error", -x.occurrences))
