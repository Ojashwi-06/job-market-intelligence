from dashboard.database import (
    get_market_overview,
    get_skill_demand,
    get_salary_statistics,
    get_company_intelligence,
    get_daily_trends,
    get_pipeline_monitoring,
    get_job_explorer,
    get_skill_combinations,
    get_data_engineering_skills,
)

queries = {
    "Market Overview": get_market_overview,
    "Skill Demand": get_skill_demand,
    "Salary Statistics": get_salary_statistics,
    "Company Intelligence": get_company_intelligence,
    "Daily Trends": get_daily_trends,
    "Pipeline Monitoring": get_pipeline_monitoring,
    "Job Explorer": get_job_explorer,
    "Skill Combinations": get_skill_combinations,
    "Data Engineering Skills": get_data_engineering_skills,
}

passed = 0

print("\n===== DASHBOARD DATABASE TEST =====\n")

for name, function in queries.items():
    try:
        df = function()

        print(
            f"[PASS] {name}: "
            f"{len(df)} rows, "
            f"{len(df.columns)} columns"
        )

        passed += 1

    except Exception as error:
        print(f"[FAIL] {name}: {error}")

print(f"\nTests passed: {passed}/{len(queries)}")

if passed != len(queries):
    raise SystemExit(1)