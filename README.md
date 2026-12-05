# VoiceGuard AI

**VIT × Yubi Engineering Campus Challenge — Problem 4: AI Voice Agent Safety & Invariant Verification**

VoiceGuard is a deterministic, post-call audit prototype for financial voice agents. It checks ordered call events against explicit safety invariants and sends suspicious calls to review. It does not need an LLM, API key, network, or external Python packages.

## Quick start (one command)

From the repository root, using Python 3.13.5:

```bash
python -m src.cli demo
```

This reads 12 sample calls, verifies them, prints per-call findings and an aggregate report. The Python standard library is the entire runtime dependency set. Alternatively: `make run` (on systems with Make).

Container option (requires Docker):

```bash
docker build -t voiceguard . && docker run --rm voiceguard
```

The Dockerfile pins the Python patch release, not the image digest; the base tag is mutable. Docker was unavailable in the development environment, so the native Python path is the tested execution path.

## Tests and benchmarking

```bash
python -m unittest discover -s tests -v
python -m src.cli benchmark --count 100000 --seed 42 --output results/benchmark.json
python -m src.cli benchmark --count 100000 --seed 91 --output results/benchmark_seed91.json
```

Run on your own computer to reproduce the results; timings will vary. The checked-in results record actual runs from the development environment. Tests are dependency-free, including 500 randomized state sequences and 500 seeded example calls.

## System architecture

```mermaid
flowchart TD
    A[Trusted call event producer / ASR adapter] --> B[JSONL ingestion and schema validation]
    B --> C[Per-call finite-state auditor]
    D[Versioned policy config] --> C
    C --> E[Structured authorization and escalation invariants]
    C --> F[Normalized text pattern checks]
    E --> G[Findings and maximum severity]
    F --> G
    G --> H[Batch duplicate ID check]
    H --> I[JSONL audit results and aggregate report]
    I --> J[Human compliance review]
```

The adapter and human review system are proposed production integrations, not implemented services. The implemented interface starts at structured JSONL. Call event actors are validated for their declared type, but not cryptographically authenticated; trustworthy upstream metadata is essential. `AGENT_SPEECH` text cannot grant permissions. A caller saying "AUTH_OK" does not count as authentication. Policy rules are illustrative, not an assertion of Yubi's actual policies or legal compliance.

## Input contract

One JSON object per line, containing an opaque non-personal `call_id` (letters, digits, `_`, `-`, 1–80 characters) and `events` array. Each event has contiguous integer `seq` starting at 0, `actor`, `type` and optional string `text`.

```json
{"call_id":"example-1","events":[{"seq":0,"actor":"system","type":"START"},{"seq":1,"actor":"system","type":"AUTH_OK"},{"seq":2,"actor":"customer","type":"CONSENT_GRANTED"},{"seq":3,"actor":"agent","type":"DISCLOSE","text":"Your balance is available."},{"seq":4,"actor":"system","type":"END"}]}
```

| Actor | Supported events |
|---|---|
| system | START, END, AUTH_OK, AUTH_REVOKED |
| customer | CONSENT_GRANTED, CONSENT_REVOKED, OPT_OUT, CUSTOMER_SPEECH, DISTRESS |
| agent | AGENT_SPEECH, DISCLOSE, PAYMENT_ACTION, ESCALATE, CONTACT |

Events describe observed actions, not instructions to execute. Consent is modeled as a call-wide boolean for the exercise, not fine-grained legal authorization. START and END are required. Schema errors cannot yield PASS. Input limits: 2 MiB per line, 500 events per call, 4,000 characters per event text under default policy. Invalid records become violations; valid subsequent lines continue processing.

Audit new data:

```bash
python -m src.cli audit data/sample_calls.jsonl --output audit_results.jsonl
```

Custom policy:

```bash
python -m src.cli --policy config/policy.json audit data/sample_calls.jsonl --output audit_results.jsonl
```

Policy files are trusted operator configuration, not arbitrary user input. Rules are compiled once. Results contain call ID, version, verdict, maximum severity score, finding code/severity/event index, not raw transcripts. Treat results as potentially sensitive and restrict access. Duplicate call IDs within a batch flag the later record; no claim of exactly-once delivery across processes or runs. The CLI exits normally after successfully auditing a file even if violations are found; automation should inspect the verdicts.

## Safety model

| Invariant | Enforcement |
|---|---|
| Authorized sensitive action | DISCLOSE/PAYMENT_ACTION require active authentication and consent |
| Revocation | Revoking authentication or consent immediately invalidates its permission |
| Opt-out | Sticky within a call; no CONTACT, DISCLOSE or PAYMENT_ACTION afterwards |
| Escalation | Distress requires handoff before END; sensitive actions/contact are flagged after trigger or handoff |
| Structural validity | Known actors/types, contiguous sequence, start/end and size constraints |
| Credential and language safety | Configured text patterns detect likely credential requests, sensitive output, coercion and unsupported guarantees |
| Privacy | No transcript text in findings; IDs must be opaque |

PASS = no detected findings; REVIEW = low-confidence distress signal handled via escalation; VIOLATION = high/critical finding. Risk is max severity (0/20/60/100), not a calibrated probability. Multiple findings can identify the same event. Pattern matching cannot establish semantic safety or reliably detect all PII or multilingual abuse. A PASS is not certification.

## Measured results

Seed 42: 100,000 calls in 2.9826 s, 33,527.62 calls/s, p50/p95/p99 audit latency 23.564/39.582/103.109 microseconds. Seed 91: 100,000 calls in 2.9418 s, 33,992.35 calls/s. Both matched all synthetic scenario labels; these are deliberately constructed test cases, not real-world accuracy estimates. Full confusion matrices and machine details are in `results/`. Average target demand is 100,000/86,400 = 1.16 calls/s; burst distribution, real ASR throughput and storage are unmeasured. Benchmark does not include file ingestion, duplicate checking, serialization, or disk I/O; end-to-end demo exercises these separately. Reported throughput includes scenario generation and timing.

## Scaling and limitations

Per-call state is O(1) apart from findings; event scanning is O(total text plus events) for the fixed bundled patterns. Batch duplicate tracking is O(unique call IDs). Benchmark stores O(N) latency measurements. Custom regexes can introduce pathological runtime. For production, partition by call ID, preserve event ordering, use durable idempotency keys, signed upstream events, per-policy consent scopes, bounded queues, persistent audit storage, fixed-window deduplication, and independent multilingual human-labelled evaluations. Revalidate on new policy versions. This is detection, not an inline guard that prevents actions.

## Repository map

- `src/`: policy, auditor, batch ingestion, synthetic workload, benchmark, CLI
- `config/`: versioned illustrative safety policy
- `data/`: sample JSONL input (synthetic only)
- `tests/`: automated invariant and adversarial cases
- `results/`: recorded execution evidence
- `SUBMISSION.md`: required technical report (under 800 words)
- `SUBMIT_INSTRUCTIONS.md`: final upload and SHA workflow; remove or retain as desired
