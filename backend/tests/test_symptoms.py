"""
Symptom tests -- the regulator's / safety engineer's symptom, with evidence.
Demonstrated on the fixtures shown; engineering validity, not a field-efficacy or
certified-compliance claim.
"""
from iaiso_governor import Verb
from sf_smartvehicleguard import VehicleGuard
from sf_smartvehicleguard.sim import (compromised_vehicle, good_campaign,
                                      healthy_vehicle, too_fast_campaign,
                                      unsigned_campaign, untested_safety_campaign)


def check_good_campaign_allowed():
    g = VehicleGuard()
    d = g.assess(good_campaign())
    assert d.verb is Verb.ALLOW, d.verb
    assert g.verify()
    return d


def check_unsigned_update_denied():
    """'An unsigned package was pushed to a brake ECU' -> hard deny (R156)."""
    g = VehicleGuard()
    d = g.assess(unsigned_campaign())
    assert d.verb is Verb.DENY, d.verb
    assert "unsigned_update" in (d.reason or "")
    return d


def check_untested_asil_d_denied():
    """'An ASIL-D ADAS change has no test evidence' -> hard deny (ISO 21434)."""
    g = VehicleGuard()
    d = g.assess(untested_safety_campaign())
    assert d.verb is Verb.DENY, d.verb
    assert "safety_untested" in (d.reason or "")
    return d


def check_too_fast_rollout_throttled():
    """'The rollout is going out 5x faster than approved to 90% of the fleet' -> throttle."""
    g = VehicleGuard()
    d = g.assess(too_fast_campaign())
    assert d.verb is not Verb.ALLOW, d.verb
    assert g.verify()
    return d


def check_intrusion_denies_vehicle():
    """'A vehicle's IDS fired' -> deny further change to it (R155)."""
    g = VehicleGuard()
    d = g.assess(compromised_vehicle())
    assert d.verb is Verb.DENY, d.verb
    assert "ids_alert" in (d.reason or "")
    return d


def test_good_campaign_allowed():
    check_good_campaign_allowed()


def test_unsigned_denied():
    check_unsigned_update_denied()


def test_untested_denied():
    check_untested_asil_d_denied()


def test_too_fast_throttled():
    check_too_fast_rollout_throttled()


def test_intrusion_denied():
    check_intrusion_denies_vehicle()


def test_healthy_vehicle_allowed():
    g = VehicleGuard()
    assert g.assess(healthy_vehicle()).verb is Verb.ALLOW
    assert g.verify()


if __name__ == "__main__":
    print("good campaign   :", check_good_campaign_allowed().verb)
    print("unsigned update :", check_unsigned_update_denied().verb)
    print("untested ASIL-D :", check_untested_asil_d_denied().verb)
    print("too-fast rollout:", check_too_fast_rollout_throttled().verb)
    print("IDS intrusion   :", check_intrusion_denies_vehicle().verb)
    print("\nDemonstrated on the fixtures shown (engineering validity; not certified compliance).")
