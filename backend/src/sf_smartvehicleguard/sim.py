"""Fixtures: campaign and vehicle snapshots in healthy / risky conditions."""
from __future__ import annotations

from datetime import datetime, timezone

from .vehicle import CampaignSnapshot, VehicleSnapshot

_NOW = lambda: datetime.now(timezone.utc).isoformat(timespec="seconds")


def good_campaign(oem="bmw-neue-klasse", asil="B", **over) -> CampaignSnapshot:
    f = dict(signed=True, r156_approved=True, tested=True, r155_csms=True, rollback=True)
    c = CampaignSnapshot(campaign_id=f"{oem}-camp-ok", oem=oem, package="infotainment-24.3",
                         asil=asil, fraction_of_fleet=0.1, backend_load=0.2,
                         rollout_rate_vph=100, allowed_rate_vph=1000, facts=f, collected_at=_NOW())
    for k, v in over.items():
        setattr(c, k, v)
    return c


def unsigned_campaign(oem="mercedes-mbos") -> CampaignSnapshot:
    c = good_campaign(oem, package="brake-ecu-1.2", asil="D")
    c.campaign_id = f"{oem}-camp-unsigned"
    c.facts = dict(c.facts, signed=False)
    return c


def untested_safety_campaign(oem="bmw-neue-klasse") -> CampaignSnapshot:
    c = good_campaign(oem, package="adas-2.0", asil="D")
    c.campaign_id = f"{oem}-camp-untested"
    c.facts = dict(c.facts, tested=False)
    return c


def too_fast_campaign(oem="generic-oem") -> CampaignSnapshot:
    c = good_campaign(oem, package="telematics-9", asil="A")
    c.campaign_id = f"{oem}-camp-fast"
    c.rollout_rate_vph = 5000      # above allowed 1000
    c.fraction_of_fleet = 0.9
    return c


def healthy_vehicle(oem="bmw-neue-klasse") -> VehicleSnapshot:
    return VehicleSnapshot(vehicle_id=f"{oem}-VIN001", oem=oem, bus_load=0.2, cpu=20, mem=30,
                           facts=dict(secure_boot=True, cert_valid=True, sbom_present=True),
                           collected_at=_NOW())


def compromised_vehicle(oem="mercedes-mbos") -> VehicleSnapshot:
    return VehicleSnapshot(vehicle_id=f"{oem}-VIN666", oem=oem, bus_load=0.3, cpu=25, mem=40,
                           facts=dict(secure_boot=True, cert_valid=True,
                                      sbom_present=True, intrusion_detected=True),
                           collected_at=_NOW())
