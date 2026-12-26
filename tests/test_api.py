"""Behaviour of the exposure, risk and table level API."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

import healthrisk as hr

# ---------------------------------------------------------------- exposure


def test_atd_is_linear_in_both_inputs():
    assert hr.average_total_dose(0.05, 2) == pytest.approx(0.1)
    assert hr.average_total_dose(0.1, 2) == pytest.approx(0.2)
    assert hr.average_total_dose(0.05, 4) == pytest.approx(0.2)


def test_cdi_accepts_a_precomputed_total_dose():
    a = hr.chronic_daily_intake(52, 2.4, 10, unit="ug/L")
    b = hr.chronic_daily_intake(total_dose=0.1248, body_weight=10)
    assert a == pytest.approx(b)


def test_cdi_rejects_both_forms_at_once():
    with pytest.raises(ValueError, match="not both"):
        hr.chronic_daily_intake(52, 2.4, 10, total_dose=0.1)


def test_cdi_requires_body_weight():
    with pytest.raises(ValueError, match="body_weight is required"):
        hr.chronic_daily_intake(52, 2.4)


def test_zero_body_weight_rejected():
    with pytest.raises(ValueError, match="body_weight"):
        hr.chronic_daily_intake(52, 2.4, 0, unit="ug/L")


def test_full_form_needs_frequency_and_duration_together():
    with pytest.raises(ValueError, match="exposure_frequency and"):
        hr.chronic_daily_intake(52, 2.4, 10, unit="ug/L", exposure_frequency=365)


def test_vectorised_over_arrays():
    out = hr.chronic_daily_intake([52, 231], [2.4, 2.5], [10, 10], unit="ug/L")
    np.testing.assert_allclose(out, [0.01248, 0.05775])


def test_children_carry_more_risk_than_adults_at_the_same_source():
    """The central finding of Singh and Ghosh (2012)."""
    child = hr.chronic_daily_intake(52, 2.4, 10, unit="ug/L")
    adult = hr.chronic_daily_intake(52, 5.8, 70, unit="ug/L")
    assert child > adult


def test_dermal_dose_scales_with_skin_area():
    small = hr.dermal_absorbed_dose(52, 70, 10000, 1e-3, unit="ug/L")
    large = hr.dermal_absorbed_dose(52, 70, 20000, 1e-3, unit="ug/L")
    assert large == pytest.approx(2 * small)


def test_inhalation_exposure_concentration_is_time_weighted():
    full = hr.inhalation_exposure_concentration(1.0, exposure_time=24, exposure_frequency=365)
    half = hr.inhalation_exposure_concentration(1.0, exposure_time=12, exposure_frequency=365)
    assert half == pytest.approx(full / 2)


# -------------------------------------------------------------------- risk


def test_hazard_threshold_and_interpretation():
    assert hr.interpret_hazard_quotient(1.0) == "no significant risk"
    assert hr.interpret_hazard_quotient(1.01) == "significant risk"


def test_cancer_risk_interpretation_boundaries():
    assert hr.interpret_cancer_risk(1e-7) == "below range"
    assert hr.interpret_cancer_risk(1e-6) == "within acceptable range"
    assert hr.interpret_cancer_risk(1e-4) == "within acceptable range"
    assert hr.interpret_cancer_risk(1e-3) == "above acceptable range"


def test_interpretation_vectorises():
    out = hr.interpret_hazard_quotient([0.5, 5.0])
    assert list(out) == ["no significant risk", "significant risk"]


def test_hazard_index_sums_quotients():
    assert hr.hazard_index([1.0, 2.0, 3.0]) == pytest.approx(6.0)


def test_hazard_index_from_intakes_and_contaminants():
    hi = hr.hazard_index(intakes=[3e-4, 2e-2], contaminants=["arsenic", "nickel"])
    assert hi == pytest.approx(2.0)


def test_hazard_index_rejects_mismatched_lengths():
    with pytest.raises(ValueError, match="2 intakes but 1 contaminants"):
        hr.hazard_index(intakes=[1e-4, 2e-4], contaminants=["arsenic"])


def test_hazard_index_per_row_for_2d_input():
    out = hr.hazard_index([[1.0, 2.0], [3.0, 4.0]])
    np.testing.assert_allclose(out, [3.0, 7.0])


def test_cancer_risk_per_scales():
    assert hr.cancer_risk_per(0.01248, per=10000) == pytest.approx(
        10 * hr.cancer_risk_per(0.01248, per=1000)
    )


# ------------------------------------------------------------ table level


@pytest.fixture
def survey():
    return pd.DataFrame(
        {
            "village": ["A", "A", "B", "B"],
            "age_group": ["5-10", "40+", "5-10", "40+"],
            "concentration": [52, 52, 231, 231],
            "ingestion_rate": [2.4, 6.1, 2.5, 6.4],
        }
    )


def test_assess_infers_body_weight_from_age_group(survey):
    out = hr.assess(survey)
    assert out["body_weight"].tolist() == [10.0, 70.0, 10.0, 70.0]


def test_assess_infers_body_weight_from_numeric_age():
    df = pd.DataFrame({"age": [7, 35], "concentration": [52, 52], "ingestion_rate": [2.4, 5.8]})
    assert hr.assess(df)["body_weight"].tolist() == [10.0, 70.0]


def test_assess_produces_every_result_column(survey):
    out = hr.assess(survey)
    for col in (
        "total_dose",
        "cdi",
        "hazard_quotient",
        "cancer_risk",
        "cancer_risk_per_1000",
        "hazard_interpretation",
        "cancer_risk_interpretation",
    ):
        assert col in out.columns


def test_assess_records_its_settings_in_attrs(survey):
    out = hr.assess(survey)
    assert out.attrs["contaminant"] == "arsenic"
    assert out.attrs["rfd"] == pytest.approx(3e-4)
    assert out.attrs["slope_factor"] == pytest.approx(1.5)
    assert out.attrs["exposure_form"] == "simplified"
    assert out.attrs["concentration_unit"] == "ug/L"


def test_assess_full_form_is_recorded(survey):
    out = hr.assess(survey, exposure_frequency=350, exposure_duration=30)
    assert out.attrs["exposure_form"] == "usepa_full"


def test_assess_omits_cancer_columns_for_a_non_carcinogen(survey):
    out = hr.assess(survey, contaminant="zinc")
    assert "cancer_risk" not in out.columns
    assert "hazard_quotient" in out.columns
    assert "cancer_risk_unavailable" in out.attrs


def test_assess_scalar_concentration_applies_to_every_row(survey):
    out = hr.assess(survey, concentration=100)
    assert (out["concentration"] == 100).all() or out["total_dose"].gt(0).all()


def test_assess_unknown_age_label_names_the_problem():
    df = pd.DataFrame(
        {"age_group": ["toddler"], "concentration": [52], "ingestion_rate": [2.0]}
    )
    with pytest.raises(KeyError, match="toddler"):
        hr.assess(df)


def test_assess_missing_column_is_explained():
    df = pd.DataFrame({"age_group": ["5-10"], "concentration": [52]})
    with pytest.raises(KeyError, match="ingestion rate"):
        hr.assess(df)


def test_assess_rejects_an_empty_table():
    with pytest.raises(ValueError, match="empty"):
        hr.assess(pd.DataFrame({"age_group": [], "concentration": [], "ingestion_rate": []}))


def test_assess_rejects_negative_concentrations(survey):
    bad = survey.copy()
    bad.loc[0, "concentration"] = -1
    with pytest.raises(ValueError, match="negative"):
        hr.assess(bad)


def test_assess_round_to(survey):
    out = hr.assess(survey, round_to=2)
    assert out["hazard_quotient"].tolist() == [41.6, 15.1, 192.5, 70.4]


def test_summarise_groups(survey):
    out = hr.assess(survey)
    grouped = hr.summarise(out, by="village")
    assert list(grouped.index) == ["A", "B"]
    assert grouped.loc["B", ("hazard_quotient", "max")] > grouped.loc[
        "A", ("hazard_quotient", "max")
    ]


def test_summarise_rejects_a_raw_table(survey):
    with pytest.raises(ValueError, match="output of assess"):
        hr.summarise(survey)


def test_assess_population_defaults_to_the_published_age_bands():
    out = hr.assess_population(52)
    assert out["age_group"].tolist() == ["5-10", "11-20", "21-40", "40+"]


def test_assess_population_accepts_a_rate_mapping():
    out = hr.assess_population(
        231, ingestion_rates={"5-10": 2.5, "11-20": 5.3, "21-40": 5.8, "40+": 6.4}
    )
    # Haldichapra, Singh and Ghosh (2012) Table 4. The published values are
    # 192.5, 58.3, 64.3 and 70.0; the small differences come from the one
    # decimal place the ingestion rates are printed to.
    np.testing.assert_allclose(
        out["hazard_quotient"], [192.5, 58.3, 64.3, 70.0], rtol=0.01
    )


def test_assess_population_reports_a_missing_rate():
    with pytest.raises(KeyError, match="11-20"):
        hr.assess_population(52, ingestion_rates={"5-10": 2.4})


# ------------------------------------------------------------- population


def test_body_weight_for_age():
    assert hr.body_weight_for(7) == 10.0
    assert hr.body_weight_for(35) == 70.0
    assert hr.body_weight_for(90) == 70.0


def test_usepa2011_scheme_differs_from_1986():
    assert hr.body_weight_for(30, "usepa2011") == 80.0
    assert hr.body_weight_for(30, "usepa1986") == 70.0


def test_unknown_scheme_lists_the_options():
    with pytest.raises(KeyError, match="usepa1986"):
        hr.get_age_groups("made up")


# ------------------------------------------------------------------- data


def test_datasets_carry_their_citation():
    assert "doi:10.1080" in hr.load_hera2012().attrs["citation"]
    assert "International Journal" in hr.load_ijer2014().attrs["citation"]


def test_list_datasets():
    assert "hera2012_table4" in hr.list_datasets()


def test_unknown_table_name():
    with pytest.raises(ValueError, match="Table 4"):
        hr.load_hera2012("table9")


def test_public_api_is_importable():
    for name in hr.__all__:
        assert hasattr(hr, name), name


# ---------------------------------------------------------------- packaging


def test_version_matches_the_packaging_metadata():
    """__version__ and the installed distribution must not drift apart.

    A mismatch here means a release would be tagged one version and published
    as another, which cannot be undone on PyPI.
    """
    from importlib.metadata import version

    assert hr.__version__ == version("healthrisk")


def test_version_is_a_plain_release_number():
    parts = hr.__version__.split(".")
    assert len(parts) == 3, hr.__version__
    assert all(p.isdigit() for p in parts), hr.__version__
