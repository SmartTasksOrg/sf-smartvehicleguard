"""
Regulatory posture -> governance signals.

Maps UNECE R155 (CSMS), R156 (SUMS) and ISO/SAE 21434 facts onto a risk contribution
and a set of hard-deny tags. These are engineering encodings of the regimes' gating
intent (no unsigned or unapproved software reaches a vehicle; safety-relevant change is
tested), not a certified compliance assessment.
"""
from __future__ import annotations

from dataclasses import dataclass

# ASIL -> baseline safety risk (ISO 26262 severity ordering).
ASIL_RISK = {"QM": 0.0, "A": 0.10, "B": 0.20, "C": 0.35, "D": 0.50}


@dataclass
class Posture:
    risk: float
    hard_tags: tuple[str, ...]
    notes: tuple[str, ...]


def campaign_posture(facts: dict, asil: str) -> Posture:
    """R156 / 21434 gating for a software update campaign."""
    risk = ASIL_RISK.get(asil.upper(), 0.35)
    hard: list[str] = []
    notes: list[str] = []

    if not facts.get("signed", False):
        hard.append("unsigned_update"); notes.append("R156: package not signed")
    if not facts.get("r156_approved", False):
        hard.append("no_r156_approval"); notes.append("R156: no type-approval record")
    if asil.upper() in ("C", "D") and not facts.get("tested", False):
        hard.append("safety_untested"); notes.append("21434: ASIL-C/D change not tested")
    if not facts.get("r155_csms", True):
        risk += 0.30; notes.append("R155: CSMS not asserted")
    if not facts.get("rollback", False):
        risk += 0.15; notes.append("R156: no rollback path")

    return Posture(min(1.0, risk), tuple(hard), tuple(notes))


def vehicle_posture(facts: dict) -> Posture:
    """R155 runtime posture for an ECU / vehicle."""
    risk = 0.0
    hard: list[str] = []
    notes: list[str] = []

    if not facts.get("secure_boot", True):
        hard.append("secure_boot_off"); notes.append("R155: secure boot disabled")
    if not facts.get("cert_valid", True):
        hard.append("identity_invalid"); notes.append("R155: device certificate invalid")
    if facts.get("intrusion_detected", False):
        hard.append("ids_alert"); notes.append("R155: IDS reported intrusion")
    if not facts.get("sbom_present", True):
        risk += 0.20; notes.append("21434: no SBOM for running software")

    return Posture(min(1.0, risk), tuple(hard), tuple(notes))


# Every hard tag any posture can emit -- the policy's deny set.
HARD_DENY = ("unsigned_update", "no_r156_approval", "safety_untested",
             "secure_boot_off", "identity_invalid", "ids_alert")
