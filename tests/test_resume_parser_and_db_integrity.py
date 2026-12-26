"""Structured resume extraction tests and production job_records integrity verification."""
from io import BytesIO
import hashlib
import json
from pathlib import Path
import sqlite3
from zipfile import ZipFile
from reportlab.pdfgen import canvas
from config import DB, ROOT
from database.migrations import ensure_platform_schema
from utils.resume_parser import parse_resume_bytes, store_resume_file


def test_structured_resume_parsing_all_formats(tmp_path):
    txt = b"""
EDUCATION
MCA in Computer Applications, Pune University (2025)
EXPERIENCE
Data Analyst Intern at Example Corp (2024)
PROJECTS
CareerScope Analytics Dashboard using Python, SQL and Power BI
CERTIFICATIONS
AWS Cloud Practitioner
SKILLS
Python, SQL, Power BI, Excel
"""
    parsed_txt = parse_resume_bytes(txt, 'sample.txt')
    assert 'MCA' in parsed_txt['education']
    assert 'Data Analyst Intern' in parsed_txt['experience']
    assert 'CareerScope' in parsed_txt['projects']
    assert 'AWS Cloud Practitioner' in parsed_txt['certifications']
    assert 'Python' in parsed_txt['skills'] and 'Power BI' in parsed_txt['skills']

    # PDF test
    pdf_buf = BytesIO()
    c = canvas.Canvas(pdf_buf)
    c.drawString(40, 760, 'EDUCATION')
    c.drawString(40, 740, 'BSc Computer Science')
    c.drawString(40, 710, 'SKILLS')
    c.drawString(40, 690, 'Python, SQL, Tableau')
    c.save()
    parsed_pdf = parse_resume_bytes(pdf_buf.getvalue(), 'sample.pdf')
    assert 'BSc Computer Science' in parsed_pdf['education']
    assert 'Tableau' in parsed_pdf['skills']

    # DOCX test
    doc_buf = BytesIO()
    with ZipFile(doc_buf, 'w') as z:
        z.writestr(
            'word/document.xml',
            '<w:document xmlns:w="urn:word"><w:body>'
            '<w:p><w:r><w:t>PROJECTS</w:t></w:r></w:p>'
            '<w:p><w:r><w:t>SQL Dashboard with Power BI</w:t></w:r></w:p>'
            '<w:p><w:r><w:t>CERTIFICATIONS</w:t></w:r></w:p>'
            '<w:p><w:r><w:t>Google Data Analytics</w:t></w:r></w:p>'
            '</w:body></w:document>',
        )
    parsed_docx = parse_resume_bytes(doc_buf.getvalue(), 'sample.docx')
    assert 'SQL Dashboard' in parsed_docx['projects']
    assert 'Google Data Analytics' in parsed_docx['certifications']

    # Safe per-user storage
    stored, ftype = store_resume_file(42, txt, '../../evil.txt', uploads_dir=tmp_path)
    assert ftype == 'txt'
    assert '..' not in stored
    assert (tmp_path / 'user_42' / stored).is_file()


def test_job_records_unchanged_against_backup_baseline():
    ensure_platform_schema(DB)
    backups = sorted((ROOT / 'backups').glob('pre_enhancement_*/baseline_checksums.json'))
    assert backups, 'Expected pre-enhancement backup baseline checksums.'
    baseline = json.loads(backups[-1].read_text(encoding='utf-8'))

    with sqlite3.connect(DB.resolve().as_uri() + '?mode=ro', uri=True) as con:
        rows = con.execute('SELECT * FROM job_records ORDER BY job_id').fetchall()
        cols = [d[0] for d in con.execute('SELECT * FROM job_records LIMIT 1').description]
    digest = hashlib.sha256(json.dumps(rows, default=str).encode('utf-8')).hexdigest()

    assert len(rows) == baseline['job_records_count']
    assert cols == baseline['job_records_columns']
    assert digest == baseline['job_records_content_sha256']
