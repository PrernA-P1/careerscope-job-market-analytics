QUERIES={
'Most active companies':"""SELECT c.name, COUNT(*) AS postings FROM jobs j
JOIN companies c USING(company_id) GROUP BY c.name ORDER BY postings DESC""",
'Most demanded skills':"""SELECT s.name, COUNT(*) AS postings FROM job_skills js
JOIN skills s USING(skill_id) GROUP BY s.name ORDER BY postings DESC""",
'Top locations':"""SELECT l.city, COUNT(*) AS postings FROM jobs j
JOIN locations l USING(location_id) GROUP BY l.city ORDER BY postings DESC""",
'Highest salary roles':"""SELECT job_title, AVG((min_salary+max_salary)/2.0) AS mean_midpoint
FROM jobs GROUP BY job_title HAVING COUNT(*)>=10 ORDER BY mean_midpoint DESC""",
'Fresher opportunities':"""SELECT company, COUNT(*) AS postings FROM job_records
WHERE experience=0 GROUP BY company ORDER BY postings DESC""",
'Skill pairs':"""SELECT a.name AS skill_a,b.name AS skill_b,COUNT(*) AS postings
FROM job_skills x JOIN job_skills y ON x.job_id=y.job_id AND x.skill_id<y.skill_id
JOIN skills a ON a.skill_id=x.skill_id JOIN skills b ON b.skill_id=y.skill_id
GROUP BY a.name,b.name ORDER BY postings DESC""",
'Python and SQL by city':"""WITH selected AS (SELECT js.job_id FROM job_skills js
JOIN skills s USING(skill_id) WHERE s.name IN ('Python','SQL')
GROUP BY js.job_id HAVING COUNT(DISTINCT s.name)=2)
SELECT city,COUNT(*) AS postings FROM job_records WHERE job_id IN (SELECT job_id FROM selected)
GROUP BY city ORDER BY postings DESC""",
'Monthly trends':"""SELECT substr(posting_date,1,7) AS month,COUNT(*) AS postings
FROM jobs GROUP BY month ORDER BY month""",
'Company rankings':"""WITH counts AS (SELECT company,COUNT(*) AS n FROM job_records GROUP BY company)
SELECT company,n,RANK() OVER (ORDER BY n DESC) AS rank,
DENSE_RANK() OVER (ORDER BY n DESC) AS dense_rank FROM counts ORDER BY rank""",
'Experience bands':"""SELECT CASE WHEN experience=0 THEN 'Fresher' WHEN experience<4 THEN 'Entry'
ELSE 'Experienced' END AS band,COUNT(*) AS postings,AVG(max_salary) AS max_pay
FROM jobs GROUP BY band"""}
