"""Unit conversion, the most common source of error in a risk assessment."""

from __future__ import annotations

import numpy as np
import pytest

import healthrisk as hr
from healthrisk.units import convert_concentration, normalise_unit


@pytest.mark.parametrize(
    "spelling", ["ug/L", "µg/l", "UG/L", " ug / l ", "microg/L", "ppb"]
)
def test_microgram_spellings_all_accepted(spelling):
    assert convert_concentration(52, spelling, "mg/L") == pytest.approx(0.052)


def test_round_trip():
    assert convert_concentration(
        convert_concentration(231, "ug/L", "mg/L"), "mg/L", "ug/L"
    ) == pytest.approx(231)


def test_array_input_preserved():
    out = convert_concentration([15, 4, 57], "ug/L", "mg/L")
    np.testing.assert_allclose(out, [0.015, 0.004, 0.057])
    assert isinstance(out, np.ndarray)


def test_cannot_mix_media():
    with pytest.raises(hr.UnitError, match="different media"):
        convert_concentration(1, "mg/L", "mg/kg")


def test_unknown_unit_lists_the_known_ones():
    with pytest.raises(hr.UnitError, match="Known units"):
        normalise_unit("furlongs per fortnight")


def test_wrong_unit_changes_the_answer_by_1000():
    """A ug/L value read as mg/L overstates the hazard a thousandfold."""
    right = hr.hazard_quotient(hr.chronic_daily_intake(52, 2.4, 10, unit="ug/L"))
    wrong = hr.hazard_quotient(hr.chronic_daily_intake(52, 2.4, 10, unit="mg/L"))
    assert wrong / right == pytest.approx(1000)
