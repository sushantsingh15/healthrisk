"""The contaminant registry."""

from __future__ import annotations

import pytest

import healthrisk as hr
from healthrisk.constants import ToxicityProfile


@pytest.mark.parametrize("name", ["arsenic", "As", "as", "ARSENIC", "inorganic arsenic"])
def test_arsenic_lookup_by_name_symbol_and_alias(name):
    p = hr.get_contaminant(name)
    assert p.oral_rfd == pytest.approx(3e-4)
    assert p.oral_slope_factor == pytest.approx(1.5)


def test_arsenic_values_match_iris_and_the_papers():
    assert hr.ARSENIC_ORAL_RFD == 3e-4
    assert hr.ARSENIC_ORAL_SLOPE_FACTOR == 1.5


def test_unknown_contaminant_suggests_registering_one():
    with pytest.raises(hr.UnknownContaminantError, match="register_contaminant"):
        hr.get_contaminant("unobtainium")


def test_lead_has_no_rfd_and_says_why():
    with pytest.raises(hr.MissingToxicityValueError, match="IEUBK"):
        hr.hazard_quotient(0.01, contaminant="lead")


def test_non_carcinogen_refuses_a_cancer_risk():
    with pytest.raises(hr.MissingToxicityValueError, match="slope factor"):
        hr.cancer_risk(0.01, contaminant="zinc")


def test_register_a_new_contaminant():
    profile = ToxicityProfile(
        name="testium", symbol="Tt", oral_rfd=1e-3, oral_slope_factor=2.0
    )
    hr.register_contaminant(profile)
    try:
        assert hr.hazard_quotient(1e-3, contaminant="testium") == pytest.approx(1.0)
        assert hr.hazard_quotient(1e-3, contaminant="Tt") == pytest.approx(1.0)
        assert "testium" in hr.list_contaminants()
    finally:
        from healthrisk.constants import _ALIASES, REGISTRY

        REGISTRY.pop("testium", None)
        _ALIASES.pop("testium", None)
        _ALIASES.pop("tt", None)


def test_register_refuses_to_overwrite_silently():
    with pytest.raises(ValueError, match="overwrite=True"):
        hr.register_contaminant(ToxicityProfile(name="arsenic"))


def test_explicit_values_override_the_registry():
    assert hr.hazard_quotient(0.01, rfd=0.01) == pytest.approx(1.0)
    assert hr.cancer_risk(0.01, slope_factor=10) == pytest.approx(0.1)


def test_carcinogens_only_filter():
    carcinogens = hr.list_contaminants(carcinogens_only=True)
    assert "arsenic" in carcinogens
    assert "zinc" not in carcinogens


def test_every_profile_carries_a_source():
    for name in hr.list_contaminants():
        assert hr.get_contaminant(name).source, f"{name} has no source"
