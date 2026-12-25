# Career tools status

This build uses the CareerScope job-market project only. The separate Salary Intelligence project was not used.

## Working

- Both the Streamlit page navigation and the CareerScope Workspace selector remain available. Common has an interactive view of the existing shared components.
- My Profile supports session-local preferences. Optional PDF, DOCX and TXT resumes suggest skills for review. Resume text is processed in memory and is not saved by the application. Scanned PDFs need manual entry.
- Personal Job Matching and Skill Gap Analyser use the saved session profile and sample job records.
- Career Readiness Index combines frequency-weighted skill coverage (70 points) and experience coverage (30 points). It is a descriptive sample comparison, not a hiring prediction. Snapshots last for the current session.
- Admin Analytics displays public sample-market aggregates only. No administrative actions are provided.

## Incomplete

Authentication, persistent user accounts, personal resume storage, account-specific history and Prerna Super Admin access are not implemented. Do not use this build for confidential user records. Session data is not a substitute for an authenticated account.

## Data

The existing SQLite database and its job_records view are unchanged. No new database tables were added.

## Verification

The full pytest suite passed 27 tests. Chromium displayed all 18 workspace sections with Dark Workspace enabled and opened Common directly. Tests cover PDF, DOCX and TXT skill extraction and readiness calculations.
