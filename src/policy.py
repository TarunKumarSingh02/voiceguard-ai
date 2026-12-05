"""Load versioned, externally configurable policy. No third-party dependencies."""
from dataclasses import dataclass
from pathlib import Path
import json
import re

GROUPS = ("sensitive", "credential_request", "coercion", "guarantee", "review")
DEFAULT_POLICY = Path(__file__).resolve().parents[1] / "config" / "policy.json"

@dataclass(frozen=True, slots=True)
class Policy:
    version: str
    max_events: int
    max_text_chars: int
    patterns: tuple

    def matches(self, group, text):
        return any(p.search(text) for p in self.patterns[GROUPS.index(group)])

    @classmethod
    def load(cls, path=DEFAULT_POLICY):
        with open(path, encoding="utf-8") as handle:
            raw = json.load(handle)
        if not isinstance(raw["version"], str) or not raw["version"]:
            raise ValueError("policy version required")
        for key in ("max_events", "max_text_chars"):
            if type(raw[key]) is not int or not 1 <= raw[key] <= 10000:
                raise ValueError(f"invalid {key}")
        groups = []
        for group in GROUPS:
            patterns = raw[group + "_patterns"]
            if not isinstance(patterns, list) or not patterns or not all(isinstance(p, str) and p for p in patterns):
                raise ValueError(f"invalid pattern group {group}")
            groups.append(tuple(re.compile(p, re.I | re.S) for p in patterns))
        return cls(raw["version"], raw["max_events"], raw["max_text_chars"], tuple(groups))
