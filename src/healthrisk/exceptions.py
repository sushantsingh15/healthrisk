"""Exceptions raised by healthrisk."""

from __future__ import annotations


class HealthRiskError(Exception):
    """Base class for all healthrisk errors."""


class UnknownContaminantError(HealthRiskError, KeyError):
    """Raised when a contaminant is not in the toxicity registry."""

    def __init__(self, name: str, available: list[str] | None = None) -> None:
        msg = f"Unknown contaminant {name!r}."
        if available:
            msg += " Known contaminants: " + ", ".join(sorted(available)) + "."
            msg += " Register a new one with healthrisk.register_contaminant()."
        super().__init__(msg)
        self.name = name


class MissingToxicityValueError(HealthRiskError):
    """Raised when a required RfD, slope factor, RfC or IUR is not defined."""


class UnitError(HealthRiskError, ValueError):
    """Raised for an unrecognised or incompatible unit."""
