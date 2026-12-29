"""
Automotive data shapes. Two governed subjects:

- VehicleSnapshot -- runtime posture of an ECU / domain controller / whole vehicle.
- CampaignSnapshot -- a software update or config action (R156 SUMS territory).

Both are normalized feeds: the OEM backend / vehicle gateway emits them; this package
owns the governance contract over them.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field


@dataclass
class VehicleSnapshot:
    vehicle_id: str
    oem: str
    ecu: str = "central-compute"
    bus_load: float = 0.0            # 0..1 in-vehicle network load
    cpu: float = 0.0                 # 0..100
    mem: float = 0.0                 # 0..100
    facts: dict[str, object] = field(default_factory=dict)  # secure_boot, cert_valid, ...
    collected_at: str = ""

    def state_hash(self) -> str:
        blob = json.dumps({"ecu": self.ecu, "facts": self.facts},
                          sort_keys=True, separators=(",", ":")).encode()
        return "sha256:" + hashlib.sha256(blob).hexdigest()


@dataclass
class CampaignSnapshot:
    """An OTA update / software change proposed against a fleet."""
    campaign_id: str
    oem: str
    package: str = ""
    asil: str = "QM"                 # QM / A / B / C / D
    fraction_of_fleet: float = 0.0   # 0..1 scope of this campaign
    backend_load: float = 0.0        # 0..1 campaign-orchestrator load
    rollout_rate_vph: float = 0.0    # vehicles/hour requested
    allowed_rate_vph: float = 1.0    # vehicles/hour permitted
    facts: dict[str, object] = field(default_factory=dict)  # signed, r156_approved, tested, ...
    collected_at: str = ""

    def manifest_hash(self) -> str:
        blob = json.dumps({"package": self.package, "asil": self.asil, "facts": self.facts},
                          sort_keys=True, separators=(",", ":")).encode()
        return "sha256:" + hashlib.sha256(blob).hexdigest()
