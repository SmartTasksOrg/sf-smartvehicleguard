"""
VehicleAdapter -- the automotive adapter over the core iaiso_governor.Adapter contract.

One implementation, parameterized by an OEMProfile. gate() dispatches on the subject:
a CampaignSnapshot (an OTA/update action) or a VehicleSnapshot (runtime posture).
"""
from __future__ import annotations

from dataclasses import dataclass

from iaiso_governor import (Adapter, Capabilities, ChangePlan, DeviceState,
                            Evidence, Plane)
from iaiso_governor.governor import Request
from iaiso_governor.score import clamp01

from ..compliance import campaign_posture, vehicle_posture
from ..vehicle import CampaignSnapshot, VehicleSnapshot


@dataclass
class OEMProfile:
    oem: str
    planes: tuple[str, ...]
    interfaces: tuple[str, ...]      # uds, doip, mqtt, ccu, soa, ...
    identity: str                    # key hierarchy / PKI identity


class VehicleAdapter(Adapter):
    def __init__(self, profile: OEMProfile) -> None:
        self.profile = profile

    def describe(self) -> Capabilities:
        return Capabilities(planes=tuple(Plane(p) for p in self.profile.planes),
                            interfaces=self.profile.interfaces, identity=self.profile.identity)

    def collect(self, snap: VehicleSnapshot) -> DeviceState:
        return DeviceState(device_id=snap.vehicle_id, vendor=self.profile.oem,
                           device_class="vehicle", os=snap.ecu,
                           planes=tuple(Plane(p) for p in self.profile.planes),
                           config_hash=snap.state_hash(), collected_at=snap.collected_at,
                           facts=dict(snap.facts))

    def attest(self, snap, claim: str) -> Evidence:
        if Plane.ATTEST not in self.describe().planes:
            raise NotImplementedError(f"{self.profile.oem} cannot attest")
        h = snap.manifest_hash() if isinstance(snap, CampaignSnapshot) else snap.state_hash()
        return Evidence(device_id=getattr(snap, "vehicle_id", getattr(snap, "campaign_id", "")),
                        plane=Plane.ATTEST, claim=claim, inputs={"hash": h})

    def plan(self, snap: CampaignSnapshot, change: dict) -> ChangePlan:
        return ChangePlan(summary=f"campaign {snap.campaign_id}: {snap.package}",
                          dry_run=True, rollback="staged rollback to prior package")

    def apply(self, snap: CampaignSnapshot, change: dict) -> ChangePlan:
        if Plane.ENFORCE not in self.describe().planes:
            raise NotImplementedError(f"{self.profile.oem} is monitor-only; cannot enforce")
        p = self.plan(snap, change)
        return ChangePlan(summary=p.summary, dry_run=False, rollback=p.rollback)

    # ---- governance bridge ----------------------------------------------
    def gate(self, subject) -> Request:
        if isinstance(subject, CampaignSnapshot):
            return self._gate_campaign(subject)
        if isinstance(subject, VehicleSnapshot):
            return self._gate_vehicle(subject)
        raise TypeError(f"cannot gate {type(subject).__name__}")

    def _gate_campaign(self, c: CampaignSnapshot) -> Request:
        p = campaign_posture(c.facts, c.asil)
        rate = clamp01(c.rollout_rate_vph / c.allowed_rate_vph) if c.allowed_rate_vph else 1.0
        return Request(scope=c.campaign_id, source=f"{self.profile.oem}:ota",
                       resources={"fleet": clamp01(c.fraction_of_fleet)},
                       risk=p.risk, risk_tags=list(p.hard_tags),
                       pressure=clamp01(c.backend_load), rate=rate)

    def _gate_vehicle(self, v: VehicleSnapshot) -> Request:
        p = vehicle_posture(v.facts)
        return Request(scope=v.vehicle_id, source=f"{self.profile.oem}:{v.ecu}",
                       resources={"fleet": clamp01(max(v.cpu, v.mem) / 100.0)},
                       risk=p.risk, risk_tags=list(p.hard_tags),
                       pressure=clamp01(v.bus_load), rate=0.0)
