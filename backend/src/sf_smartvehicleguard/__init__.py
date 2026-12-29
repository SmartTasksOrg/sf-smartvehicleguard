"""
sf-smartvehicleguard -- automotive device governance on the iaiso-governor core.

Governs OTA/software campaigns and runtime vehicle posture under UNECE R155/R156 and
ISO/SAE 21434 gating, through per-OEM adapters (BMW Neue Klasse, Mercedes MB.OS, and a
generic OEM backend).
"""
from ._version import __version__
from .compliance import HARD_DENY, ASIL_RISK, Posture, campaign_posture, vehicle_posture
from .oems import OEMProfile, REGISTRY, VehicleAdapter, adapter_for
from .pack import VehicleGuard
from .vehicle import CampaignSnapshot, VehicleSnapshot

__all__ = [
    "__version__",
    "VehicleGuard",
    "CampaignSnapshot", "VehicleSnapshot",
    "VehicleAdapter", "OEMProfile", "REGISTRY", "adapter_for",
    "campaign_posture", "vehicle_posture", "Posture", "ASIL_RISK", "HARD_DENY",
]
