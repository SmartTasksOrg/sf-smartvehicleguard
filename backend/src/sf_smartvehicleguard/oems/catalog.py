"""
OEM catalog. BMW Neue Klasse and Mercedes MB.OS are central-compute, zonal,
signed-update architectures, so they honor the full plane set including INLINE
(a safety gate the update path must pass through). A generic OEM backend covers the
rest of the petition list with monitor/enforce/attest.
"""
from __future__ import annotations

from .base import OEMProfile, VehicleAdapter


class BMWNeueKlasseAdapter(VehicleAdapter):
    PROFILE = OEMProfile(
        oem="bmw-neue-klasse",
        planes=("monitor", "enforce", "attest", "inline"),
        interfaces=("soa", "doip", "uds", "mqtt-backend"),
        identity="bmw-pki:ecu-cert-chain",
    )

    def __init__(self):
        super().__init__(self.PROFILE)


class MercedesMBOSAdapter(VehicleAdapter):
    PROFILE = OEMProfile(
        oem="mercedes-mbos",
        planes=("monitor", "enforce", "attest", "inline"),
        interfaces=("mb.os-soa", "doip", "uds", "backend-api"),
        identity="daimler-pki:hsm-backed",
    )

    def __init__(self):
        super().__init__(self.PROFILE)


class GenericOEMAdapter(VehicleAdapter):
    PROFILE = OEMProfile(
        oem="generic-oem",
        planes=("monitor", "enforce", "attest"),
        interfaces=("doip", "uds", "backend-api"),
        identity="oem-pki",
    )

    def __init__(self):
        super().__init__(self.PROFILE)


REGISTRY = {cls.PROFILE.oem: cls
            for cls in (BMWNeueKlasseAdapter, MercedesMBOSAdapter, GenericOEMAdapter)}


def adapter_for(oem: str) -> VehicleAdapter:
    try:
        return REGISTRY[oem.lower()]()
    except KeyError:
        raise KeyError(f"no OEM adapter for {oem!r}; have {sorted(REGISTRY)}")
