from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'
DB = DATA / 'careerscope.sqlite3'
RAW = DATA / 'raw'
PROCESSED = DATA / 'processed'
SEED = 73
SKILLS = ['Python', 'SQL', 'Excel', 'Power BI', 'Tableau', 'Java', 'JavaScript', 'AWS',
          'Machine Learning', 'Statistics', 'Data Visualization', 'R', 'Git', 'Spark']
EDUCATION = ['High school', 'Diploma', 'Bachelor', 'Master', 'Doctorate']
MODES = ['Remote', 'Hybrid', 'On-site']
TYPES = ['Full-time', 'Contract', 'Internship', 'Part-time']
COLUMNS = ['job_id','company','job_title','description','industry','location','city','state','country',
        'min_salary','max_salary','currency','experience','education','skills','employment_type',
        'work_mode','posting_date','application_url','source','status']
# Keep the existing name available to cleaning and UI modules.
COLS = COLUMNS
