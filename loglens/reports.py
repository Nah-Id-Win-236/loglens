from .schemas import Analysis


def text_report(analysis: Analysis) -> str:
    report = [
        "LOGLENS INVESTIGATION",
        f"File: {analysis.filename}",
        f"Created: {analysis.created_at}",
        f"Mode: {analysis.ai_status}",
        f"Redaction matches: {analysis.redactions}",
        "",
        "Hypotheses are unverified. Similarity scores are not probabilities.",
        "Demo cases are synthetic.",
        "",
    ]
    if not analysis.incidents:
        report.append(
            "No supported error or warning signatures detected; application health is unknown."
        )
    for incident in analysis.incidents:
        report.extend(
            [
                f"{incident.kind} ({incident.occurrences} occurrences)",
                incident.message,
                "",
                "EVIDENCE",
                *[f"L{e.line}: {e.text}" for e in incident.evidence],
                "",
                "OBSERVATION",
                incident.observation,
                "POSSIBLE CAUSE",
                incident.hypothesis,
                "CHECK NEXT",
                *[f"- {check}" for check in incident.checks],
            ]
        )
        if incident.ai:
            report.extend(
                [
                    "LOCAL AI HYPOTHESIS",
                    incident.ai.hypothesis,
                    f"Evidence: {incident.ai.evidence_lines}",
                    *[f"- {check}" for check in incident.ai.checks],
                ]
            )
        for case in incident.matches:
            report.extend(
                [
                    "SIMILAR CASE",
                    f"{case.title} ({case.source}; similarity {case.similarity:.2f})",
                    case.resolution,
                ]
            )
        if incident.resolution:
            report.extend(["USER-RECORDED RESOLUTION", incident.resolution])
        report.extend(["", "---", ""])
    return "\n".join(report)
