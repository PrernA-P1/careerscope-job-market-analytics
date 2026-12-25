"""Illustrative readiness against the selected sample role."""
from collections import Counter
from analysis.matching_engine import split_skills

def readiness(records, profile):
    if records.empty:
        return None
    counts = Counter(skill for value in records.skills for skill in split_skills(value))
    owned = split_skills(profile.get('skills', []))
    total = sum(counts.values())
    coverage = sum(n for skill, n in counts.items() if skill in owned) / total if total else 0
    required = float(records.experience.median())
    experience = min(1, max(0, float(profile.get('experience', 0))) / required) if required > 0 else 1
    return dict(index=round(70 * coverage + 30 * experience, 1),
                skill_coverage=coverage, experience_coverage=experience,
                median_experience=required, postings=len(records))
