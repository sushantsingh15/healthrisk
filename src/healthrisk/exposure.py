"""Exposure models: how much contaminant reaches a person, per kg of body weight.

Two forms of the oral ingestion model are provided.

The **simplified form** is the one used in Singh and Ghosh (2012) and Singh
et al. (2014). It needs only a concentration, an ingestion rate and a body
weight, which is usually all a field survey yields::

    ATD = C x IR                      (mg/day)
    CDI = ATD / BW                    (mg/kg/day)

The **full USEPA form** (RAGS Part A, 1989) adds exposure frequency, exposure
duration and an averaging time::

    CDI = (C x IR x EF x ED) / (BW x AT)

The simplified form is the full form with ``EF x ED`` equal to ``AT``, that is,
exposure every day for the whole averaging period. ``chronic_daily_intake``
reduces to the simplified result when those arguments are left out, so the two
never disagree.
"""

from __future__ import annotations

import numpy as np

from .units import to_mg_per_l

__all__ = [
    "average_total_dose",
    "chronic_daily_intake",
    "lifetime_average_daily_dose",
    "dermal_absorbed_dose",
    "inhalation_exposure_concentration",
]


def _as_array(value):
    if np.isscalar(value):
        return float(value)
    return np.asarray(value, dtype=float)


def _check_positive(name: str, value) -> None:
    arr = np.asarray(value, dtype=float)
    if np.any(arr <= 0):
        raise ValueError(f"{name} must be greater than zero.")


def average_total_dose(concentration, ingestion_rate, unit: str = "mg/L"):
    """Average total dose (ATD), the mass of contaminant taken in per day.

    ``ATD = concentration x ingestion rate``

    Parameters
    ----------
    concentration : float or array_like
        Contaminant concentration in the water.
    ingestion_rate : float or array_like
        Water ingested, L/day.
    unit : str
        Unit of ``concentration``. Defaults to ``"mg/L"``. Field data is
        usually reported in ``"ug/L"``, so set this.

    Returns
    -------
    float or numpy.ndarray
        Dose in mg/day.

    Examples
    --------
    Rampur Diara children, Singh and Ghosh (2012) Table 4:

    >>> round(average_total_dose(52, 2.4, unit="ug/L"), 3)
    0.125
    """
    c = to_mg_per_l(_as_array(concentration), unit)
    ir = _as_array(ingestion_rate)
    _check_positive("ingestion_rate", ir)
    return c * ir


def chronic_daily_intake(
    concentration=None,
    ingestion_rate=None,
    body_weight=None,
    unit: str = "mg/L",
    *,
    total_dose=None,
    exposure_frequency=None,
    exposure_duration=None,
    averaging_time=None,
):
    """Chronic daily intake (CDI), the daily dose per kg of body weight.

    Simplified form, as used in Singh and Ghosh (2012)::

        CDI = (C x IR) / BW

    Full USEPA RAGS Part A form, used when the exposure terms are supplied::

        CDI = (C x IR x EF x ED) / (BW x AT)

    Parameters
    ----------
    concentration : float or array_like, optional
        Contaminant concentration. Give this with ``ingestion_rate``, or give
        ``total_dose`` instead.
    ingestion_rate : float or array_like, optional
        Water ingested, L/day.
    body_weight : float or array_like
        Body weight in kg. Required.
    unit : str
        Unit of ``concentration``. Defaults to ``"mg/L"``.
    total_dose : float or array_like, optional
        An already calculated ATD in mg/day, as an alternative to
        ``concentration`` and ``ingestion_rate``.
    exposure_frequency : float or array_like, optional
        Exposure frequency, days/year. Supplying this switches to the full form.
    exposure_duration : float or array_like, optional
        Exposure duration, years.
    averaging_time : float or array_like, optional
        Averaging time, days. For a non-carcinogenic effect use
        ``exposure_duration x 365``. For a carcinogenic effect use a lifetime,
        conventionally ``70 x 365 = 25550`` days. If omitted while the other
        two terms are given, ``exposure_duration x 365`` is assumed, which
        reproduces the simplified result.

    Returns
    -------
    float or numpy.ndarray
        Intake in mg/kg/day.

    Raises
    ------
    ValueError
        If the inputs are incomplete or not positive.

    Examples
    --------
    Rampur Diara children, Singh and Ghosh (2012) Table 4:

    >>> round(chronic_daily_intake(52, 2.4, 10, unit="ug/L"), 4)
    0.0125

    The same exposure written in the full form gives the same answer:

    >>> round(chronic_daily_intake(52, 2.4, 10, unit="ug/L",
    ...                            exposure_frequency=365,
    ...                            exposure_duration=30,
    ...                            averaging_time=30 * 365), 4)
    0.0125
    """
    if body_weight is None:
        raise ValueError("body_weight is required.")
    bw = _as_array(body_weight)
    _check_positive("body_weight", bw)

    if total_dose is not None:
        if concentration is not None or ingestion_rate is not None:
            raise ValueError(
                "Give either total_dose, or concentration and ingestion_rate, not both."
            )
        atd = _as_array(total_dose)
    else:
        if concentration is None or ingestion_rate is None:
            raise ValueError(
                "Give concentration and ingestion_rate, or total_dose."
            )
        atd = average_total_dose(concentration, ingestion_rate, unit=unit)

    if exposure_frequency is None and exposure_duration is None and averaging_time is None:
        return atd / bw

    if exposure_frequency is None or exposure_duration is None:
        raise ValueError(
            "The full USEPA form needs both exposure_frequency and "
            "exposure_duration. Leave all three out for the simplified form."
        )
    ef = _as_array(exposure_frequency)
    ed = _as_array(exposure_duration)
    _check_positive("exposure_frequency", ef)
    _check_positive("exposure_duration", ed)
    at = _as_array(averaging_time) if averaging_time is not None else ed * 365.0
    _check_positive("averaging_time", at)
    return (atd * ef * ed) / (bw * at)


def lifetime_average_daily_dose(
    concentration,
    ingestion_rate,
    body_weight,
    exposure_frequency,
    exposure_duration,
    lifetime_years: float = 70.0,
    unit: str = "mg/L",
):
    """Lifetime average daily dose (LADD), averaged over a full lifetime.

    This is the intake a carcinogenic risk should be based on under USEPA
    RAGS Part A. It equals :func:`chronic_daily_intake` with the averaging
    time set to ``lifetime_years x 365``.

    Returns
    -------
    float or numpy.ndarray
        Dose in mg/kg/day.
    """
    return chronic_daily_intake(
        concentration,
        ingestion_rate,
        body_weight,
        unit=unit,
        exposure_frequency=exposure_frequency,
        exposure_duration=exposure_duration,
        averaging_time=lifetime_years * 365.0,
    )


def dermal_absorbed_dose(
    concentration,
    body_weight,
    skin_area,
    permeability,
    exposure_time=0.58,
    exposure_frequency=350.0,
    exposure_duration=30.0,
    averaging_time=None,
    unit: str = "mg/L",
):
    """Dermally absorbed dose from contact with water, USEPA RAGS Part E.

    ``DAD = (C x Kp x SA x ET x EF x ED x CF) / (BW x AT)``

    where ``CF`` is 0.001 L/cm3, converting the product of a cm/hour
    permeability and a cm2 skin area into litres.

    Parameters
    ----------
    concentration : float or array_like
        Contaminant concentration in the water.
    body_weight : float or array_like
        Body weight, kg.
    skin_area : float or array_like
        Exposed skin surface area, cm2.
    permeability : float or array_like
        Dermal permeability coefficient Kp, cm/hour. Available on a
        :class:`~healthrisk.constants.ToxicityProfile` as ``dermal_kp``.
    exposure_time : float or array_like
        Hours of contact per event. Defaults to 0.58, the USEPA bathing default.
    exposure_frequency : float or array_like
        Events per year. Defaults to 350.
    exposure_duration : float or array_like
        Years of exposure. Defaults to 30.
    averaging_time : float or array_like, optional
        Days. Defaults to ``exposure_duration x 365``.
    unit : str
        Unit of ``concentration``.

    Returns
    -------
    float or numpy.ndarray
        Absorbed dose in mg/kg/day.
    """
    c = to_mg_per_l(_as_array(concentration), unit)
    bw = _as_array(body_weight)
    _check_positive("body_weight", bw)
    sa = _as_array(skin_area)
    kp = _as_array(permeability)
    et = _as_array(exposure_time)
    ef = _as_array(exposure_frequency)
    ed = _as_array(exposure_duration)
    at = _as_array(averaging_time) if averaging_time is not None else ed * 365.0
    _check_positive("averaging_time", at)
    conversion = 1e-3  # L per cm3
    return (c * kp * sa * et * ef * ed * conversion) / (bw * at)


def inhalation_exposure_concentration(
    concentration,
    exposure_time=24.0,
    exposure_frequency=350.0,
    exposure_duration=30.0,
    averaging_time=None,
    unit: str = "mg/m3",
):
    """Time weighted exposure concentration for the inhalation pathway.

    ``EC = (C x ET x EF x ED) / AT``

    Parameters
    ----------
    concentration : float or array_like
        Contaminant concentration in air.
    exposure_time : float or array_like
        Hours per day. Defaults to 24.
    exposure_frequency : float or array_like
        Days per year. Defaults to 350.
    exposure_duration : float or array_like
        Years. Defaults to 30.
    averaging_time : float or array_like, optional
        Hours. Defaults to ``exposure_duration x 365 x 24``.
    unit : str
        Unit of ``concentration``.

    Returns
    -------
    float or numpy.ndarray
        Exposure concentration in mg/m3.
    """
    from .units import convert_concentration

    c = convert_concentration(_as_array(concentration), unit, "mg/m3")
    et = _as_array(exposure_time)
    ef = _as_array(exposure_frequency)
    ed = _as_array(exposure_duration)
    at = _as_array(averaging_time) if averaging_time is not None else ed * 365.0 * 24.0
    _check_positive("averaging_time", at)
    return (c * et * ef * ed) / at
