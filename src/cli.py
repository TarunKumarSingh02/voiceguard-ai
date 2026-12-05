"""Command line entry point; sample audit, streaming input, and benchmarking."""
import argparse
import json
from pathlib import Path
from .policy import Policy, DEFAULT_POLICY
from .batch import audit_batch, iter_jsonl, summarize
from .benchmark import benchmark

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--policy", type=Path, default=DEFAULT_POLICY)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("demo")
    a = sub.add_parser("audit")
    a.add_argument("input", type=Path)
    a.add_argument("--output", type=Path, required=True)
    b = sub.add_parser("benchmark")
    b.add_argument("--count", type=int, default=100000)
    b.add_argument("--seed", type=int, default=42)
    b.add_argument("--output", type=Path)
    args = parser.parse_args()
    policy = Policy.load(args.policy)
    if args.command == "benchmark":
        result = benchmark(policy, args.count, args.seed)
        payload = json.dumps(result, indent=2)
        if args.output: args.output.write_text(payload + "\n", encoding="utf-8")
        print(payload)
        return
    source = ROOT / "data" / "sample_calls.jsonl" if args.command == "demo" else args.input
    if args.command == "audit" and source.resolve() == args.output.resolve(): parser.error("input and output must differ")
    with source.open("rb") as handle:
        results = audit_batch(iter_jsonl(handle), policy)
        if args.command == "demo":
            def show():
                for result in results:
                    print(json.dumps(result.to_dict()))
                    yield result
            summary = summarize(show())
        else:
            with args.output.open("w", encoding="utf-8") as output:
                def write():
                    for result in results:
                        output.write(json.dumps(result.to_dict()) + "\n")
                        yield result
                summary = summarize(write())
    print(json.dumps(summary, indent=2))

if __name__ == "__main__": main()
