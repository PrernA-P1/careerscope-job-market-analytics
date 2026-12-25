# CareerScope rendering fix

## Cause observed locally

The individual page modules defined `render(df, profile, dark)` without calling it when executed as a Streamlit entrypoint. Running those files directly produced no title or content and no exception. The main app called their renderers correctly. This was a routing/entrypoint issue in the local source.

The shared `workspace.py` now owns the existing sidebar, branding, theme, data loading and route selection. `app.py` launches it. Each actual page can also launch the same workspace with its route selected. The data still loads from CareerScope's `job_records` view.

`pages/common.py` is a helper and remains unchanged. It should not be opened as a page.

The main entrypoint now lists all 15 user-facing pages explicitly in Streamlit
navigation. Built-in navigation is visible and `pages/common.py` is excluded.
The CareerScope workspace sidebar remains visible. Keep
`client.showSidebarNavigation = true` in `.streamlit/config.toml`.
An old `/common` link was verified to return to the dashboard locally.

## Page verification

Every row passed both a direct-entrypoint AppTest and a Chromium navigation check with Dark Workspace enabled.

| File in pages | Expected title | Result |
|---|---|---|
| dashboard.py | Job market dashboard | Pass |
| profile.py | My profile | Pass |
| job_matching.py | Personal job matching | Pass |
| live_jobs.py | Live job search | Pass |
| job_market.py | Job market analysis | Pass |
| skills_analysis.py | Skills demand intelligence | Pass |
| skill_gap.py | Skill gap analyser | Pass |
| location_analysis.py | Location analysis | Pass |
| company_comparison.py | Company comparison | Pass |
| salary_analysis.py | Salary analytics | Pass |
| career_simulator.py | Career what-if simulator | Pass |
| excel_explorer.py | Excel data explorer | Pass |
| sql_analytics.py | SQL analytics | Pass |
| powerbi.py | Power BI integration | Pass |
| reports.py | Reports and downloads | Pass |

The full automated suite passed 24 tests.

## File names

The names advanced_statistics.py, company_analysis.py, salary_comparison.py and salary_simulator.py belong to the separate Salary Intelligence project in this workspace. CareerScope uses salary_analysis.py, company_comparison.py and career_simulator.py for its corresponding analytics and scenario views. Do not copy Salary Intelligence modules into CareerScope.

## Deployment

Use the complete corrected CareerScope ZIP if the repository contains mixed project files. For an otherwise matching CareerScope repository, the patch ZIP contains the changed files with paths relative to the repository root. Commit the changes to the branch configured in Streamlit Cloud. Launch `app.py`.

The local workspace was tested. The deployed repository was not accessed or changed.
