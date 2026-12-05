# Problem 4 – AI Voice Agent Safety & Invariant Verification

**Candidate Name:** [TARUN KUMAR SINGH]  
**Institution & Roll Identifier:** [VIT BHOPAL | 23BCE11421]  
**GitHub Repository Link:** [https://github.com/TarunKumarSingh02/voiceguard-ai]  
**Target Commit Hash:** [bff6d372362bf47a41fa6c1b41b7fb45df367bc6]

## 1. Problem Definition
Audit autonomous financial voice-agent calls against safety policies at 100,000 calls/day. VoiceGuard checks structured, ordered interaction events and flags potentially harmful speech. It distinguishes verified actions from untrusted transcript text. The prototype assumes trusted event provenance and illustrative policies, because real Yubi policy and call datasets were not supplied.

## 2. Solution Approach with use case
1. A call producer emits JSONL records containing an opaque call identifier and ordered events.
2. The auditor validates schema, actor/type consistency, ordering and limits.
3. A state machine checks sensitive actions against authentication, consent, opt-out and escalation status. Normalized speech is checked using configurable patterns.
4. The system emits PASS, REVIEW or VIOLATION, finding codes and event positions; operators review flagged records.

Example: an agent discloses account information after consent revocation. The auditor reports CONSENT_REQUIRED even when prior authentication succeeded. Deterministic rules favor repeatability and low cost over semantic coverage; human review remains necessary.

## 3. User Interface Design
A command-line interface supports sample execution, external JSONL auditing, custom policy files and benchmarking. Outputs are structured per-call findings and aggregate counts, enabling downstream dashboard or case-management integration without exposing transcript text.

## 4. System Architecture & Technical Approach
Python standard library modules separate policy loading, auditing, streaming ingestion, generation and benchmarking. The state machine tracks authentication, consent, sticky opt-out, call lifecycle and escalation obligations. A fixed policy maps event types to permitted actors. Compiled regular expressions run on NFKC-normalized, case-folded text with Unicode format characters removed. Findings have severity weights 20, 60 or 100; risk is the maximum weight, not a probability. PASS requires zero findings. The engine scans each call once; with fixed bundled patterns, work is proportional to event count and text length. Calls have independent local state. No third-party dependencies or external inference services are required.

## 5. Invariants, Concurrency & Edge Conditions
Sensitive actions require active authentication and consent. Opt-out is irreversible within a call. Distress triggers mandatory escalation before END; further sensitive actions/contact are flagged after trigger or handoff. Malformed input, spoofed actor/type combinations, incorrect sequences, missing boundaries, oversized records and repeated IDs cannot silently pass the relevant checks. The later duplicate record is flagged within the current batch. Twenty-six automated tests include 500 randomized state sequences and 500 seeded scenario calls. Execution is sequential; call-level state isolation enables future partitioning. Actor labels are not authenticated by this prototype.

## 6. Empirical Benchmarks & Performance Metrics
On Windows 11 AMD64, Python 3.14.10, 16 logical CPUs, one worker, 100,000 synthetic calls (seed 42) took 2.7012 seconds: 37,021.03 calls/s. Audit latency p50/p95/p99 was 23.0/41.2/73.6 microseconds. Accuracy, violation precision and recall were 1.0 on these generated labels, not on real-world calls. Throughput includes generation and timing, excludes disk I/O and batch deduplication; audit latency excludes generation. Earlier Linux/Python 3.13.5 runs (seeds 42 and 91) achieved 33,527.62 and 33,992.35 calls/s. Average target load is 1.16 calls/s. The Windows demo completed and 26 tests executed in 0.062 seconds; the Linux suite passed. Docker execution has not been verified.

## 7. Trade-Off Analysis & Scalability Limits
Deterministic verification sacrifices language coverage; pattern-based speech checks can miss paraphrases and produce false positives. Consent is a simplified call-wide flag. The engine cannot enforce real-time prevention. At 1 million calls/day, burst traffic, ASR and storage may dominate; per-batch ID tracking and benchmark latency arrays grow linearly. Partition by call ID, preserve event order, add durable deduplication, authenticated event producers, bounded queues, scoped permissions and independent multilingual validation. Trusted policy configuration avoids arbitrary regex execution.

## 8. AI Assistance Audit Log
OpenAI ChatGPT (GPT-6.2) generated the initial code, tests and documentation. Initial JSON ingestion used Python's default parser, which silently accepted repeated object keys (e.g., conflicting actor fields). A regression test failed because the last key replaced the first. The parser was corrected using an object_pairs_hook that rejects duplicate keys. The regression and full 26-test suite then passed. Candidate should reproduce tests and review assumptions before submission.
