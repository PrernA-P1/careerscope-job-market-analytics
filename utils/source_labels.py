"""Display-time job source and authenticity labeling.

Never mutates the existing `job_records` view or underlying `jobs` table.
"""
import pandas as pd

DEMO_DATA = 'Demo Data'
EXTERNAL_REMOTIVE = 'External Source – Remotive'
UNVERIFIED = 'Unverified'

VALID_LABELS = (DEMO_DATA, EXTERNAL_REMOTIVE, UNVERIFIED)


def classify_source(source_value, application_url=None) -> str:
    """Map raw source metadata to a transparent authenticity label."""
    src = '' if source_value is None or (isinstance(source_value, float) and pd.isna(source_value)) else str(source_value).strip()
    url = '' if application_url is None or (isinstance(application_url, float) and pd.isna(application_url)) else str(application_url).strip()
    low = src.casefold()
    url_low = url.casefold()
    if 'remotive' in low or 'remotive.com' in url_low:
        return EXTERNAL_REMOTIVE
    if any(marker in low for marker in ('synthetic', 'demo data', 'sample', 'illustrative', 'demonstration')):
        return DEMO_DATA
    return UNVERIFIED


def attach_source_labels(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy of `df` with a `source_label` authenticity column."""
    if df.empty:
        return df.assign(source_label=pd.Series(dtype=str))
    urls = df['application_url'] if 'application_url' in df.columns else [None] * len(df)
    sources = df['source'] if 'source' in df.columns else [None] * len(df)
    labels = [classify_source(s, u) for s, u in zip(sources, urls)]
    return df.assign(source_label=labels)


def source_description(label: str) -> str:
    if label == DEMO_DATA:
        return 'Synthetic demonstration postings generated for analytics testing. Not real vacancies.'
    if label == EXTERNAL_REMOTIVE:
        return 'Remote listings retrieved from the public Remotive API with original source and application links.'
    return 'Jobs whose provenance could not be verified from available metadata.'
