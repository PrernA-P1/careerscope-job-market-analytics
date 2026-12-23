# Power BI Desktop setup

Run `python -m powerbi.prepare` to regenerate the CSV files in `powerbi/datasets`.

1. Import fact_jobs, dim_company, dim_role, dim_location, dim_date, dim_skill, bridge_job_skill and demo_profile_scores using Get Data > Text/CSV.
2. Create one-to-many single-direction relationships from company, role, location and date keys to matching fact_jobs keys. Relate fact_jobs[job_id] to bridge_job_skill[job_id] and dim_skill[skill_key] to bridge_job_skill[skill_key]. Use the bridge for skill counts.
3. Relate fact_jobs[job_id] to demo_profile_scores[job_id] as a one-to-one relationship. Scores use the default sample profile.
4. Set dim_date[posting_date] to Date. Create a contiguous calendar using `Calendar = CALENDAR(MIN(dim_date[posting_date]), MAX(dim_date[posting_date]))`. Relate Calendar[Date] to dim_date[posting_date], mark Calendar as the date table, and use Calendar[Date] in the DATEADD measure.
5. Import theme.json through View > Themes. Add the measures in dax_measures.md. Create overview cards for postings, companies, average salary and remote share. Add role and city bars, a monthly trend and a skill ranking. Add company, role and location slicers.

All exported data is synthetic. No PBIX has been created or verified in Power BI Desktop.
