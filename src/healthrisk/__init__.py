"""healthrisk: human health risk assessment from contaminated water.

Implements the USEPA (1989) health risk assessment method as applied in

    Singh, S. K. and Ghosh, A. K. (2012). Health risk assessment due to
    groundwater arsenic contamination: children are at high risk.
    Human and Ecological Risk Assessment, 18(4), 751-766.

    Singh, S. K., Ghosh, A. K., Kumar, A., et al. (2014). Groundwater arsenic
    contamination and associated health risks in Bihar, India.
    International Journal of Environmental Research, 8(1), 49-60.

The chain is::

    ATD = C x IR                 average total dose,    mg/day
    CDI = ATD / BW               chronic daily intake,  mg/kg/day
    CR  = CDI x SF               cancer risk,           unitless
    HQ  = CDI / RfD              hazard quotient,       unitless

Quick start
-----------
>>> import healthrisk as hr
>>> cdi = hr.chronic_daily_intake(52, 2.4, 10, unit="ug/L")
>>> round(hr.hazard_quotient(cdi), 1)
41.6
>>> round(hr.cancer_risk_per(cdi))
19
"""

from __future__ import annotations

from .assess import assess, assess_population, summarise
from .constants import (
    ARSENIC_ORAL_RFD,
    ARSENIC_ORAL_SLOPE_FACTOR,
    ToxicityProfile,
    get_contaminant,
    list_contaminants,
    register_contaminant,
)
from .datasets import CITATIONS, list_datasets, load_hera2012, load_ijer2014
from .exceptions import (
    HealthRiskError,
    MissingToxicityValueError,
    UnitError,
    UnknownContaminantError,
)
from .exposure import (
    average_total_dose,
    chronic_daily_intake,
    dermal_absorbed_dose,
    inhalation_exposure_concentration,
    lifetime_average_daily_dose,
)
from .population import (
    AGE_GROUPS,
    BODY_WEIGHTS,
    DEFAULT_INGESTION_RATES,
    AgeGroup,
    body_weight_for,
    get_age_groups,
)
from .risk import (
    ACCEPTABLE_CANCER_RISK_RANGE,
    HAZARD_THRESHOLD,
    cancer_risk,
    cancer_risk_per,
    hazard_index,
    hazard_quotient,
    interpret_cancer_risk,
    interpret_hazard_quotient,
)
from .units import convert_concentration, to_mg_per_kg, to_mg_per_l

__version__ = "0.1.0"

# Short aliases matching the notation used in the papers.
ATD = average_total_dose
CDI = chronic_daily_intake
CR = cancer_risk
HQ = hazard_quotient
HI = hazard_index

__all__ = [
    "__version__",
    # exposure
    "average_total_dose",
    "chronic_daily_intake",
    "lifetime_average_daily_dose",
    "dermal_absorbed_dose",
    "inhalation_exposure_concentration",
    # risk
    "cancer_risk",
    "cancer_risk_per",
    "hazard_quotient",
    "hazard_index",
    "interpret_cancer_risk",
    "interpret_hazard_quotient",
    "ACCEPTABLE_CANCER_RISK_RANGE",
    "HAZARD_THRESHOLD",
    # table level
    "assess",
    "assess_population",
    "summarise",
    # contaminants
    "ToxicityProfile",
    "get_contaminant",
    "register_contaminant",
    "list_contaminants",
    "ARSENIC_ORAL_RFD",
    "ARSENIC_ORAL_SLOPE_FACTOR",
    # population
    "AgeGroup",
    "AGE_GROUPS",
    "BODY_WEIGHTS",
    "DEFAULT_INGESTION_RATES",
    "get_age_groups",
    "body_weight_for",
    # units
    "convert_concentration",
    "to_mg_per_l",
    "to_mg_per_kg",
    # data
    "load_hera2012",
    "load_ijer2014",
    "list_datasets",
    "CITATIONS",
    # errors
    "HealthRiskError",
    "UnknownContaminantError",
    "MissingToxicityValueError",
    "UnitError",
    # aliases
    "ATD",
    "CDI",
    "CR",
    "HQ",
    "HI",
]
