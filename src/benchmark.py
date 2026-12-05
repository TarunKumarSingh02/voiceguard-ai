"""Measure actual audit timings and independently specified scenario labels."""
from collections import Counter
from time import perf_counter_ns
import math
import os
import platform
import sys
from .auditor import audit_call
from .synthetic import scenario_stream


def benchmark(policy, count=100000, seed=42):
    if not 1 <= count <= 1000000: raise ValueError("count must be 1..1000000")
    latencies, matrix = [], Counter()
    start = perf_counter_ns()
    for call, expected in scenario_stream(count, seed):
        t = perf_counter_ns()
        result = audit_call(call, policy)
        latencies.append(perf_counter_ns() - t)
        matrix[(expected, result.verdict)] += 1
    elapsed = (perf_counter_ns() - start) / 1e9
    latencies.sort()
    def percentile(p): return round(latencies[max(0, math.ceil(p * count) - 1)] / 1000, 3)
    labels = ("PASS", "REVIEW", "VIOLATION")
    tp = matrix[("VIOLATION", "VIOLATION")]
    fp = sum(matrix[(x, "VIOLATION")] for x in labels if x != "VIOLATION")
    fn = sum(matrix[("VIOLATION", x)] for x in labels if x != "VIOLATION")
    return {"calls": count, "seed": seed, "policy_version": policy.version, "elapsed_seconds": round(elapsed, 4),
            "throughput_calls_per_second": round(count / elapsed, 2), "audit_latency_us": {"p50": percentile(.5), "p95": percentile(.95), "p99": percentile(.99)},
            "accuracy": sum(matrix[(x,x)] for x in labels) / count,
            "violation_precision": tp / (tp+fp) if tp+fp else None, "violation_recall": tp / (tp+fn) if tp+fn else None,
            "confusion_matrix": {x: {y: matrix[(x,y)] for y in labels} for x in labels},
            "environment": {"python": sys.version.split()[0], "os": platform.platform(), "machine": platform.machine(), "logical_cpus": os.cpu_count(), "workers": 1},
            "scope": "Seeded structured synthetic events, in-memory single process; throughput includes generation and timing; latency excludes generation and I/O."}
