"""Default age groups, body weights and ingestion rates.

Singh and Ghosh (2012) grouped the surveyed population into children
(5 to 10), youth (11 to 20), adults (21 to 40) and elderly (41 and over),
and used the USEPA (1986) standard body weights of 10 kg for children and
70 kg for everyone older. Those defaults are reproduced here under the name
``"usepa1986"`` so published results can be regenerated exactly.

``"usepa2011"`` holds the mean body weights from the USEPA Exposure Factors
Handbook (2011), which is what a new study should normally use.
"""

from __future__ import annotations

from dataclasses import dataclass

__all__ = [
    "AgeGroup",
    "AGE_GROUPS",
    "BODY_WEIGHTS",
    "get_age_groups",
    "body_weight_for",
    "DEFAULT_INGESTION_RATES",
]


@dataclass(frozen=True)
class AgeGroup:
    """One age band in a surveyed population.

    Attributes
    ----------
    label : str
        Display label, for example ``"5-10"``.
    lower : float
        Lowest age in the band, in years.
    upper : float or None
        Highest age in the band, or None for an open ended band.
    midpoint : float
        Representative age used in regressions and plots.
    body_weight : float
        Representative body weight in kg.
    """

    label: str
    lower: float
    upper: float | None
    midpoint: float
    body_weight: float

    def contains(self, age: float) -> bool:
        """True if an age in years falls in this band."""
        if age < self.lower:
            return False
        if self.upper is None:
            return True
        return age <= self.upper


#: Age bands and body weights used by Singh and Ghosh (2012), USEPA (1986).
_USEPA1986: tuple[AgeGroup, ...] = (
    AgeGroup("5-10", 5, 10, 7.5, 10.0),
    AgeGroup("11-20", 11, 20, 15.0, 70.0),
    AgeGroup("21-40", 21, 40, 30.0, 70.0),
    AgeGroup("40+", 41, None, 50.0, 70.0),
)

#: Mean body weights from the USEPA Exposure Factors Handbook (2011).
_USEPA2011: tuple[AgeGroup, ...] = (
    AgeGroup("0-1", 0, 1, 0.5, 7.8),
    AgeGroup("1-5", 1, 5, 3.0, 14.5),
    AgeGroup("6-10", 6, 10, 8.0, 31.8),
    AgeGroup("11-20", 11, 20, 15.0, 57.0),
    AgeGroup("21-40", 21, 40, 30.0, 80.0),
    AgeGroup("40+", 41, None, 55.0, 80.0),
)

AGE_GROUPS: dict[str, tuple[AgeGroup, ...]] = {
    "usepa1986": _USEPA1986,
    "usepa2011": _USEPA2011,
    "singh2012": _USEPA1986,
}

#: Convenience map of label to body weight for the default scheme.
BODY_WEIGHTS: dict[str, float] = {g.label: g.body_weight for g in _USEPA1986}

#: Mean per capita drinking water ingestion rates in L/day for the Rampur
#: Diara study area, Singh and Ghosh (2012) Table 4. Haldichapra rates were
#: slightly higher (2.5, 5.3, 5.8, 6.4). Pass your own survey rates in real work.
DEFAULT_INGESTION_RATES: dict[str, float] = {
    "5-10": 2.4,
    "11-20": 4.9,
    "21-40": 5.8,
    "40+": 6.1,
}


def get_age_groups(scheme: str = "usepa1986") -> list[AgeGroup]:
    """Return the age groups for a named scheme.

    Parameters
    ----------
    scheme : str
        One of ``"usepa1986"`` (the Singh and Ghosh default), ``"singh2012"``
        (an alias for it) or ``"usepa2011"``.
    """
    key = scheme.strip().lower()
    if key not in AGE_GROUPS:
        raise KeyError(
            f"Unknown age group scheme {scheme!r}. "
            "Available: " + ", ".join(sorted(AGE_GROUPS)) + "."
        )
    return list(AGE_GROUPS[key])


def body_weight_for(age: float, scheme: str = "usepa1986") -> float:
    """Return the representative body weight in kg for an age in years.

    Examples
    --------
    >>> body_weight_for(7)
    10.0
    >>> body_weight_for(35)
    70.0
    """
    for group in get_age_groups(scheme):
        if group.contains(age):
            return group.body_weight
    raise ValueError(
        f"Age {age} falls outside every band of the {scheme!r} scheme."
    )
