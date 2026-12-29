"""
VehicleGuard -- the automotive capability pack. One hash-chained ledger across the
fleet and its campaigns; one governor scope per subject; R155/R156/21434 posture as
hard-deny policy.
"""
from __future__ import annotations

from iaiso_governor import Decision, Governor, Ledger, Policy, Scope

from .compliance import HARD_DENY
from .oems.base import VehicleAdapter
from .oems.catalog import adapter_for
from .vehicle import CampaignSnapshot, VehicleSnapshot


class VehicleGuard:
    def __init__(self, policy: Policy | None = None) -> None:
        self.ledger = Ledger()
        # Fleet is the governed resource; a campaign touching most of the fleet is
        # itself a pressure signal, so keep the resource ceiling meaningful.
        self.policy = policy or Policy(profile="composite", deny_tags=HARD_DENY,
                                       pressure_ceiling=0.90, resource_ceiling=0.85)
        self._scopes: dict[str, Governor] = {}

    def _subject_id(self, subject) -> str:
        return getattr(subject, "vehicle_id", None) or subject.campaign_id

    def _governor(self, sid: str) -> Governor:
        if sid not in self._scopes:
            scope = Scope(name=sid, budget={"fleet": 1.0}, policy=self.policy)
            self._scopes[sid] = Governor(scope=scope, ledger=self.ledger)
        return self._scopes[sid]

    def adapter(self, subject) -> VehicleAdapter:
        return adapter_for(subject.oem)

    def assess(self, subject) -> Decision:
        """Govern a CampaignSnapshot or a VehicleSnapshot and record the decision."""
        req = self.adapter(subject).gate(subject)
        return self._governor(self._subject_id(subject)).govern(req)

    def verify(self) -> bool:
        return self.ledger.verify()
