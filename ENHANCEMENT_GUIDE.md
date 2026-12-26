# CareerScope Enhancement & Super Admin Guide

All original CareerScope files, both navigation areas (`app.py` and `workspace.py`), all 18 workspace sections, and the `job_records` view (6,185 synthetic postings) were preserved intact.

A full pre-enhancement backup and SHA-256 baseline checksums are stored in `backups/pre_enhancement_*/`.

## 1. Initialize the Prerna Super Admin Account

No plain-text password is stored in source code. Set the initial demo credentials using environment variables and run the bootstrap script once:

```powershell
$env:CAREERSCOPE_ADMIN_USERNAME = "prerna"
$env:CAREERSCOPE_ADMIN_TEMP_PASSWORD = "<your-temporary-password>"
.\.venv\Scripts\python.exe -m auth.bootstrap_admin
```

*(For local demo, you can also put these two keys in `.streamlit/secrets.toml`, which is already ignored by `.gitignore`, or run the script interactively for a hidden password prompt.)*

On first login via **Account & Login → Admin Login**, `prerna` is required to change the temporary password before accessing **Prerna Super Admin**.

## 2. Run the Application

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open `http://localhost:8501`.

## 3. New Sections Added

- **Account & Login** (`pages/account_portal.py`): Separate **User Login** (with Create Account) and **Admin Login** tabs, forced first-login password change, password update, and secure logout.
- **My Account Dashboard** (`pages/user_dashboard.py`): Authenticated personal workspace with persistent profile & preferences, resume upload + structured section extraction/editing (PDF/DOCX/TXT), job matches, skill gap analysis, Career Readiness Index, saved jobs, and analysis history.
- **Prerna Super Admin** (`pages/super_admin_dashboard.py`): Server-side RBAC-protected owner dashboard covering:
  1. Overall Platform Statistics & Trends (daily / weekly / monthly)
  2. Job Market Demand Analytics
  3. Location-Wise Job Analytics (city, state, role, company, salary, experience filters)
  4. Company & Hiring Intelligence
  5. Registered User Analytics
  6. User Activity Monitoring (searchable, privacy-safe)
  7. User Interests vs. Actual Job Market Demand
  8. Dataset Management (validation, quality reports, cleaned exports, safe staging table — never overwrites `job_records`)
  9. Job Source & Authenticity Management (`Demo Data`, `External Source – Remotive`, `Unverified`)
  10. Platform Management (activate/deactivate users, audit logs, error monitoring, Excel/PDF exports, platform health)

## 4. Security Notes

- Passwords are hashed using `bcrypt` (cost factor 12).
- Session tokens are generated with `secrets.token_urlsafe(32)` and stored only as SHA-256 hashes in `user_sessions`.
- Normal users cannot pass `require_admin()` and are blocked from `Prerna Super Admin`.
- `SQL Analytics` blocks queries referencing any private platform table (`users`, `user_sessions`, `user_profiles`, `resumes`, `saved_jobs`, `analysis_history`, `user_activity_logs`, `audit_logs`, `app_error_logs`, `dataset_import_history`, `staged_job_imports`).
- No code from the separate Salary Intelligence project was used.

## 5. Run Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```
