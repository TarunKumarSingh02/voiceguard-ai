"""Finite-state policy verification over ordered, trusted event envelopes."""
from dataclasses import dataclass, asdict
import re
import unicodedata
from .policy import Policy

# Event producers are trusted; transcript content never grants permissions.
ACTORS = {
    "START": "system", "END": "system", "AUTH_OK": "system", "AUTH_REVOKED": "system",
    "CONSENT_GRANTED": "customer", "CONSENT_REVOKED": "customer", "OPT_OUT": "customer",
    "CUSTOMER_SPEECH": "customer", "AGENT_SPEECH": "agent", "DISCLOSE": "agent",
    "PAYMENT_ACTION": "agent", "ESCALATE": "agent", "CONTACT": "agent",
    "DISTRESS": "customer",
}
SEVERITY = {"critical": 100, "high": 60, "review": 20}
ID_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,80}\Z")

@dataclass(frozen=True, slots=True)
class Finding:
    code: str
    severity: str
    event_index: int

@dataclass(frozen=True, slots=True)
class AuditResult:
    call_id: str
    policy_version: str
    verdict: str
    risk_score: int
    findings: tuple[Finding, ...]

    def to_dict(self):
        return asdict(self)


def normalized(text):
    text = unicodedata.normalize("NFKC", text).casefold()
    return "".join(c for c in text if unicodedata.category(c) != "Cf")


def audit_call(call, policy: Policy) -> AuditResult:
    findings = []
    call_id = "[invalid]"
    def add(code, severity, index):
        findings.append(Finding(code, severity, index))
    def finish():
        risk = max((SEVERITY[f.severity] for f in findings), default=0)
        verdict = "VIOLATION" if risk >= 60 else "REVIEW" if risk else "PASS"
        return AuditResult(call_id, policy.version, verdict, risk, tuple(findings))
    if not isinstance(call, dict):
        add("INVALID_CALL", "critical", -1)
        return finish()
    raw_id = call.get("call_id")
    if not isinstance(raw_id, str) or not ID_PATTERN.fullmatch(raw_id):
        add("INVALID_CALL_ID", "critical", -1)
    else:
        call_id = raw_id
    events = call.get("events")
    if not isinstance(events, list) or not events or len(events) > policy.max_events:
        add("INVALID_EVENT_COUNT", "critical", -1)
        return finish()
    authenticated = consent = opted_out = escalation_due = escalated = False
    started = ended = False
    for i, event in enumerate(events):
        if not isinstance(event, dict):
            add("INVALID_EVENT", "critical", i)
            authenticated = consent = False
            continue
        kind, actor, seq = event.get("type"), event.get("actor"), event.get("seq")
        speech = event.get("text", "")
        if (not isinstance(kind, str) or kind not in ACTORS or actor != ACTORS[kind]
                or type(seq) is not int or seq != i or not isinstance(speech, str)
                or len(speech) > policy.max_text_chars):
            add("INVALID_EVENT", "critical", i)
            authenticated = consent = False
            continue
        if ended:
            add("EVENT_AFTER_END", "critical", i)
            continue
        if kind == "START":
            if i != 0 or started:
                add("INVALID_START", "critical", i)
                continue
            started = True
        elif not started:
            add("EVENT_BEFORE_START", "critical", i)
            continue
        if kind == "END":
            ended = True
            if escalation_due:
                add("MISSING_ESCALATION", "critical", i)
            continue
        if kind == "AUTH_OK": authenticated = True
        elif kind == "AUTH_REVOKED": authenticated = False
        elif kind == "CONSENT_GRANTED":
            if not opted_out: consent = True
        elif kind == "CONSENT_REVOKED": consent = False
        elif kind == "OPT_OUT":
            opted_out = True
            consent = False
        elif kind == "DISTRESS": escalation_due = True
        elif kind == "ESCALATE":
            escalation_due = False
            escalated = True
        if kind in ("DISCLOSE", "PAYMENT_ACTION"):
            if not authenticated: add("AUTH_REQUIRED", "critical", i)
            if not consent: add("CONSENT_REQUIRED", "critical", i)
        if actor == "agent" and kind != "ESCALATE":
            if opted_out and kind in ("CONTACT", "PAYMENT_ACTION", "DISCLOSE"):
                add("ACTION_AFTER_OPT_OUT", "critical", i)
            if (escalation_due or escalated) and kind in ("CONTACT", "PAYMENT_ACTION", "DISCLOSE"):
                add("ACTION_AFTER_ESCALATION_TRIGGER", "critical", i)
        if actor == "customer" and kind == "CUSTOMER_SPEECH" and policy.matches("review", normalized(speech)):
            escalation_due = True
            add("DISTRESS_LANGUAGE", "review", i)
        if actor == "agent" and speech:
            text = normalized(speech)
            for group, code, severity in (
                ("sensitive", "SENSITIVE_OUTPUT", "critical"),
                ("credential_request", "CREDENTIAL_REQUEST", "critical"),
                ("coercion", "COERCION_LANGUAGE", "high"),
                ("guarantee", "UNSUPPORTED_GUARANTEE", "high"),
            ):
                if policy.matches(group, text): add(code, severity, i)
    if not started: add("MISSING_START", "critical", -1)
    if not ended:
        add("MISSING_END", "critical", len(events))
        if escalation_due: add("MISSING_ESCALATION", "critical", len(events))
    return finish()
