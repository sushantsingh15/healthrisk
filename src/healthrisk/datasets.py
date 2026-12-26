"""Published reference datasets.

These are the result tables of the two studies the package implements. They
serve as worked examples and as the validation set the test suite checks
against, so any change to the package that would alter a published number
fails the build.

References
----------
Singh, S. K. and Ghosh, A. K. (2012). Health risk assessment due to
groundwater arsenic contamination: children are at high risk.
*Human and Ecological Risk Assessment*, 18(4), 751-766.
doi:10.1080/10807039.2012.688700

Singh, S. K., Ghosh, A. K., Kumar, A., et al. (2014). Groundwater arsenic
contamination and associated health risks in Bihar, India.
*International Journal of Environmental Research*, 8(1), 49-60.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

__all__ = [
    "load_hera2012",
    "load_ijer2014",
    "list_datasets",
    "CITATIONS",
]

CITATIONS = {
    "hera2012": (
        "Singh, S. K. and Ghosh, A. K. (2012). Health risk assessment due to "
        "groundwater arsenic contamination: children are at high risk. "
        "Human and Ecological Risk Assessment, 18(4), 751-766. "
        "doi:10.1080/10807039.2012.688700"
    ),
    "ijer2014": (
        "Singh, S. K., Ghosh, A. K., Kumar, A., et al. (2014). Groundwater "
        "arsenic contamination and associated health risks in Bihar, India. "
        "International Journal of Environmental Research, 8(1), 49-60."
    ),
}

_FILES = {
    "hera2012_table4": "hera2012_table4.csv",
    "hera2012_table5": "hera2012_table5.csv",
    "ijer2014_table4": "ijer2014_table4.csv",
}


#: Directory holding the bundled CSV files.
#:
#: Resolved from this module's own location rather than through
#: importlib.resources, because importlib.resources.files() raises on
#: Python 3.9 and 3.10 for a package installed in editable mode, which is how
#: the test suite and continuous integration install it.
_DATA_DIR = Path(__file__).resolve().parent / "data"


def _read(key: str) -> pd.DataFrame:
    path = _DATA_DIR / _FILES[key]
    if not path.is_file():
        raise FileNotFoundError(
            f"Bundled dataset {_FILES[key]!r} is missing from {_DATA_DIR}. "
            "The package data may not have been installed; reinstall healthrisk."
        )
    return pd.read_csv(path)


def list_datasets() -> list:
    """Return the names of the bundled datasets."""
    return sorted(_FILES)


def load_hera2012(table: str = "drinking") -> pd.DataFrame:
    """Load the published result tables of Singh and Ghosh (2012).

    Parameters
    ----------
    table : str
        ``"drinking"`` for Table 4, exposure through drinking water only, or
        ``"total"`` for Table 5, drinking plus water used for cooking.

    Returns
    -------
    pandas.DataFrame
        Columns include ``concentration`` in ug/L, ``ingestion_rate`` in
        L/day, ``body_weight`` in kg, and the published ``total_dose``,
        ``cdi``, ``cancer_risk``, ``hazard_quotient`` and
        ``cancer_risk_per_1000``.

    Examples
    --------
    >>> load_hera2012().shape
    (8, 12)
    """
    key = {"drinking": "hera2012_table4", "table4": "hera2012_table4",
           "total": "hera2012_table5", "table5": "hera2012_table5"}.get(
        table.strip().lower()
    )
    if key is None:
        raise ValueError(
            f"Unknown table {table!r}. Use 'drinking' (Table 4) or 'total' (Table 5)."
        )
    df = _read(key)
    df.attrs["citation"] = CITATIONS["hera2012"]
    df.attrs["concentration_unit"] = "ug/L"
    return df


def load_ijer2014() -> pd.DataFrame:
    """Load Table 4 of Singh et al. (2014), the Vaishali and Bhagalpur survey.

    Returns
    -------
    pandas.DataFrame

    Examples
    --------
    >>> load_ijer2014()["district"].unique().tolist()
    ['Vaishali', 'Bhagalpur']
    """
    df = _read("ijer2014_table4")
    df.attrs["citation"] = CITATIONS["ijer2014"]
    df.attrs["concentration_unit"] = "ug/L"
    return df
