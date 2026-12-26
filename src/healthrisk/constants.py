"""Toxicity values and the contaminant registry.

Every value carries the source it came from, so an assessment built with this
package can be traced back to a published reference.

The oral reference dose (RfD) and oral slope factor (SF, also called the
potency factor, PF) are the two values the classic drinking water assessment
needs. Inhalation values (RfC, IUR) and the dermal permeability coefficient
(Kp) are included for the extended pathways.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

from .exceptions import MissingToxicityValueError, UnknownContaminantError

__all__ = [
    "ToxicityProfile",
    "get_contaminant",
    "register_contaminant",
    "list_contaminants",
    "REGISTRY",
    "ARSENIC_ORAL_SLOPE_FACTOR",
    "ARSENIC_ORAL_RFD",
]

#: Oral slope factor for inorganic arsenic, (mg/kg/day)^-1, USEPA IRIS.
#: This is the "potency factor (PF)" of Singh and Ghosh (2012).
ARSENIC_ORAL_SLOPE_FACTOR = 1.5

#: Oral reference dose for inorganic arsenic, mg/kg/day, USEPA IRIS.
ARSENIC_ORAL_RFD = 3e-4


@dataclass(frozen=True)
class ToxicityProfile:
    """Toxicity values for one contaminant.

    Attributes
    ----------
    name : str
        Canonical lower case name, for example ``"arsenic"``.
    symbol : str
        Chemical symbol or short code, for example ``"As"``.
    oral_rfd : float or None
        Oral reference dose, mg/kg/day. Used for the hazard quotient.
    oral_slope_factor : float or None
        Oral slope factor, (mg/kg/day)^-1. Used for cancer risk.
    inhalation_rfc : float or None
        Inhalation reference concentration, mg/m3.
    inhalation_unit_risk : float or None
        Inhalation unit risk, (ug/m3)^-1.
    dermal_kp : float or None
        Dermal permeability coefficient in water, cm/hour.
    gi_absorption : float
        Fraction of an oral dose absorbed from the gastrointestinal tract.
        Used to adjust an oral RfD to a dermal RfD. Defaults to 1.0.
    carcinogen : bool
        Whether the contaminant has an oral cancer slope factor.
    source : str
        Where the values came from.
    notes : str
        Anything a user should know before relying on the values.
    """

    name: str
    symbol: str = ""
    oral_rfd: float | None = None
    oral_slope_factor: float | None = None
    inhalation_rfc: float | None = None
    inhalation_unit_risk: float | None = None
    dermal_kp: float | None = None
    gi_absorption: float = 1.0
    source: str = ""
    notes: str = ""
    aliases: tuple = field(default=(), repr=False)

    @property
    def carcinogen(self) -> bool:
        """True if an oral slope factor is defined."""
        return self.oral_slope_factor is not None

    def require_rfd(self) -> float:
        """Return the oral RfD, or raise if it is not defined."""
        if self.oral_rfd is None:
            raise MissingToxicityValueError(
                f"No oral reference dose is defined for {self.name!r}. "
                f"{self.notes or ''} "
                "Pass rfd= explicitly, or register a profile with one."
            )
        return self.oral_rfd

    def require_slope_factor(self) -> float:
        """Return the oral slope factor, or raise if it is not defined."""
        if self.oral_slope_factor is None:
            raise MissingToxicityValueError(
                f"No oral slope factor is defined for {self.name!r}, so a "
                "cancer risk cannot be calculated. "
                f"{self.notes or ''} "
                "Pass slope_factor= explicitly if you have a value."
            )
        return self.oral_slope_factor

    def dermal_rfd(self) -> float:
        """Oral RfD adjusted to an absorbed dose, per USEPA RAGS Part E."""
        return self.require_rfd() * self.gi_absorption

    def with_values(self, **changes) -> ToxicityProfile:
        """Return a copy of this profile with some values replaced."""
        return replace(self, **changes)


_IRIS = "USEPA IRIS"
_RAGS_E = "USEPA RAGS Part E (2004)"

_DEFAULTS = [
    ToxicityProfile(
        name="arsenic",
        symbol="As",
        oral_rfd=ARSENIC_ORAL_RFD,
        oral_slope_factor=ARSENIC_ORAL_SLOPE_FACTOR,
        inhalation_unit_risk=4.3e-3,
        dermal_kp=1e-3,
        gi_absorption=1.0,
        source=_IRIS,
        notes="Inorganic arsenic. Values used by Singh and Ghosh (2012) and Singh et al. (2014).",
        aliases=("as", "inorganic arsenic", "arsenic(iii)", "arsenic(v)"),
    ),
    ToxicityProfile(
        name="cadmium",
        symbol="Cd",
        oral_rfd=5e-4,
        oral_slope_factor=None,
        inhalation_unit_risk=1.8e-3,
        dermal_kp=1e-3,
        gi_absorption=0.05,
        source=_IRIS,
        notes="RfD shown is for cadmium in drinking water. IRIS gives no oral slope factor.",
        aliases=("cd",),
    ),
    ToxicityProfile(
        name="chromium",
        symbol="Cr",
        oral_rfd=3e-3,
        oral_slope_factor=0.5,
        inhalation_unit_risk=1.2e-2,
        dermal_kp=2e-3,
        gi_absorption=0.025,
        source=_IRIS + " (RfD); NJDEP (oral slope factor)",
        notes=(
            "Hexavalent chromium, Cr(VI). IRIS has no oral slope factor; the 0.5 "
            "value in wide use comes from NJDEP. State it in any publication."
        ),
        aliases=("cr", "cr(vi)", "chromium vi", "hexavalent chromium"),
    ),
    ToxicityProfile(
        name="lead",
        symbol="Pb",
        oral_rfd=None,
        oral_slope_factor=None,
        dermal_kp=1e-4,
        gi_absorption=1.0,
        source=_IRIS,
        notes=(
            "IRIS gives no RfD or oral slope factor for lead because no safe "
            "threshold is assumed. Use a blood lead model such as IEUBK instead. "
            "Some studies use a provisional RfD of 3.5e-3; pass it explicitly if you do."
        ),
        aliases=("pb",),
    ),
    ToxicityProfile(
        name="mercury",
        symbol="Hg",
        oral_rfd=3e-4,
        oral_slope_factor=None,
        inhalation_rfc=3e-4,
        dermal_kp=1e-3,
        gi_absorption=0.07,
        source=_IRIS,
        notes="Inorganic mercury, as mercuric chloride.",
        aliases=("hg", "inorganic mercury"),
    ),
    ToxicityProfile(
        name="nickel",
        symbol="Ni",
        oral_rfd=2e-2,
        oral_slope_factor=None,
        dermal_kp=2e-4,
        gi_absorption=0.04,
        source=_IRIS,
        notes="Soluble nickel salts.",
        aliases=("ni",),
    ),
    ToxicityProfile(
        name="copper",
        symbol="Cu",
        oral_rfd=4e-2,
        dermal_kp=1e-3,
        gi_absorption=0.57,
        source="USEPA HEAST",
        notes="",
        aliases=("cu",),
    ),
    ToxicityProfile(
        name="zinc",
        symbol="Zn",
        oral_rfd=0.3,
        dermal_kp=6e-4,
        gi_absorption=0.2,
        source=_IRIS,
        aliases=("zn",),
    ),
    ToxicityProfile(
        name="manganese",
        symbol="Mn",
        oral_rfd=0.024,
        dermal_kp=1e-3,
        gi_absorption=0.04,
        source=_IRIS,
        notes=(
            "0.024 mg/kg/day is the drinking water value (the IRIS dietary RfD of "
            "0.14 divided by a modifying factor of 3, then apportioned to water). "
            "Many groundwater studies use 0.024; some use 0.14. State which you use."
        ),
        aliases=("mn",),
    ),
    ToxicityProfile(
        name="iron",
        symbol="Fe",
        oral_rfd=0.7,
        dermal_kp=1e-3,
        source="USEPA PPRTV",
        aliases=("fe",),
    ),
    ToxicityProfile(
        name="fluoride",
        symbol="F",
        oral_rfd=0.06,
        dermal_kp=1e-3,
        source=_IRIS,
        aliases=("f", "fluorine"),
    ),
    ToxicityProfile(
        name="nitrate",
        symbol="NO3-N",
        oral_rfd=1.6,
        dermal_kp=1e-3,
        source=_IRIS,
        notes="Expressed as nitrate nitrogen. Divide a nitrate-as-NO3 value by 4.427.",
        aliases=("no3", "nitrate-n", "nitrate nitrogen"),
    ),
    ToxicityProfile(
        name="selenium",
        symbol="Se",
        oral_rfd=5e-3,
        dermal_kp=1e-3,
        source=_IRIS,
        aliases=("se",),
    ),
    ToxicityProfile(
        name="barium",
        symbol="Ba",
        oral_rfd=0.2,
        dermal_kp=1e-3,
        source=_IRIS,
        aliases=("ba",),
    ),
    ToxicityProfile(
        name="antimony",
        symbol="Sb",
        oral_rfd=4e-4,
        dermal_kp=1e-3,
        source=_IRIS,
        aliases=("sb",),
    ),
    ToxicityProfile(
        name="uranium",
        symbol="U",
        oral_rfd=3e-3,
        dermal_kp=1e-3,
        source="USEPA PPRTV",
        aliases=("u",),
    ),
]

REGISTRY: dict[str, ToxicityProfile] = {}
_ALIASES: dict[str, str] = {}


def _index(profile: ToxicityProfile) -> None:
    key = profile.name.strip().lower()
    REGISTRY[key] = profile
    _ALIASES[key] = key
    if profile.symbol:
        _ALIASES.setdefault(profile.symbol.strip().lower(), key)
    for alias in profile.aliases:
        _ALIASES[alias.strip().lower()] = key


for _p in _DEFAULTS:
    _index(_p)


def get_contaminant(name) -> ToxicityProfile:
    """Look up a contaminant by name, symbol or alias.

    Passing a :class:`ToxicityProfile` returns it unchanged, so callers can
    accept either a name or a profile.

    Examples
    --------
    >>> get_contaminant("As").oral_rfd
    0.0003
    >>> get_contaminant("arsenic").oral_slope_factor
    1.5
    """
    if isinstance(name, ToxicityProfile):
        return name
    if not isinstance(name, str):
        raise UnknownContaminantError(str(name), list(REGISTRY))
    key = _ALIASES.get(name.strip().lower())
    if key is None:
        raise UnknownContaminantError(name, list(REGISTRY))
    return REGISTRY[key]


def register_contaminant(profile: ToxicityProfile, overwrite: bool = False) -> ToxicityProfile:
    """Add a contaminant to the registry, or replace an existing one.

    Parameters
    ----------
    profile : ToxicityProfile
        The profile to add.
    overwrite : bool
        Allow replacing a contaminant that is already registered.

    Returns
    -------
    ToxicityProfile
        The profile that was registered.
    """
    if not isinstance(profile, ToxicityProfile):
        raise TypeError("register_contaminant expects a ToxicityProfile.")
    key = profile.name.strip().lower()
    if key in REGISTRY and not overwrite:
        raise ValueError(
            f"{profile.name!r} is already registered. Pass overwrite=True to replace it."
        )
    _index(profile)
    return profile


def list_contaminants(carcinogens_only: bool = False) -> list:
    """Return the registered contaminant names, sorted.

    Parameters
    ----------
    carcinogens_only : bool
        Return only contaminants that have an oral slope factor.
    """
    names = sorted(REGISTRY)
    if carcinogens_only:
        names = [n for n in names if REGISTRY[n].carcinogen]
    return names
