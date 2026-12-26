"""Unit handling for concentrations, masses and volumes.

Mixing micrograms per litre with milligrams per litre is the most common
source of error in a health risk assessment, so every public entry point in
this package accepts an explicit unit instead of assuming one.
"""

from __future__ import annotations

from collections.abc import Mapping

import numpy as np

from .exceptions import UnitError

__all__ = [
    "CONCENTRATION_UNITS",
    "convert_concentration",
    "to_mg_per_l",
    "to_mg_per_kg",
    "normalise_unit",
]

#: Multiplier that converts a concentration in the given unit to mg/L
#: (for liquids) or mg/kg (for solids). The two families share the same
#: numeric factors because both are "milligrams of contaminant per unit of
#: medium"; ``convert_concentration`` keeps them apart by name.
CONCENTRATION_UNITS: Mapping[str, float] = {
    # liquid media
    "mg/l": 1.0,
    "ug/l": 1e-3,
    "µg/l": 1e-3,
    "ppm": 1.0,  # 1 mg/L in dilute water
    "ppb": 1e-3,  # 1 ug/L in dilute water
    "ng/l": 1e-6,
    "g/l": 1e3,
    # solid media
    "mg/kg": 1.0,
    "ug/kg": 1e-3,
    "µg/kg": 1e-3,
    "g/kg": 1e3,
    # air
    "mg/m3": 1.0,
    "ug/m3": 1e-3,
    "µg/m3": 1e-3,
}

_LIQUID = {"mg/l", "ug/l", "µg/l", "ppm", "ppb", "ng/l", "g/l"}
_SOLID = {"mg/kg", "ug/kg", "µg/kg", "g/kg"}
_AIR = {"mg/m3", "ug/m3", "µg/m3"}


def normalise_unit(unit: str) -> str:
    """Return a canonical lower case unit string.

    Accepts common spellings such as ``"ug/L"``, ``"µg/l"``, ``"mg/m^3"``
    and ``"mg m-3"``.
    """
    if not isinstance(unit, str):
        raise UnitError(f"Unit must be a string, got {type(unit).__name__}.")
    u = unit.strip().lower()
    u = u.replace(" ", "").replace("^", "").replace("_", "")
    u = u.replace("per", "/")
    u = u.replace("m-3", "m3").replace("l-1", "/l").replace("kg-1", "/kg")
    u = u.replace("micro", "u")
    if u not in CONCENTRATION_UNITS:
        raise UnitError(
            f"Unrecognised concentration unit {unit!r}. "
            "Known units: " + ", ".join(sorted(set(CONCENTRATION_UNITS))) + "."
        )
    return u


def _family(unit: str) -> str:
    if unit in _LIQUID:
        return "liquid"
    if unit in _SOLID:
        return "solid"
    return "air"


def convert_concentration(value, frm: str, to: str):
    """Convert a concentration from one unit to another.

    Parameters
    ----------
    value : float or array_like
        The concentration to convert.
    frm, to : str
        Source and target units, for example ``"ug/L"`` and ``"mg/L"``.

    Returns
    -------
    float or numpy.ndarray

    Raises
    ------
    UnitError
        If a unit is unknown, or if the two units describe different media
        (converting mg/L to mg/kg is not meaningful without a density).

    Examples
    --------
    >>> round(convert_concentration(52, "ug/L", "mg/L"), 4)
    0.052
    """
    f = normalise_unit(frm)
    t = normalise_unit(to)
    if _family(f) != _family(t):
        raise UnitError(
            f"Cannot convert {frm!r} to {to!r}: different media "
            f"({_family(f)} and {_family(t)}). Convert by hand if you have a density."
        )
    factor = CONCENTRATION_UNITS[f] / CONCENTRATION_UNITS[t]
    if np.isscalar(value):
        return float(value) * factor
    return np.asarray(value, dtype=float) * factor


def to_mg_per_l(value, unit: str = "mg/L"):
    """Convert a liquid concentration to mg/L."""
    return convert_concentration(value, unit, "mg/L")


def to_mg_per_kg(value, unit: str = "mg/kg"):
    """Convert a solid concentration to mg/kg."""
    return convert_concentration(value, unit, "mg/kg")
