# Test results

## Automated

The Windows run of `python -m pytest -q` passed **24 tests**.

Coverage includes configuration and CSV schema alignment, data cleaning, scoring and skill gaps, filters and summaries, database queries and read-only behavior, Excel and PDF exports, chronological forecasting, and navigation through all 15 pages. The navigation test also creates, edits and resets a profile.

## Page rendering

All 15 page entrypoints were tested individually with Streamlit AppTest. Each displayed its expected title and selected the matching sidebar entry. Chromium also displayed every route through the main app with Dark Workspace enabled.

The tested entrypoints are `dashboard`, `profile`, `job_matching`, `live_jobs`, `job_market`, `skills_analysis`, `skill_gap`, `location_analysis`, `company_comparison`, `salary_analysis`, `career_simulator`, `excel_explorer`, `sql_analytics`, `powerbi` and `reports`.

`pages/common.py` remains a helper module. It has no independent page entrypoint.
Chromium also confirmed the helper is absent from navigation and the old
`/common` URL returns to the dashboard.

## Running application

The local Streamlit app was opened in Chromium. The dashboard rendered three charts, the matching and simulator pages rendered, a SQL query returned results, and an XLSX upload was cleaned and downloaded. Screenshots are in `screenshots/`.

The Remotive endpoint returned 14 listings during a separate connectivity check. Availability and results can change. Network access is required for live search.

Power BI Desktop was not available for verification. The package contains prepared CSVs, DAX measures, a theme and setup instructions. No PBIX is included.
