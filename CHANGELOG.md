# Changelog

All notable changes to this project are documented here. The format follows
Keep a Changelog, and the project uses semantic versioning.

## [0.1.0] - 2026-12-26

First release.

### Added
- Exposure models: `average_total_dose`, `chronic_daily_intake` in both the
  simplified and the full USEPA RAGS Part A form,
  `lifetime_average_daily_dose`, `dermal_absorbed_dose` and
  `inhalation_exposure_concentration`.
- Risk characterisation: `cancer_risk`, `cancer_risk_per`, `hazard_quotient`,
  `hazard_index`, with interpretation helpers against the USEPA acceptable
  cancer risk range and the hazard threshold of 1.
- Table level `assess`, `assess_population` and `summarise` for pandas data.
- Contaminant registry with 16 contaminants, each carrying its source, plus
  `register_contaminant` for adding your own.
- Explicit unit handling for ug/L, mg/L, ppb, ppm and others.
- Age group and body weight schemes for USEPA (1986) and USEPA (2011).
- Published datasets from Singh and Ghosh (2012) and Singh et al. (2014).
- Validation suite reproducing all three published result tables.

### Changed
- Minimum supported Python is now 3.10. Python 3.9 reached end of life in
  October 2025 and is no longer security supported, and current numpy and
  pandas releases have dropped it.

### Fixed
- Loading a bundled dataset raised `TypeError` on Python 3.9 and 3.10. The
  `healthrisk.data` directory has no `__init__.py`, so its module spec origin
  is `None` and `importlib.resources.files()` fails on those versions. The
  data files are now located from the module path instead. Found by the test
  matrix before release.

### Notes
- The CDI formula printed in Singh et al. (2014) multiplies by body weight.
  The published tables divide, as does Singh and Ghosh (2012). This package
  divides. See the README.
