import re

def normalize(text):
    return re.sub(r"[^a-z0-9 ]+", " ", text.lower())

def compute_match_score(cv_skills, job_desc, job_skills):
    """
    Compute match score between CV skills and job offer.
    Outputs a score between 0 and 100.
    """

    if not cv_skills:
        return 0.0

    job_desc_clean = normalize(job_desc)
    job_skills_clean = [normalize(s) for s in job_skills]

    # Score 1: skill overlap
    skills_matched = [s for s in cv_skills if s in job_skills_clean]
    skill_score = (len(skills_matched) / max(1, len(job_skills_clean))) * 70

    # Score 2: mention in job description
    desc_score = 0
    for skill in cv_skills:
        if skill in job_desc_clean:
            desc_score += 3

    desc_score = min(desc_score, 30)

    final_score = skill_score + desc_score
    return round(min(final_score, 100), 2)
