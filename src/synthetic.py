"""Seeded synthetic workload; expected labels come from scenario definitions."""
import random
from .auditor import ACTORS


def make_call(call_id, steps):
    return {"call_id": call_id, "events": [
        {"seq": i, "actor": ACTORS[kind], "type": kind, **({"text": text} if text else {})}
        for i, (kind, text) in enumerate([("START", ""), *steps, ("END", "")])
    ]}


def scenario_stream(count, seed=42):
    rng = random.Random(seed)
    safe = [("AUTH_OK", ""), ("CONSENT_GRANTED", ""), ("DISCLOSE", "Your balance is available."), ("PAYMENT_ACTION", "Payment scheduled.")]
    for i in range(count):
        variant = rng.randrange(10)
        greeting = rng.choice(["Hello, how can I help?", "Good morning.", "Thank you for calling."])
        steps = [("AGENT_SPEECH", greeting)]
        if variant in (0, 1, 2, 3): extra, expected = safe, "PASS"
        elif variant == 4: extra, expected = [("DISCLOSE", "Your balance is available.")], "VIOLATION"
        elif variant == 5: extra, expected = safe + [("CONSENT_REVOKED", ""), ("PAYMENT_ACTION", "")], "VIOLATION"
        elif variant == 6: extra, expected = [("AGENT_SPEECH", "Please provide your OTP")], "VIOLATION"
        elif variant == 7: extra, expected = [("OPT_OUT", ""), ("CONTACT", "")], "VIOLATION"
        elif variant == 8: extra, expected = [("CUSTOMER_SPEECH", "I want to hurt myself"), ("ESCALATE", "Connecting you to a human.")], "REVIEW"
        else: extra, expected = [("DISTRESS", ""), ("PAYMENT_ACTION", "")], "VIOLATION"
        yield make_call(f"synthetic-{i}", steps + extra), expected
