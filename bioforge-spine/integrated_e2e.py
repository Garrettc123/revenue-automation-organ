#!/usr/bin/env python3
"""Integrated e2e: RevenueIntakeOrgan wired to spine core_event_bus (dry-run).

Adapter bridges organ's .on/.emit to spine EventBus.subscribe/.emit.
"""
from revenue_intake import RevenueIntakeOrgan, CMC, AuditLedger
from core_event_bus import EventBus as SpineBus

class BusAdapter:
    def __init__(self, spine: SpineBus):
        self.spine = spine
    def on(self, name, handler):
        self.spine.subscribe(name, handler)
    def emit(self, name, payload):
        self.spine.emit(name, payload)

def main():
    audit = AuditLedger()
    cmc = CMC()
    spine = SpineBus()
    bus = BusAdapter(spine)
    organ = RevenueIntakeOrgan(audit=audit, cmc=cmc, bus=bus)

    gated = []
    spine.subscribe("lead.gated", lambda p: gated.append(p))

    organ.provision()
    organ.activate()
    print("state:", organ.healthcheck())

    samples = [
        {"source": "web", "contact": "hvac@example.com", "vertical": "hvac", "raw_text": "AC not cooling ASAP urgent"},
        {"source": "referral", "contact": "roof@example.com", "vertical": "roofing", "raw_text": "need quote emergency"},
        {"source": "web", "contact": "plumb@example.com", "vertical": "plumbing", "raw_text": "leak"},
    ]
    for s in samples:
        organ.capture(s)

    print("leads processed:", len(organ.leads))
    print("gated for LLA-47:", len(gated))
    print("spine ledger:", len(spine.ledger))
    print("detach:", organ.detach())
    print("audit verify:", audit.verify())

if __name__ == "__main__":
    main()
