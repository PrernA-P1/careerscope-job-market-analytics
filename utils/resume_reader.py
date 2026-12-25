"""Extract skill suggestions in memory. No resume or extracted text is saved."""
from io import BytesIO
from pathlib import Path
import re
from xml.etree import ElementTree
from zipfile import ZipFile
from config import SKILLS

def extract_skills(content, filename):
    if len(content) > 5 * 1024 * 1024:
        raise ValueError('Please choose a resume smaller than 5 MB.')
    ext = Path(filename).suffix.lower()
    if ext == '.txt':
        text = content.decode('utf-8-sig', errors='replace')
    elif ext == '.pdf':
        from pypdf import PdfReader
        text = '\n'.join(page.extract_text() or '' for page in PdfReader(BytesIO(content)).pages)
    elif ext == '.docx':
        with ZipFile(BytesIO(content)) as doc:
            tree = ElementTree.fromstring(doc.read('word/document.xml'))
        text = ' '.join(node.text or '' for node in tree.iter() if node.tag.endswith('}t'))
    else:
        raise ValueError('Choose a PDF, DOCX or TXT file.')
    return [skill for skill in SKILLS
            if re.search(r'(?<![\w])' + re.escape(skill) + r'(?![\w])', text, re.IGNORECASE)]
