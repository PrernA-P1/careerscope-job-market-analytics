PRAGMA foreign_keys=ON;
CREATE TABLE companies(company_id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE);
CREATE TABLE locations(location_id INTEGER PRIMARY KEY, city TEXT NOT NULL, state TEXT NOT NULL,
 country TEXT NOT NULL, UNIQUE(city,state,country));
CREATE TABLE skills(skill_id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE);
CREATE TABLE jobs(job_id TEXT PRIMARY KEY, company_id INTEGER NOT NULL REFERENCES companies,
 location_id INTEGER NOT NULL REFERENCES locations, job_title TEXT NOT NULL, description TEXT NOT NULL,
 industry TEXT NOT NULL, location TEXT NOT NULL, min_salary REAL, max_salary REAL, currency TEXT NOT NULL,
 experience REAL NOT NULL CHECK(experience>=0), education TEXT NOT NULL, employment_type TEXT NOT NULL,
 work_mode TEXT NOT NULL, posting_date TEXT NOT NULL, application_url TEXT, source TEXT NOT NULL,
 status TEXT NOT NULL, CHECK(min_salary IS NULL OR min_salary>=0),
 CHECK(max_salary IS NULL OR max_salary>=min_salary));
CREATE TABLE job_skills(job_id TEXT REFERENCES jobs, skill_id INTEGER REFERENCES skills, PRIMARY KEY(job_id,skill_id));
CREATE INDEX idx_jobs_date ON jobs(posting_date);
CREATE INDEX idx_jobs_title ON jobs(job_title);
CREATE INDEX idx_jobs_company ON jobs(company_id);
CREATE INDEX idx_jobs_location ON jobs(location_id);
CREATE VIEW job_records AS SELECT j.job_id,c.name AS company,j.job_title,j.description,j.industry,
 j.location,l.city,l.state,l.country,j.min_salary,j.max_salary,j.currency,j.experience,j.education,
 (SELECT group_concat(s.name, ', ') FROM job_skills js JOIN skills s USING(skill_id) WHERE js.job_id=j.job_id) AS skills,
 j.employment_type,j.work_mode,j.posting_date,j.application_url,j.source,j.status
 FROM jobs j JOIN companies c USING(company_id) JOIN locations l USING(location_id);
