# healthrisk

[![tests](https://github.com/sushantsingh15/healthrisk/actions/workflows/tests.yml/badge.svg)](https://github.com/sushantsingh15/healthrisk/actions/workflows/tests.yml)
[![Python](https://img.shields.io/badge/python-3.10%20to%203.13-blue)](https://pypi.org/project/healthrisk/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25659017.svg)](https://doi.org/10.5281/zenodo.25659017)

Human health risk assessment for contaminated water, in Python.

Implements the USEPA (1989) risk assessment chain as applied in two published
studies of groundwater arsenic contamination in Bihar, India. The published
result tables of both papers ship with the package and are reproduced by the
test suite on every build, so the numbers this package produces are the numbers
that appeared in print.

## Install

```bash
pip install healthrisk
```

## The method

| Step | Formula | Units |
| --- | --- | --- |
| Average total dose | `ATD = C x IR` | mg/day |
| Chronic daily intake | `CDI = ATD / BW` | mg/kg/day |
| Cancer risk | `CR = CDI x SF` | unitless |
| Hazard quotient | `HQ = CDI / RfD` | unitless |

`C` is the contaminant concentration in water, `IR` the water ingestion rate in
L/day, `BW` the body weight in kg, `SF` the oral slope factor (also called the
potency factor) and `RfD` the oral reference dose.

For inorganic arsenic the USEPA IRIS values are `SF = 1.5 (mg/kg/day)^-1` and
`RfD = 3 x 10^-4 mg/kg/day`.

A hazard quotient at or below 1 implies no significant risk of non-carcinogenic
effects. A cancer risk between 1 in 1,000,000 and 1 in 10,000 is within the
range USEPA treats as acceptable.

## Quick start

```python
import healthrisk as hr

cdi = hr.chronic_daily_intake(
    concentration=52,     # ug/L arsenic
    ingestion_rate=2.4,   # L/day
    body_weight=10,       # kg, a child aged 5 to 10
    unit="ug/L",
)

hr.hazard_quotient(cdi)       # 41.6
hr.cancer_risk(cdi)           # 0.019
hr.cancer_risk_per(cdi, 1000) # 18.7 cases per 1000 people
```

Short aliases matching the notation in the papers are available too: `hr.ATD`,
`hr.CDI`, `hr.CR`, `hr.HQ`, `hr.HI`.

## Assessing a whole survey

`assess` takes a table and returns every reported column, with body weights
filled in from the age group when you do not have measured weights.

```python
import pandas as pd
import healthrisk as hr

survey = pd.DataFrame({
    "village":        ["Rampur Diara", "Rampur Diara", "Haldichapra", "Haldichapra"],
    "age_group":      ["5-10",         "40+",          "5-10",        "40+"],
    "concentration":  [52,             52,             231,           231],
    "ingestion_rate": [2.4,            6.1,            2.5,           6.4],
})

result = hr.assess(survey, unit="ug/L")
print(result[["village", "age_group", "hazard_quotient", "cancer_risk_per_1000"]])
```

```
        village age_group  hazard_quotient  cancer_risk_per_1000
0  Rampur Diara      5-10            41.60                 18.72
1  Rampur Diara       40+            15.11                  6.80
2   Haldichapra      5-10           192.50                 86.63
3   Haldichapra       40+            70.40                 31.68
```

Group it the way a paper reports it:

```python
hr.summarise(result, by="village")
```

For a single water source and the standard age bands:

```python
hr.assess_population(concentration=231, unit="ug/L")
```

## Contaminants other than arsenic

Sixteen contaminants ship with reference doses and, where one exists, an oral
slope factor. Each carries the source it came from.

```python
hr.list_contaminants()
hr.list_contaminants(carcinogens_only=True)   # ['arsenic', 'chromium']

hr.hazard_quotient(0.004, contaminant="fluoride")
hr.hazard_index(intakes=[0.012, 0.004], contaminants=["arsenic", "fluoride"])
```

The package refuses to invent a value it does not have. Lead has no reference
dose in IRIS, so asking for its hazard quotient raises an error that says to use
a blood lead model instead. Pass `rfd=` or `slope_factor=` to override anything.

Add your own:

```python
from healthrisk import ToxicityProfile, register_contaminant

register_contaminant(ToxicityProfile(
    name="boron", symbol="B", oral_rfd=0.2, source="USEPA IRIS",
))
```

## Units

Concentrations are usually reported in ug/L and the arithmetic needs mg/L. Every
entry point takes an explicit `unit`, so the conversion is never implicit. Read
a ug/L value as mg/L and the hazard quotient comes out a thousand times too high.

```python
hr.convert_concentration(52, "ug/L", "mg/L")   # 0.052
```

`ug/L`, `µg/L`, `ppb`, `mg/L`, `ppm`, `ng/L`, `mg/kg`, `ug/kg`, `mg/m3` and
`ug/m3` are understood, in any capitalisation and spacing.

## The full USEPA exposure form

The simplified form above needs only what a field survey yields. When you have
exposure frequency and duration, use the full RAGS Part A form:

```
CDI = (C x IR x EF x ED) / (BW x AT)
```

```python
hr.chronic_daily_intake(
    52, 2.4, 10, unit="ug/L",
    exposure_frequency=350,    # days per year
    exposure_duration=30,      # years
    averaging_time=30 * 365,   # days
)

# Averaged over a lifetime, as a cancer risk should be:
hr.lifetime_average_daily_dose(
    52, 2.4, 10, exposure_frequency=350, exposure_duration=30, unit="ug/L",
)
```

The two forms agree exactly when exposure is continuous over the averaging
period, which is the assumption the simplified form makes.

## Other pathways

```python
hr.dermal_absorbed_dose(52, body_weight=70, skin_area=18000,
                        permeability=1e-3, unit="ug/L")

hr.inhalation_exposure_concentration(0.05, exposure_time=24, unit="mg/m3")
```

## Published datasets

```python
hr.load_hera2012("drinking")   # Table 4, drinking water only
hr.load_hera2012("total")      # Table 5, drinking plus cooking water
hr.load_ijer2014()             # Table 4, Vaishali and Bhagalpur
```

Each carries its citation in `df.attrs["citation"]`.

## Two notes on the source papers

**The CDI formula.** Singh et al. (2014) prints
`CDI = ATD(mg) x Bodyweight(kg)`. That is a typesetting error. Singh and Ghosh
(2012) states it correctly as `CDI = Total Dose (mg) / Bodyweight (kg)`, and
every row of both papers' result tables is computed by division. This package
divides.

**HQ and HI.** Both papers label the single contaminant result `HI`. For one
contaminant and one pathway the hazard quotient and the hazard index are the
same number, so `hazard_quotient` reproduces the published values exactly. Use
`hazard_index` when you are adding across contaminants or pathways, which is
what a hazard index properly means.

## Validation

```bash
pytest
```

The suite reproduces Table 4 and Table 5 of Singh and Ghosh (2012) and Table 4
of Singh et al. (2014), along with the hazard quotient ranges and cancer risk
figures quoted in both abstracts. Tolerances are set only as wide as the
printing precision of the published tables, which is under 2 percent.

## References

Singh, S. K. and Ghosh, A. K. (2012). Health risk assessment due to groundwater
arsenic contamination: children are at high risk. *Human and Ecological Risk
Assessment*, 18(4), 751-766. doi:10.1080/10807039.2012.688700

Singh, S. K., Ghosh, A. K., Kumar, A., et al. (2014). Groundwater arsenic
contamination and associated health risks in Bihar, India. *International
Journal of Environmental Research*, 8(1), 49-60.

USEPA (1989). *Risk Assessment Guidance for Superfund, Volume I: Human Health
Evaluation Manual (Part A)*. EPA/540/1-89/002.

USEPA (2004). *Risk Assessment Guidance for Superfund, Volume I, Part E:
Supplemental Guidance for Dermal Risk Assessment*. EPA/540/R/99/005.

## Citing

If this package supports published work, please cite the software and the two
papers above.

Software:

> Singh, S. K. (2026). *healthrisk: USEPA human health risk assessment for
> contaminated water* (version 0.1.0) [Computer software].
> doi:10.5281/zenodo.25659017

BibTeX:

```bibtex
@software{singh_healthrisk_2026,
  author  = {Singh, Sushant Kumar},
  title   = {healthrisk: USEPA human health risk assessment for contaminated water},
  year    = {2026},
  version = {0.1.0},
  doi     = {10.5281/zenodo.25659017},
  url     = {https://github.com/sushantsingh15/healthrisk}
}
```

The DOI above is the concept DOI. It always resolves to the newest release,
so a reference using it stays valid. Version 0.1.0 also has a DOI of its own,
10.5281/zenodo.25659018, for when you need to pin the exact version used.

GitHub also builds a citation from `CITATION.cff`. Click **Cite this
repository** on the repository page.

## Licence

MIT
