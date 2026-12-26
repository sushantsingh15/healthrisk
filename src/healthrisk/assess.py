"""Table level assessment.

:func:`assess` takes a table of survey data and returns the full set of
columns reported in Singh and Ghosh (2012) Table 4 and Singh et al. (2014)
Table 4: average total dose, chronic daily intake, cancer risk, cancer risk
per 1000, and hazard quotient, with an interpretation of each.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import pandas as pd

from .constants import ToxicityProfile, get_contaminant
from .exposure import average_total_dose, chronic_daily_intake
from .population import body_weight_for, get_age_groups
from .risk import (
    cancer_risk,
    cancer_risk_per,
    hazard_quotient,
    interpret_cancer_risk,
    interpret_hazard_quotient,
)

__all__ = ["assess", "assess_population", "summarise"]


def _resolve_body_weight(data: pd.DataFrame, body_weight, scheme: str) -> pd.Series:
    if body_weight is not None:
        if isinstance(body_weight, str):
            if body_weight not in data.columns:
                raise KeyError(f"Column {body_weight!r} is not in the table.")
            return data[body_weight].astype(float)
        return pd.Series(
            np.broadcast_to(np.asarray(body_weight, dtype=float), (len(data),)),
            index=data.index,
            dtype=float,
        )
    for candidate in ("body_weight", "bodyweight", "weight", "weight_kg", "bw"):
        if candidate in data.columns:
            return data[candidate].astype(float)
    for candidate in ("age_group", "age", "ages", "age_mid", "age_midpoint"):
        if candidate in data.columns:
            col = data[candidate]
            groups = {g.label: g.body_weight for g in get_age_groups(scheme)}
            if pd.api.types.is_numeric_dtype(col):
                return col.astype(float).map(lambda a: body_weight_for(a, scheme))
            mapped = col.astype(str).str.strip().map(groups)
            if mapped.notna().all():
                return mapped.astype(float)
            unknown = sorted(set(col.astype(str).str.strip()) - set(groups))
            raise KeyError(
                "These age group labels are not in the "
                f"{scheme!r} scheme: {', '.join(unknown)}. "
                "Expected " + ", ".join(groups) + ", or add a 'body_weight' column."
            )
    raise KeyError(
        "Could not find body weights. Add a 'body_weight' column, or an "
        "'age_group' column using the labels "
        + ", ".join(g.label for g in get_age_groups(scheme))
        + ", or pass body_weight= explicitly."
    )


def _resolve_column(data: pd.DataFrame, given, candidates, label: str) -> pd.Series:
    if given is not None:
        if isinstance(given, str):
            if given not in data.columns:
                raise KeyError(f"Column {given!r} is not in the table.")
            return data[given].astype(float)
        return pd.Series(
            np.broadcast_to(np.asarray(given, dtype=float), (len(data),)),
            index=data.index,
            dtype=float,
        )
    for candidate in candidates:
        if candidate in data.columns:
            return data[candidate].astype(float)
    raise KeyError(
        f"Could not find {label}. Expected one of "
        + ", ".join(repr(c) for c in candidates)
        + ", or pass it explicitly."
    )


def assess(
    data: pd.DataFrame,
    contaminant: str | ToxicityProfile = "arsenic",
    *,
    concentration: str | float | Sequence | None = None,
    ingestion_rate: str | float | Sequence | None = None,
    body_weight: str | float | Sequence | None = None,
    unit: str = "ug/L",
    age_scheme: str = "usepa1986",
    rfd: float | None = None,
    slope_factor: float | None = None,
    per: int = 1000,
    exposure_frequency=None,
    exposure_duration=None,
    averaging_time=None,
    round_to: int | None = None,
    keep_inputs: bool = True,
) -> pd.DataFrame:
    """Run a full ingestion risk assessment over a table of survey data.

    Parameters
    ----------
    data : pandas.DataFrame
        One row per group or per person.
    contaminant : str or ToxicityProfile
        Contaminant name, symbol or profile. Defaults to arsenic.
    concentration : str, float or sequence, optional
        Column name holding the concentration, or a value applied to every row.
        If omitted, a column named ``concentration``, ``as_in_water``,
        ``conc`` or ``c`` is used.
    ingestion_rate : str, float or sequence, optional
        Column name holding the ingestion rate in L/day, or a value for every
        row. If omitted, ``ingestion_rate``, ``ir`` or ``intake_rate`` is used.
    body_weight : str, float or sequence, optional
        Column name holding body weight in kg, or a value for every row. If
        omitted, a weight column is looked for, then an ``age_group`` or
        ``age`` column is mapped through ``age_scheme``.
    unit : str
        Unit of the concentration. Defaults to ``"ug/L"``, which is how field
        data is normally reported. Set it to ``"mg/L"`` if that is your unit.
    age_scheme : str
        Age group scheme used when body weights are derived from ages.
    rfd, slope_factor : float, optional
        Override the registry toxicity values.
    per : int
        Population size for the ``cancer_risk_per`` column. Defaults to 1000.
    exposure_frequency, exposure_duration, averaging_time : optional
        Supply these to use the full USEPA RAGS Part A exposure form instead
        of the simplified form.
    round_to : int, optional
        Round the numeric output columns to this many decimal places.
    keep_inputs : bool
        Keep the original columns alongside the results. Defaults to True.

    Returns
    -------
    pandas.DataFrame
        The input columns, if kept, plus ``total_dose``, ``cdi``,
        ``cancer_risk``, ``cancer_risk_per_<per>``, ``hazard_quotient``,
        ``cancer_risk_interpretation`` and ``hazard_interpretation``.
        A ``cancer_risk`` column is omitted when the contaminant has no
        slope factor.

    Examples
    --------
    >>> import pandas as pd
    >>> df = pd.DataFrame({"age_group": ["5-10", "40+"],
    ...                    "concentration": [52, 52],
    ...                    "ingestion_rate": [2.4, 6.1]})
    >>> out = assess(df)
    >>> out["hazard_quotient"].round(1).tolist()
    [41.6, 15.1]
    """
    if not isinstance(data, pd.DataFrame):
        data = pd.DataFrame(data)
    if len(data) == 0:
        raise ValueError("The table is empty.")

    profile = get_contaminant(contaminant)

    conc = _resolve_column(
        data,
        concentration,
        ("concentration", "as_in_water", "as_in_water_ug_l", "conc", "c"),
        "the concentration column",
    )
    ir = _resolve_column(
        data,
        ingestion_rate,
        ("ingestion_rate", "ir", "intake_rate", "water_intake", "consumption"),
        "the ingestion rate column",
    )
    bw = _resolve_body_weight(data, body_weight, age_scheme)

    if np.any(conc.to_numpy() < 0):
        raise ValueError("Concentrations cannot be negative.")

    atd = average_total_dose(conc.to_numpy(), ir.to_numpy(), unit=unit)
    cdi = chronic_daily_intake(
        total_dose=atd,
        body_weight=bw.to_numpy(),
        exposure_frequency=exposure_frequency,
        exposure_duration=exposure_duration,
        averaging_time=averaging_time,
    )

    out = data.copy() if keep_inputs else pd.DataFrame(index=data.index)
    out["body_weight"] = bw.to_numpy()
    out["total_dose"] = atd
    out["cdi"] = cdi

    try:
        hq = hazard_quotient(cdi, contaminant=profile, rfd=rfd)
        out["hazard_quotient"] = hq
        out["hazard_interpretation"] = interpret_hazard_quotient(hq)
    except Exception as exc:  # no RfD available
        out.attrs["hazard_quotient_unavailable"] = str(exc)

    if slope_factor is not None or profile.carcinogen:
        cr = cancer_risk(cdi, contaminant=profile, slope_factor=slope_factor)
        out["cancer_risk"] = cr
        out[f"cancer_risk_per_{per}"] = cancer_risk_per(
            cdi, per=per, contaminant=profile, slope_factor=slope_factor
        )
        out["cancer_risk_interpretation"] = interpret_cancer_risk(cr)
    else:
        out.attrs["cancer_risk_unavailable"] = (
            f"No oral slope factor is defined for {profile.name}."
        )

    out.attrs["contaminant"] = profile.name
    out.attrs["rfd"] = rfd if rfd is not None else profile.oral_rfd
    out.attrs["slope_factor"] = (
        slope_factor if slope_factor is not None else profile.oral_slope_factor
    )
    out.attrs["concentration_unit"] = unit
    out.attrs["exposure_form"] = (
        "usepa_full" if exposure_frequency is not None else "simplified"
    )

    if round_to is not None:
        numeric = out.select_dtypes(include="number").columns
        out[numeric] = out[numeric].round(round_to)
    return out


def assess_population(
    concentration,
    ingestion_rates=None,
    contaminant: str | ToxicityProfile = "arsenic",
    *,
    unit: str = "ug/L",
    age_scheme: str = "usepa1986",
    **kwargs,
) -> pd.DataFrame:
    """Assess a standard set of age groups at one concentration.

    A short cut for the common case of a single water source and the default
    age bands.

    Parameters
    ----------
    concentration : float
        Contaminant concentration in the water.
    ingestion_rates : dict or sequence, optional
        Ingestion rate in L/day per age group label. Defaults to the rates
        reported by Singh and Ghosh (2012).
    contaminant : str or ToxicityProfile
    unit : str
        Unit of ``concentration``.
    age_scheme : str
        Age group scheme to use.
    **kwargs
        Passed to :func:`assess`.

    Returns
    -------
    pandas.DataFrame

    Examples
    --------
    >>> out = assess_population(52)
    >>> out["hazard_quotient"].round(1).tolist()
    [41.6, 12.1, 14.4, 15.1]
    """
    from .population import DEFAULT_INGESTION_RATES

    groups = get_age_groups(age_scheme)
    labels = [g.label for g in groups]
    if ingestion_rates is None:
        rates = [DEFAULT_INGESTION_RATES.get(label) for label in labels]
        if any(r is None for r in rates):
            raise ValueError(
                f"No default ingestion rates for the {age_scheme!r} scheme. "
                "Pass ingestion_rates explicitly."
            )
    elif isinstance(ingestion_rates, dict):
        missing = [label for label in labels if label not in ingestion_rates]
        if missing:
            raise KeyError(f"No ingestion rate given for: {', '.join(missing)}.")
        rates = [ingestion_rates[label] for label in labels]
    else:
        rates = list(ingestion_rates)
        if len(rates) != len(labels):
            raise ValueError(
                f"Got {len(rates)} ingestion rates for {len(labels)} age groups."
            )

    frame = pd.DataFrame(
        {
            "age_group": labels,
            "body_weight": [g.body_weight for g in groups],
            "concentration": float(concentration),
            "ingestion_rate": rates,
        }
    )
    return assess(frame, contaminant=contaminant, unit=unit, age_scheme=age_scheme, **kwargs)


def summarise(result: pd.DataFrame, by: str | None = None) -> pd.DataFrame:
    """Summarise an :func:`assess` result as ranges, the way papers report it.

    Parameters
    ----------
    result : pandas.DataFrame
        Output of :func:`assess`.
    by : str, optional
        Column to group by, for example a village or district column.

    Returns
    -------
    pandas.DataFrame
        Minimum, maximum and mean of each risk column.
    """
    cols = [
        c
        for c in ("total_dose", "cdi", "hazard_quotient", "cancer_risk")
        if c in result.columns
    ]
    if not cols:
        raise ValueError("No risk columns found. Pass the output of assess().")
    if by is None:
        stats = result[cols].agg(["min", "max", "mean"]).T
        stats.index.name = "metric"
        return stats
    if by not in result.columns:
        raise KeyError(f"Column {by!r} is not in the table.")
    grouped = result.groupby(by)[cols].agg(["min", "max", "mean"])
    return grouped
