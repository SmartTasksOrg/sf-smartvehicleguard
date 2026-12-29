"""Conformance: each OEM adapter honors the core contract and its declared planes."""
import pytest

from iaiso_governor import Capabilities, DeviceState, Plane
from sf_smartvehicleguard import REGISTRY, adapter_for
from sf_smartvehicleguard.sim import good_campaign, healthy_vehicle


@pytest.mark.parametrize("oem", sorted(REGISTRY))
def test_describe(oem):
    cap = adapter_for(oem).describe()
    assert isinstance(cap, Capabilities)
    assert Plane.MONITOR in cap.planes and Plane.ENFORCE in cap.planes
    assert cap.interfaces and cap.identity


@pytest.mark.parametrize("oem", sorted(REGISTRY))
def test_collect_vehicle(oem):
    st = adapter_for(oem).collect(healthy_vehicle(oem))
    assert isinstance(st, DeviceState)
    assert st.vendor == oem and st.config_hash.startswith("sha256:")


@pytest.mark.parametrize("oem", sorted(REGISTRY))
def test_attest_campaign_when_supported(oem):
    a = adapter_for(oem)
    c = good_campaign(oem)
    if Plane.ATTEST in a.describe().planes:
        ev = a.attest(c, claim="package-signed")
        assert ev.plane is Plane.ATTEST and ev.inputs["hash"] == c.manifest_hash()


def test_central_compute_oems_have_inline_gate():
    # BMW NK and MB.OS run the update through an inline safety gate; generic does not.
    assert Plane.INLINE in adapter_for("bmw-neue-klasse").describe().planes
    assert Plane.INLINE in adapter_for("mercedes-mbos").describe().planes
    assert Plane.INLINE not in adapter_for("generic-oem").describe().planes


def test_unknown_oem_errors():
    with pytest.raises(KeyError):
        adapter_for("delorean")
