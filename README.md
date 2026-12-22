# CareerScope

CareerScope is a Streamlit job market and skills analytics workspace. It combines a personal matching engine, interactive market analysis, data preparation, SQL, reports and Power BI exports.

## Data sources

The bundled SQLite database and CSVs contain **6,185 cleaned synthetic postings** generated with a fixed seed. Employers, descriptions, salary ranges and postings are fictional. They are useful for demonstrating analytics and do not represent real vacancies or market estimates. Synthetic records have no application URLs. The raw file includes intentional missing values, duplicates and invalid salaries.

The separate Live Job Search page requests the public [Remotive API](https://github.com/remotive-com/remote-jobs-api). It displays source attribution, original listing links, retrieval time and available salary information. Remotive documents a roughly 24-hour publication delay and recommends at most four requests daily. The app caches successful responses for six hours. Network access is required. Live listings are not mixed into synthetic analytics, reports or Power BI exports.

## Run on Windows

Install Python 3.12 and open this folder in VS Code. In Terminal → New Terminal, run each command in PowerShell.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open http://localhost:8501. If Python 3.12 is unavailable, install it or use `py -m venv .venv` with an installed compatible Python. Stop the app with Ctrl+C. The bundled database is ready to use. To regenerate it, run `.\.venv\Scripts\python.exe -m database.initialize_db`.

## Features

- Executive dashboard and searchable market data with role, location, experience, salary, skills, education, date and work-mode filters.
- Editable profile, session save, reset and JSON download. Profile changes are held in the browser session on the server and are lost when the session ends. No contact information is required.
- Explainable job scoring from skills (40 points), experience (15), education (10), role (15), city (10), work mode (5) and salary (5). Skill overlap and experience use proportional scoring. Unspecified preferences or missing salary receive half credit. A 70-point threshold defines a match in location analysis and the simulator.
- Skill demand, role-based skill gaps, company comparisons, location analysis, salary distributions and an interactive career simulator.
- Excel and CSV preview, quality checks, cleaning, filters, pivot summaries and downloads. Uploads are processed in memory and do not overwrite the database.
- Read-only SQLite queries with a business-question catalog, joins, CTEs and window functions.
- Optional linear trend projection with a chronological holdout error. It uses synthetic counts and has no validated real-world forecasting accuracy.
- Excel, PDF and CSV reports. Reports may contain the optional profile name. Review before sharing.
- Power BI star-schema CSVs, DAX measures, theme and setup instructions. The exported matching scores use the default demonstration profile. No PBIX was created or verified.

## Upload format

Use `data/processed/jobs_clean.csv` as the template. Column names are normalized to lowercase with spaces replaced by underscores. Required columns are listed in `config.py`. Salary values are annual INR in the sample. Salary bounds and application URLs may be blank. Cleaning drops incomplete required rows, invalid numeric ranges and duplicate job IDs.

## Power BI

```powershell
.\.venv\Scripts\python.exe -m powerbi.prepare
```

Follow `powerbi/data_model.md` for relationships and report layout. Measures are in `powerbi/dax_measures.md`.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

See `TESTING.md` for results and `screenshots/` for the running interface.

## Streamlit Community Cloud

Upload the contents of this folder to a GitHub repository, excluding `.venv`, caches and private files. Keep `app.py` and `requirements.txt` at the repository root. Connect GitHub at https://share.streamlit.io, create an app, select the repository and branch, set the entrypoint to `app.py` and deploy. Python 3.12 is a suitable choice. The cloud filesystem can be temporary, so do not rely on it for persistent user data.

## Project layout

`database/` holds the schema and generator. `analysis/` contains matching and analytical functions. `pages/` contains the fifteen workspace views. `integrations/` contains the Remotive client. `utils/` contains cleaning and export helpers. `sql_queries/` and `powerbi/` contain BI assets. `tests/` contains automated checks.
