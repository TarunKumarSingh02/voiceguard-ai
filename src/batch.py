"""Bounded-line JSONL ingestion; deterministic, privacy-minimized results."""
import json
from collections import Counter
from .auditor import audit_call, AuditResult, Finding

MAX_LINE_BYTES = 2 * 1024 * 1024


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def iter_jsonl(handle):
    while True:
        line = handle.readline(MAX_LINE_BYTES + 1)
        if not line: return
        if len(line) > MAX_LINE_BYTES:
            while not line.endswith(b"\n"):
                line = handle.readline(MAX_LINE_BYTES + 1)
                if not line: break
            yield None
            continue
        try:
            yield json.loads(line, object_pairs_hook=unique_object)
        except (ValueError, UnicodeError, RecursionError):
            yield None


def audit_batch(calls, policy):
    seen = set()
    for call in calls:
        result = audit_call(call, policy)
        if result.call_id != "[invalid]":
            if result.call_id in seen:
                result = AuditResult(result.call_id, policy.version, "VIOLATION", 100,
                                     result.findings + (Finding("DUPLICATE_CALL_ID", "critical", -1),))
            seen.add(result.call_id)
        yield result


def summarize(results):
    verdicts, findings = Counter(), Counter()
    for result in results:
        verdicts[result.verdict] += 1
        findings.update(f.code for f in result.findings)
    return {"total": sum(verdicts.values()), "verdicts": {k: verdicts[k] for k in ("PASS", "REVIEW", "VIOLATION")}, "findings": dict(sorted(findings.items()))}
