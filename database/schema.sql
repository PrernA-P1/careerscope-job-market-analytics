PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS companies (company_id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE);
CREATE TABLE IF NOT EXISTS roles (role_id INTEGER PRIMARY KEY, job_title TEXT NOT NULL, department TEXT NOT NULL, UNIQUE(job_title, department));
CREATE TABLE IF NOT EXISTS locations (location_id INTEGER PRIMARY KEY, country TEXT NOT NULL, city TEXT NOT NULL, UNIQUE(country, city));
CREATE TABLE IF NOT EXISTS employees (
 employee_id TEXT PRIMARY KEY, company_id INTEGER NOT NULL REFERENCES companies,
 role_id INTEGER NOT NULL REFERENCES roles, location_id INTEGER NOT NULL REFERENCES locations,
 industry TEXT NOT NULL, experience_years REAL NOT NULL CHECK(experience_years >= 0),
 education TEXT NOT NULL, employment_type TEXT NOT NULL,
 base_salary REAL NOT NULL CHECK(base_salary > 0), annual_bonus REAL NOT NULL CHECK(annual_bonus >= 0),
 currency TEXT NOT NULL, year INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS skills (skill_id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE);
CREATE TABLE IF NOT EXISTS employee_skills (employee_id TEXT REFERENCES employees, skill_id INTEGER REFERENCES skills, PRIMARY KEY(employee_id, skill_id));
CREATE VIEW IF NOT EXISTS salary_records AS
 SELECT e.employee_id, c.name AS company, r.job_title, r.department, e.industry,
 l.country, l.city, e.experience_years, e.education,
 (SELECT group_concat(s.name, ', ') FROM employee_skills es JOIN skills s USING(skill_id) WHERE es.employee_id=e.employee_id) AS skills,
 e.employment_type, e.base_salary, e.annual_bonus, e.base_salary + e.annual_bonus AS total_compensation, e.currency, e.year
 FROM employees e JOIN companies c USING(company_id) JOIN roles r USING(role_id) JOIN locations l USING(location_id);
