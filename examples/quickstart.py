"""Reproduce the headline findings of Singh and Ghosh (2012)."""

import healthrisk as hr

# One child drinking from a Haldichapra hand tube well.
cdi = hr.chronic_daily_intake(
    concentration=231, ingestion_rate=2.5, body_weight=10, unit="ug/L"
)
print(f"Chronic daily intake: {cdi:.3f} mg/kg/day")
print(f"Hazard quotient:      {hr.hazard_quotient(cdi):.1f} "
      f"({hr.interpret_hazard_quotient(hr.hazard_quotient(cdi))})")
print(f"Cancer risk:          {hr.cancer_risk_per(cdi):.0f} per 1000 people")
print()

# The whole surveyed population, both study areas.
table = hr.load_hera2012("drinking")
result = hr.assess(table, unit="ug/L")
print(
    result[
        ["project_area", "age_group", "hazard_quotient", "cancer_risk_per_1000"]
    ].to_string(index=False)
)
print()
print(hr.summarise(result, by="project_area")["hazard_quotient"].round(1).to_string())
