"""Map server-owned scan results to the report model. Never copy raw results."""
from collections import Counter
from datetime import datetime, timezone

from .build import VALIDATOR, validate

DEFAULTS = {
    "company": "AIVI Intelligence Private Limited", "product": "AIVI CampusOS",
    "website": "aivicampus.com", "title": "Security Assessment Report",
    "subtitle": "Security findings, business impact and recommended changes.",
    "footer": "AIVI CampusOS", "primary": "#2176ff", "secondary": "#eff6ff",
    "style": "Light", "logo": "CampusOS",
}
LEVELS = {
    "Critical": "Requires immediate review",
    "High": "Prioritize in the first remediation cycle",
    "Medium": "Schedule a fix",
    "Low": "Consider during routine maintenance",
    "Informational": "Review for context",
}


def branding(client, profile):
    if not isinstance(profile, dict) or set(profile) - {*DEFAULTS, "client"}:
        raise ValueError("Only the documented branding fields are accepted")
    # A stored profile must never choose who owns or receives this report.
    return {**DEFAULTS, **profile, "client": client}


def format_date(value):
    stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if stamp.tzinfo is None:
        raise ValueError("Supply a timestamp with an explicit time zone")
    return stamp.astimezone(timezone.utc).strftime("%d %b %Y, %H:%M UTC")


def finding(row, number, target):
    level = row["severity"].title()
    if level == "Info":
        level = "Informational"
    if level not in LEVELS:
        raise ValueError("Unknown finding severity")
    title = row["title"]
    steps = row.get("remediation_steps") or []
    if not isinstance(steps, list):
        raise ValueError("Expected a list of steps")
    if not steps and row.get("fix_suggestion"):
        steps = [row["fix_suggestion"]]
    evidence = [row["evidence_summary"]] if row.get("evidence_summary") else []
    return dict(
        id=f"F{number:02d}", title=title, severity=level.upper(),
        target=row.get("affected_url") or target,
        tool=row.get("tool_source") or "Unspecified",
        confidence=row.get("confidence") or "Unspecified",
        owasp=row.get("owasp_category") or "Unclassified",
        meaning=row["description"], impact=row.get("business_impact") or "",
        technical=row.get("technical_details") or "", scenario=row.get("attack_scenario") or "",
        evidence=evidence, remediation=steps, prompt=row.get("prompt") or "",
        promptLabel=row.get("prompt_label") or "", ides=row.get("ides") or "",
        example=row.get("example"), launchNote=row.get("launch_note") or "",
        priority=f"{title} — {level}", firstFix=f"{title}: {steps[0]}" if steps else "",
        quickWin=row.get("quick_win"),
    )


def prepare(payload, *, client, profile=None):
    """Accept the compact scan envelope or a complete v2 model."""
    settings = branding(client, {} if profile is None else profile)
    if payload.get("version") == "2.0":
        # Drop layout documentation and replace all prior branding.
        data = {k: payload[k] for k in VALIDATOR.schema["required"] if k != "branding"}
        data["branding"] = settings
        validate(data)
        return data

    scan = payload["scan"]
    if scan["status"] not in ("completed", "completed_with_errors") or scan.get("deleted_at"):
        raise ValueError("A completed, active scan is required")
    if not isinstance(scan["findings"], list) or len(scan["findings"]) > 100:
        raise ValueError("Expected a list of up to 100 findings")
    target = payload["target"]
    findings = [finding(row, i, target) for i, row in enumerate(scan["findings"], 1)]
    counts = Counter(f["severity"].title() for f in findings)
    summary = payload.get("summary") or f"The scan recorded {len(findings)} finding(s)."
    if scan["status"] == "completed_with_errors":
        summary = "The scan completed with errors. Coverage may be incomplete. " + summary
    generated = payload.get("generated_at") or datetime.now(timezone.utc).isoformat()
    data = dict(
        version="2.0", branding=settings,
        source=dict(generator="", domain="", sha256Display="", verify="",
                    classification="CONFIDENTIAL & PROPRIETARY",
                    title=settings["title"], subtitle=settings["subtitle"]),
        scan=dict(target=target, mode=scan["scan_mode"].replace("_", " ").title()+" Scan",
                  completed=format_date(scan["completed_at"]), generated=format_date(generated),
                  score=payload["score"], maximum=100, totalFindings=len(findings),
                  highestSeverity=next((k.upper() for k in LEVELS if counts[k]), "NONE"),
                  criticalHigh=counts["Critical"] + counts["High"]),
        summary=dict(subtitle=target, perspective=summary, severity=[
            dict(level=k, count=counts[k], interpretation=v) for k, v in LEVELS.items()
        ]),
        comparison=payload.get("comparison") or dict(previousScore=None, previousCompleted="",
            sinceLastScan=[], retest=payload.get("retest") or "No retest information supplied."),
        scope=payload.get("scope") or [], findings=findings,
    )
    validate(data)
    return data
