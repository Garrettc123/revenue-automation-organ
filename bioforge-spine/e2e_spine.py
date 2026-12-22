#!/usr/bin/env python3
"""Minimal end-to-end Revenue spine orchestrator (dry-run).

Wires: intake organ → enrich → CMC gate → gated event (LLA-47 signal).
No live Stripe, no outbound, no secrets. Suitable for qualification dry-run.
"""
from revenue_intake import RevenueIntakeOrgan, EventBus, AuditLedger, CMC

def main():
    audit = AuditLedger()
    cmc = CMC()
    bus = EventBus()
    organ = RevenueIntakeOrgan(audit=audit, cmc=cmc, bus=bus)

    gated = []
    def on_gated(p):
        gated.append(p)
    bus.on("lead.gated", on_gated)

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
    print("audit rows:", len(audit.rows))
    print("detach result:", organ.detach())
    print("final audit verify:", audit.verify())

if __name__ == "__main__":
    main()
