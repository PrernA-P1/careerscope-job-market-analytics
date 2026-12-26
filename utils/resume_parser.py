"""Structured resume parser and safe per-user file storage.

Extracts education, experience, projects, certifications, and skills from
text-based PDF, DOCX, and TXT resumes. Existing `utils/resume_reader.py`
remains untouched for compatibility.
"""
from io import BytesIO
from pathlib import Path
import re
from typing import Any
import uuid
from xml.etree import ElementTree
from zipfile import ZipFile
from config import SKILLS
from database.platform_repo import USER_UPLOADS_DIR

MAX_RESUME_BYTES = 5 * 1024 * 1024
ALLOWED_EXTENSIONS = {'.pdf', '.docx', '.txt'}

SECTION_HEADERS = {
    'education': (
        r'education', r'academic\s+background', r'qualifications', r'academic\s+details',
    ),
    'experience': (
        r'experience', r'work\s+experience', r'employment\s+history',
        r'professional\s+experience', r'internships?',
    ),
    'projects': (
        r'projects?', r'academic\s+projects?', r'personal\s+projects?', r'key\s+projects?',
    ),
    'certifications': (
        r'certifications?', r'certificates?', r'licenses?\s*(?:and|&)\s*certifications?',
        r'courses?\s*(?:and|&)\s*certifications?',
    ),
    'skills': (
        r'skills?', r'technical\s+skills?', r'core\s+competencies', r'technologies', r'tools?',
    ),
    '_other': (
        r'summary', r'objective', r'profile', r'about\s+me', r'achievements?',
        r'awards?', r'publications?', r'languages?', r'interests?', r'hobbies?',
        r'references?', r'declaration', r'contact',
    ),
}


def extract_resume_text(content: bytes, filename: str) -> str:
    if len(content) > MAX_RESUME_BYTES:
        raise ValueError('Resume must be smaller than 5 MB.')
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError('Choose a PDF, DOCX, or TXT file.')
    if ext == '.txt':
        return content.decode('utf-8-sig', errors='replace')
    if ext == '.pdf':
        from pypdf import PdfReader
        reader = PdfReader(BytesIO(content))
        return '\n'.join(page.extract_text() or '' for page in reader.pages)
    with ZipFile(BytesIO(content)) as doc:
        tree = ElementTree.fromstring(doc.read('word/document.xml'))
    paragraphs = []
    for elem in tree.iter():
        if elem.tag.endswith('}p'):
            text = ''.join(node.text or '' for node in elem.iter() if node.tag.endswith('}t')).strip()
            if text:
                paragraphs.append(text)
    if not paragraphs:
        return ' '.join(node.text or '' for node in tree.iter() if node.tag.endswith('}t'))
    return '\n'.join(paragraphs)


def _match_section_header(line: str) -> str | None:
    cleaned = re.sub(r'[:|\-–—*•]+$', '', line.strip()).strip()
    if not cleaned or len(cleaned) > 48:
        return None
    for section, patterns in SECTION_HEADERS.items():
        for pat in patterns:
            if re.fullmatch(pat, cleaned, flags=re.IGNORECASE):
                return section
    return None


def parse_resume_sections(text: str, extra_skills: list[str] | None = None) -> dict[str, Any]:
    """Parse extracted text into structured editable resume sections."""
    buckets = {'education': [], 'experience': [], 'projects': [], 'certifications': [], 'skills': []}
    current = None
    for raw_line in (text or '').splitlines():
        line = raw_line.strip()
        if not line:
            continue
        header = _match_section_header(line)
        if header is not None:
            current = None if header == '_other' else header
            continue
        if current in buckets:
            buckets[current].append(line)

    catalog = sorted(set(SKILLS) | set(extra_skills or []))
    found_skills = [
        skill for skill in catalog
        if re.search(r'(?<![\w])' + re.escape(skill) + r'(?![\w])', text or '', re.IGNORECASE)
    ]

    return {
        'education': '\n'.join(buckets['education']).strip(),
        'experience': '\n'.join(buckets['experience']).strip(),
        'projects': '\n'.join(buckets['projects']).strip(),
        'certifications': '\n'.join(buckets['certifications']).strip(),
        'skills': found_skills,
        'text_length': len((text or '').strip()),
        'warning': (
            'Very little text was detected. Scanned image PDFs require manual entry.'
            if len((text or '').strip()) < 20 else ''
        ),
    }


def parse_resume_bytes(content: bytes, filename: str, extra_skills: list[str] | None = None) -> dict[str, Any]:
    text = extract_resume_text(content, filename)
    return parse_resume_sections(text, extra_skills=extra_skills)


def store_resume_file(user_id: int, content: bytes, original_filename: str,
                      uploads_dir: Path = USER_UPLOADS_DIR) -> tuple[str, str]:
    """Store uploaded resume safely under user-isolated folder with UUID filename."""
    ext = Path(original_filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError('Unsupported file type.')
    if len(content) > MAX_RESUME_BYTES:
        raise ValueError('Resume must be smaller than 5 MB.')
    user_dir = (uploads_dir / f'user_{int(user_id)}').resolve()
    base_dir = uploads_dir.resolve()
    if not str(user_dir).startswith(str(base_dir)):
        raise ValueError('Invalid storage path.')
    user_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f'{uuid.uuid4().hex}{ext}'
    target = (user_dir / stored_name).resolve()
    if not str(target).startswith(str(user_dir)):
        raise ValueError('Invalid target file path.')
    target.write_bytes(content)
    return stored_name, ext.lstrip('.')
