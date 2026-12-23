"""Remotive public API. Listings remain separate from synthetic analytics."""
import json
from datetime import datetime, timezone
from urllib.request import Request, urlopen

ENDPOINT = 'https://remotive.com/api/remote-jobs'

def fetch_remotive():
    req = Request(ENDPOINT, headers={'User-Agent':'CareerScope-Portfolio/1.0'})
    with urlopen(req, timeout=30) as response:
        data = json.load(response)
    return {'jobs':data.get('jobs',[]), 'fetched_at':datetime.now(timezone.utc).isoformat()}

def search_live(jobs, role='', location=''):
    return [j for j in jobs if role.casefold() in j.get('title','').casefold()
            and location.casefold() in j.get('candidate_required_location','').casefold()]
