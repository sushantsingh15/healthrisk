"""Risk characterisation: turning an intake into a cancer risk or hazard quotient.

``cancer_risk`` multiplies the intake by the oral slope factor. ``hazard_quotient``
divides it by the reference dose. ``hazard_index`` adds hazard quotients across
contaminants or pathways, which is what an HI properly means.

Note on terminology. Singh and Ghosh (2012) and Singh et al. (2014) print the
single contaminant result under the label ``HI``. For one contaminant and one
pathway, HQ and HI are numerically the same, so their published values are
reproduced exactly by :func:`hazard_quotient`. Use :func:`hazard_index` when
more than one contaminant or pathway is in play.
"""

from __future__ import annotations

import numpy as np

from .constants import get_contaminant

__all__ = [
    "cancer_risk",
    "cancer_risk_per",
    "hazard_quotient",
    "hazard_index",
    "interpret_cancer_risk",
    "interpret_hazard_quotient",
    "ACCEPTABLE_CANCER_RISK_RANGE",
    "HAZARD_THRESHOLD",
]

#: USEPA acceptable lifetime cancer risk range, 1 in 1,000,000 to 1 in 10,000.
ACCEPTABLE_CANCER_RISK_RANGE = (1e-6, 1e-4)

#: A hazard quotient at or below this value implies no significant risk of
#: non-carcinogenic effects.
HAZARD_THRESHOLD = 1.0


def _as_array(value):
    if np.isscalar(value):
        return float(value)
    return np.asarray(value, dtype=float)


def cancer_risk(cdi, contaminant="arsenic", slope_factor=None):
    """Incremental lifetime cancer risk.

    ``CR = CDI x slope factor``

    The slope factor is also called the potency factor (PF) or cancer potency
    factor. For inorganic arsenic the USEPA IRIS oral value is
    1.5 (mg/kg/day)^-1.

    Parameters
    ----------
    cdi : float or array_like
        Chronic daily intake, mg/kg/day.
    contaminant : str or ToxicityProfile
        Contaminant name, symbol or profile. Ignored if ``slope_factor`` is given.
    slope_factor : float, optional
        Oral slope factor in (mg/kg/day)^-1, overriding the registry value.

    Returns
    -------
    float or numpy.ndarray
        Unitless probability of developing cancer over a lifetime.

    Raises
    ------
    MissingToxicityValueError
        If no slope factor is available for the contaminant.

    Examples
    --------
    Rampur Diara children, Singh and Ghosh (2012) Table 4:

    >>> round(cancer_risk(0.01248), 3)
    0.019
    """
    sf = (
        float(slope_factor)
        if slope_factor is not None
        else get_contaminant(contaminant).require_slope_factor()
    )
    if sf <= 0:
        raise ValueError("slope_factor must be greater than zero.")
    return _as_array(cdi) * sf


def cancer_risk_per(cdi, per: int = 1000, contaminant="arsenic", slope_factor=None):
    """Cancer risk expressed as cases per ``per`` people.

    Singh and Ghosh (2012) report "susceptibility to getting cancer in 1000",
    which is this function with the default ``per``.

    Parameters
    ----------
    cdi : float or array_like
        Chronic daily intake, mg/kg/day.
    per : int
        Population size to scale to. Defaults to 1000.
    contaminant, slope_factor
        As in :func:`cancer_risk`.

    Returns
    -------
    float or numpy.ndarray
        Expected cases per ``per`` people.

    Examples
    --------
    >>> round(cancer_risk_per(0.01248))
    19
    """
    if per <= 0:
        raise ValueError("per must be a positive number of people.")
    return cancer_risk(cdi, contaminant=contaminant, slope_factor=slope_factor) * per


def hazard_quotient(cdi, contaminant="arsenic", rfd=None):
    """Hazard quotient for non-carcinogenic effects.

    ``HQ = CDI / RfD``

    Parameters
    ----------
    cdi : float or array_like
        Chronic daily intake, mg/kg/day.
    contaminant : str or ToxicityProfile
        Contaminant name, symbol or profile. Ignored if ``rfd`` is given.
    rfd : float, optional
        Oral reference dose in mg/kg/day, overriding the registry value.

    Returns
    -------
    float or numpy.ndarray
        Unitless. Above 1.0 implies a significant risk of non-carcinogenic effects.

    Examples
    --------
    Rampur Diara children, Singh and Ghosh (2012) Table 4:

    >>> round(hazard_quotient(0.01248), 1)
    41.6
    """
    value = float(rfd) if rfd is not None else get_contaminant(contaminant).require_rfd()
    if value <= 0:
        raise ValueError("rfd must be greater than zero.")
    return _as_array(cdi) / value


def hazard_index(quotients=None, *, intakes=None, contaminants=None):
    """Hazard index, the sum of hazard quotients.

    Give either a sequence of already calculated hazard quotients, or a
    sequence of intakes together with the matching contaminants.

    Parameters
    ----------
    quotients : array_like, optional
        Hazard quotients to add. Summed along the last axis, so a 2-D array of
        shape ``(n_people, n_contaminants)`` returns one HI per person.
    intakes : array_like, optional
        Chronic daily intakes, mg/kg/day, one per contaminant.
    contaminants : sequence, optional
        Contaminant names or profiles matching ``intakes``.

    Returns
    -------
    float or numpy.ndarray

    Examples
    --------
    >>> round(hazard_index([41.6, 2.1, 0.3]), 1)
    44.0
    >>> round(hazard_index(intakes=[0.01248, 0.002],
    ...                    contaminants=["arsenic", "nickel"]), 1)
    41.7
    """
    if quotients is not None and intakes is not None:
        raise ValueError("Give quotients, or intakes with contaminants, not both.")
    if intakes is not None:
        if contaminants is None:
            raise ValueError("intakes needs a matching contaminants sequence.")
        intakes = list(intakes)
        contaminants = list(contaminants)
        if len(intakes) != len(contaminants):
            raise ValueError(
                f"Got {len(intakes)} intakes but {len(contaminants)} contaminants."
            )
        quotients = [
            hazard_quotient(i, contaminant=c)
            for i, c in zip(intakes, contaminants, strict=True)
        ]
    if quotients is None:
        raise ValueError("Give quotients, or intakes with contaminants.")
    arr = np.asarray(quotients, dtype=float)
    if arr.ndim <= 1:
        return float(arr.sum())
    return arr.sum(axis=-1)


def interpret_cancer_risk(risk):
    """Describe a cancer risk against the USEPA acceptable range.

    Returns ``"below range"``, ``"within acceptable range"`` or
    ``"above acceptable range"``. Arrays return an array of strings.

    Examples
    --------
    >>> interpret_cancer_risk(0.019)
    'above acceptable range'
    >>> interpret_cancer_risk(5e-5)
    'within acceptable range'
    """
    low, high = ACCEPTABLE_CANCER_RISK_RANGE

    def _one(v: float) -> str:
        if v < low:
            return "below range"
        if v <= high:
            return "within acceptable range"
        return "above acceptable range"

    if np.isscalar(risk):
        return _one(float(risk))
    return np.array([_one(float(v)) for v in np.asarray(risk, dtype=float).ravel()]).reshape(
        np.asarray(risk).shape
    )


def interpret_hazard_quotient(hq):
    """Describe a hazard quotient against the threshold of 1.

    Returns ``"no significant risk"`` or ``"significant risk"``.

    Examples
    --------
    >>> interpret_hazard_quotient(41.6)
    'significant risk'
    >>> interpret_hazard_quotient(0.9)
    'no significant risk'
    """

    def _one(v: float) -> str:
        return "no significant risk" if v <= HAZARD_THRESHOLD else "significant risk"

    if np.isscalar(hq):
        return _one(float(hq))
    arr = np.asarray(hq, dtype=float)
    return np.array([_one(float(v)) for v in arr.ravel()]).reshape(arr.shape)
