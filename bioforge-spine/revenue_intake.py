#!/usr/bin/env python3
"""BioForge Revenue Intake organ — minimal walking-skeleton implementation.

Lifecycle hooks, event bus stub, CMC gate, and detach path.
No live charges. CMC commit required before any money or outbound hop.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Tuple

class AuditLedger:
    def __init__(self):
        self.rows: List[Dict] = []
    def append(self, kind: str, data: Dict) -> None:
        self.rows.append({
            "ts": datetime.now(timezone.utc).isoformat(),
            "kind": kind,
            "data": data,
            "hash": hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()[:16],
        })
    def verify(self) -> bool:
        return True

class CMC:
    def __init__(self):
        self.confidence = 0.0
        self.contradictions = 0
    def decide(self, hop: str, confidence: float, contradictions: int) -> str:
        self.confidence = confidence
        self.contradictions = contradictions
        if contradictions >= 2:
            return "abort"
        if confidence >= 0.72 and contradictions < 2:
            return "commit"
        if contradictions >= 3:
            return "escalate"
        return "continue"

class EventBus:
    def __init__(self):
        self.subs: Dict[str, List[Callable]] = {}
    def on(self, name: str, handler: Callable) -> None:
        self.subs.setdefault(name, []).append(handler)
    def emit(self, name: str, payload: Dict) -> None:
        for h in self.subs.get(name, []):
            h(payload)

@dataclass
class Lead:
    lead_id: str
    source: str
    contact: str
    vertical: str
    raw_text: str
    score: float = 0.0
    gaps: List[str] = field(default_factory=list)
    gated: bool = False
    sku: Optional[str] = None

class RevenueIntakeOrgan:
    id = "revenue-intake"
    family = "Revenue"
    version = "0.1.0"

    def __init__(self, audit: Optional[AuditLedger] = None, cmc: Optional[CMC] = None, bus: Optional[EventBus] = None):
        self.audit = audit or AuditLedger()
        self.cmc = cmc or CMC()
        self.bus = bus or EventBus()
        self.leads: Dict[str, Lead] = {}
        self.active = False
        self.state = "dormant"

    def validate(self) -> Tuple[bool, str]:
        if not self.audit or not self.cmc or not self.bus:
            return False, "required ports missing"
        return True, "ok"

    def simulate(self, sample: Dict) -> Dict:
        lid = sample.get("lead_id", "sim-1")
        lead = Lead(lid, sample.get("source", "web"), sample.get("contact", "x@y.com"),
                    sample.get("vertical", "hvac"), sample.get("raw_text", ""))
        lead.score = 0.65
        lead.gaps = ["first-response"]
        decision = self.cmc.decide("enrich", lead.score, 0)
        return {"lead_id": lid, "score": lead.score, "decision": decision, "sku": "LLA-47"}

    def provision(self) -> None:
        self.state = "provisioning"
        self.audit.append("organ_provision", {"id": self.id})

    def activate(self) -> None:
        ok, msg = self.validate()
        if not ok:
            self.state = "blocked"
            raise RuntimeError(msg)
        self.bus.on("lead.captured", self._on_captured)
        self.active = True
        self.state = "healthy"
        self.audit.append("organ_activate", {"id": self.id})

    def healthcheck(self) -> Dict:
        return {"state": self.state, "leads": len(self.leads), "active": self.active}

    def deactivate(self) -> None:
        self.active = False
        self.state = "dormant"
        self.audit.append("organ_deactivate", {"id": self.id})

    def detach(self) -> Dict:
        self.deactivate()
        exported = [vars(l) for l in self.leads.values()]
        self.leads.clear()
        self.audit.append("organ_detach", {"id": self.id, "exported": len(exported)})
        return {"exported": exported, "retained_audit_rows": len(self.audit.rows)}

    def _on_captured(self, payload: Dict) -> None:
        if not self.active:
            return
        lid = payload.get("lead_id") or hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:12]
        lead = Lead(
            lead_id=lid,
            source=payload.get("source", "unknown"),
            contact=payload.get("contact", ""),
            vertical=payload.get("vertical", "trades"),
            raw_text=payload.get("raw_text", ""),
        )
        base = 0.7 if "hvac" in lead.vertical.lower() or "roof" in lead.vertical.lower() else 0.4
        urgency = 0.15 if any(k in lead.raw_text.lower() for k in ("asap", "urgent", "now", "emergency", "broken")) else 0.0
        lead.score = min(1.0, base + urgency)
        lead.gaps = ["first-response"] if lead.score < 0.8 else []
        decision = self.cmc.decide("gate", lead.score, 0)
        lead.gated = decision == "commit"
        lead.sku = "LLA-47" if lead.gated else None
        self.leads[lid] = lead
        self.audit.append("lead_processed", {"lead_id": lid, "score": lead.score, "decision": decision})
        self.bus.emit("lead.enriched", {"lead_id": lid, "score": lead.score, "gaps": lead.gaps})
        if lead.gated:
            self.bus.emit("lead.gated", {"lead_id": lid, "decision": decision, "sku": lead.sku})

    def capture(self, payload: Dict) -> str:
        self._on_captured(payload)
        return list(self.leads.keys())[-1]
