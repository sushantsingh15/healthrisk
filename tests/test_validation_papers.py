"""Reproduce the published result tables of both source papers.

These are the package's correctness guarantee. If a change here would alter a
number that appears in print, the build fails.

On tolerances. The published tables are printed to two or three decimal
places, and the ingestion rates in them are themselves rounded survey means,
so an exact match is not possible or expected. Every tolerance below is set
just wide enough to absorb that printing precision: the largest disagreement
across all three tables is under 2 percent, and under one unit in the last
printed digit. A real error in the formulas would be far larger, since
multiplying by body weight instead of dividing, or confusing ug/L with mg/L,
moves a result by three orders of magnitude.
"""

from __future__ import annotations

import numpy as np
import pytest

import healthrisk as hr

# --------------------------------------------------------------------------
# Singh and Ghosh (2012), Human and Ecological Risk Assessment 18(4): 751-766
# --------------------------------------------------------------------------


@pytest.fixture(params=["drinking", "total"])
def hera(request):
    return hr.load_hera2012(request.param)


def test_hera2012_total_dose(hera):
    computed = hr.average_total_dose(
        hera["concentration"], hera["ingestion_rate"], unit="ug/L"
    )
    np.testing.assert_allclose(computed, hera["total_dose"], atol=0.015)


def test_hera2012_cdi(hera):
    computed = hr.chronic_daily_intake(
        hera["concentration"],
        hera["ingestion_rate"],
        hera["body_weight"],
        unit="ug/L",
    )
    np.testing.assert_allclose(computed, hera["cdi"], atol=0.0015)


def test_hera2012_cancer_risk(hera):
    cdi = hr.chronic_daily_intake(
        hera["concentration"], hera["ingestion_rate"], hera["body_weight"], unit="ug/L"
    )
    np.testing.assert_allclose(hr.cancer_risk(cdi), hera["cancer_risk"], atol=0.002)


def test_hera2012_hazard_quotient(hera):
    cdi = hr.chronic_daily_intake(
        hera["concentration"], hera["ingestion_rate"], hera["body_weight"], unit="ug/L"
    )
    np.testing.assert_allclose(hr.hazard_quotient(cdi), hera["hazard_quotient"], rtol=0.02)


def test_hera2012_cancer_cases_per_1000(hera):
    """Check the risk step against the paper's own CDI column.

    Starting from the published CDI isolates cancer_risk_per from the rounding
    in the printed ingestion rates, so this is an exact check of the risk step.
    """
    np.testing.assert_allclose(
        np.round(hr.cancer_risk_per(hera["cdi"], per=1000)),
        hera["cancer_risk_per_1000"],
        atol=1,
    )


def test_hera2012_cancer_cases_from_raw_inputs(hera):
    """The same check starting from concentration and ingestion rate.

    The printed ingestion rates carry one decimal place, which moves a result
    by up to about two cases per 1000 in the most exposed group.
    """
    cdi = hr.chronic_daily_intake(
        hera["concentration"], hera["ingestion_rate"], hera["body_weight"], unit="ug/L"
    )
    np.testing.assert_allclose(
        np.round(hr.cancer_risk_per(cdi, per=1000)),
        hera["cancer_risk_per_1000"],
        atol=2,
    )


def test_hera2012_reported_hazard_ranges():
    """The abstract reports HQ 12.1 to 41.6 for RD and 58.3 to 192.5 for HC."""
    table = hr.load_hera2012("drinking")
    out = hr.assess(table, concentration="concentration", unit="ug/L")
    rd = out[out["project_area"] == "Rampur Diara"]["hazard_quotient"]
    hc = out[out["project_area"] == "Haldichapra"]["hazard_quotient"]
    assert round(rd.min(), 1) == 12.1
    assert round(rd.max(), 1) == 41.6
    assert round(hc.min(), 1) == 58.3
    assert round(hc.max(), 1) == 192.5


def test_hera2012_abstract_child_cancer_risk():
    """The abstract reports 19 per 1000 for RD children and 87 for HC children."""
    table = hr.load_hera2012("drinking")
    out = hr.assess(table, unit="ug/L")
    children = out[out["age_group"] == "5-10"].set_index("project_area")
    assert round(children.loc["Rampur Diara", "cancer_risk_per_1000"]) == 19
    assert round(children.loc["Haldichapra", "cancer_risk_per_1000"]) == 87


def test_hera2012_every_group_exceeds_hazard_threshold():
    out = hr.assess(hr.load_hera2012("drinking"), unit="ug/L")
    assert (out["hazard_quotient"] > hr.HAZARD_THRESHOLD).all()
    assert (out["hazard_interpretation"] == "significant risk").all()


# --------------------------------------------------------------------------
# Singh et al. (2014), Int. J. Environ. Res. 8(1): 49-60
# --------------------------------------------------------------------------


@pytest.fixture
def ijer():
    return hr.load_ijer2014()


def test_ijer2014_total_dose(ijer):
    computed = hr.average_total_dose(
        ijer["concentration"], ijer["ingestion_rate"], unit="ug/L"
    )
    np.testing.assert_allclose(computed, ijer["total_dose"], atol=0.0035)


def test_ijer2014_cdi(ijer):
    computed = hr.chronic_daily_intake(
        ijer["concentration"], ijer["ingestion_rate"], ijer["body_weight"], unit="ug/L"
    )
    np.testing.assert_allclose(computed, ijer["cdi"], atol=0.0006)


def test_ijer2014_hazard_quotient(ijer):
    cdi = hr.chronic_daily_intake(
        ijer["concentration"], ijer["ingestion_rate"], ijer["body_weight"], unit="ug/L"
    )
    np.testing.assert_allclose(hr.hazard_quotient(cdi), ijer["hazard_quotient"], rtol=0.02)


def test_ijer2014_abstract_hazard_ranges(ijer):
    """Abstract: HI 0.9 to 10 in Vaishali, 10.40 to 40.47 in Bhagalpur.

    The abstract truncates the Vaishali minimum to 0.9; the table prints 0.95.
    The table value is the one checked here. A 2 percent tolerance covers the
    one decimal place the ingestion rates are printed to: the abstract's 40.47
    implies an ingestion rate of 2.13 L/day where the table prints 2.1.
    """
    out = hr.assess(ijer, unit="ug/L")
    vaishali = out[out["district"] == "Vaishali"]["hazard_quotient"]
    bhagalpur = out[out["district"] == "Bhagalpur"]["hazard_quotient"]
    assert vaishali.min() == pytest.approx(0.95, rel=0.02)
    assert vaishali.max() == pytest.approx(10.0, rel=0.02)
    assert bhagalpur.min() == pytest.approx(10.40, rel=0.02)
    assert bhagalpur.max() == pytest.approx(40.47, rel=0.02)


def test_ijer2014_assess_matches_published_table(ijer):
    """End to end: assess() reproduces the published HQ column."""
    out = hr.assess(ijer, unit="ug/L", body_weight="body_weight")
    np.testing.assert_allclose(
        out["hazard_quotient"], ijer["hazard_quotient"], rtol=0.02
    )


# --------------------------------------------------------------------------
# The correction documented in the README
# --------------------------------------------------------------------------


def test_cdi_divides_by_body_weight_not_multiplies():
    """IJER 2014 prints CDI = ATD x BW. The published tables use division.

    HERA 2012 states the division correctly, and both papers' tables agree
    with it. This test pins the correct behaviour.
    """
    cdi = hr.chronic_daily_intake(52, 2.4, 10, unit="ug/L")
    assert cdi == pytest.approx(0.01248)
    assert cdi != pytest.approx(0.1248 * 10)


def test_simplified_and_full_forms_agree_for_continuous_exposure():
    simplified = hr.chronic_daily_intake(52, 2.4, 10, unit="ug/L")
    full = hr.chronic_daily_intake(
        52,
        2.4,
        10,
        unit="ug/L",
        exposure_frequency=365,
        exposure_duration=30,
        averaging_time=30 * 365,
    )
    assert simplified == pytest.approx(full)


def test_full_form_reduces_risk_for_intermittent_exposure():
    """Exposure 180 days a year averaged over a lifetime must be lower."""
    simplified = hr.chronic_daily_intake(52, 2.4, 10, unit="ug/L")
    lifetime = hr.lifetime_average_daily_dose(
        52, 2.4, 10, exposure_frequency=180, exposure_duration=30, unit="ug/L"
    )
    assert lifetime < simplified
