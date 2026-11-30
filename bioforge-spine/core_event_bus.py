"""Minimal core event bus stub for BioForge Revenue spine.
RHNS gate is a no-op placeholder until full CMC is bound.
"""
import hashlib
import json
from datetime import datetime
from typing import Any, Callable

class EventBus:
    def __init__(self):
        self.subscribers: dict[str, list[Callable]] = {}
        self.ledger: list[dict] = []

    def subscribe(self, event_name: str, handler: Callable):
        self.subscribers.setdefault(event_name, []).append(handler)

    def emit(self, event_name: str, payload: dict, proof_hash: str | None = None):
        record = {
            "event": event_name,
            "payload": payload,
            "timestamp": datetime.utcnow().isoformat(),
            "proof_hash": proof_hash,
        }
        record["hash"] = hashlib.sha256(json.dumps(record, sort_keys=True).encode()).hexdigest()
        self.ledger.append(record)
        for handler in self.subscribers.get(event_name, []):
            handler(payload)
        return record

# Example walking skeleton wiring
if __name__ == "__main__":
    bus = EventBus()
    def on_lead(p):
        print("Lead captured:", p)
        bus.emit("lead.enriched", {"id": p.get("id"), "score": 0.87}, proof_hash="858ebb59...")
    bus.subscribe("lead.captured", on_lead)
    bus.emit("lead.captured", {"id": "lead_001", "source": "dfw_trades"}, proof_hash="858ebb59ce7421a2c8b2a585204b3cca0e117a0a9927f0fcbadb903aef248ad7")
    print("Ledger length:", len(bus.ledger))
