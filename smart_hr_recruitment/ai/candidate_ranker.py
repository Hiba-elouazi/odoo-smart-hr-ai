# ai/candidate_ranker.py
import sys
from pathlib import Path

_ai_dir = Path(__file__).parent
if str(_ai_dir) not in sys.path:
    sys.path.insert(0, str(_ai_dir))

from matcher import compute_match_score, get_priority_level
def rank_candidates_for_job(job_description, job_required_skills, candidates):
    """
    Classe les candidats selon leur adéquation à une offre.
    
    :param job_description: str
    :param job_required_skills: list[str]
    :param candidates: list[dict] avec clés: 'id', 'name', 'extracted_skills' (str ou list)
    :return: list[dict] triée, avec 'matching_score' et 'priority_rank'
    """
    scored_candidates = []
    for cand in candidates:
        # Gérer le cas où extracted_skills est une chaîne ("python, sql") ou une liste
        if isinstance(cand.get('extracted_skills'), str):
            cv_skills = [s.strip() for s in cand['extracted_skills'].split(',') if s.strip()]
        else:
            cv_skills = cand.get('extracted_skills', [])

        score = compute_match_score(
            cv_skills=cv_skills,
            job_desc=job_description or "",
            job_skills=job_required_skills or []
        )
        priority = get_priority_level(score)

        scored_candidates.append({
          'id': cand['id'],
          'name': cand['name'],
          'extracted_skills': cand.get('extracted_skills', ''),
          'matching_score': score,
          'matching_priority': priority   
        })

    return sorted(scored_candidates, key=lambda x: x['matching_score'], reverse=True)