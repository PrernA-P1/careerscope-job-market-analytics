# CareerScope DAX measures

Create measures on fact_jobs. Import demo_profile_scores for the matching measures. Its scores use the default demonstration profile and do not reflect changes made in Streamlit.

```dax
Total Job Postings = DISTINCTCOUNT(fact_jobs[job_id])
Average Salary = AVERAGEX(fact_jobs, DIVIDE(fact_jobs[min_salary] + fact_jobs[max_salary], 2))
Total Companies = DISTINCTCOUNT(fact_jobs[company_key])
Matching Job Count = CALCULATE(COUNTROWS(demo_profile_scores), demo_profile_scores[match_score] >= 70)
Average Match Score = AVERAGE(demo_profile_scores[match_score])
Remote Job Percentage = DIVIDE(CALCULATE([Total Job Postings], fact_jobs[work_mode] = "Remote"), [Total Job Postings])
Most Demanded Skill =
    CONCATENATEX(TOPN(1, ADDCOLUMNS(VALUES(dim_skill[skill]), "N", CALCULATE(COUNTROWS(bridge_job_skill))), [N], DESC, dim_skill[skill], ASC), dim_skill[skill])
Previous Month Postings =
    CALCULATE([Total Job Postings], DATEADD(Calendar[Date], -1, MONTH))
Monthly Job Growth = DIVIDE([Total Job Postings] - [Previous Month Postings], [Previous Month Postings])
Company Hiring Rank = RANKX(ALL(dim_company[company]), [Total Job Postings], , DESC, DENSE)
```

Format percentages as percentages and salary as INR. For DATEADD, use a contiguous calendar table as described in the model instructions.
