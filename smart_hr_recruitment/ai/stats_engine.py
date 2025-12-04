# ai/stats_engine.py

from collections import Counter
import re

def _extract_skills_from_text(text):
    """Helper: extraire une liste de compétences depuis une chaîne (ex: 'python, odoo')"""
    if not text or not isinstance(text, str):
        return []
    # Nettoyer et splitter par virgule
    skills = [s.strip().lower() for s in re.split(r',|;', text) if s.strip()]
    return skills

def get_missing_skills_for_offer(job_id, env):
    """
    Identifie les compétences critiques manquantes pour une offre,
    en se basant sur les candidats de cette offre.
    
    :param job_id: ID de l'offre (hr.job)
    :param env: Environnement Odoo (self.env)
    :return: Liste des compétences manquantes les plus fréquentes
    """
    job = env['hr.job'].browse(job_id)
    if not job:
        return []

    # Récupérer les compétences requises de l'offre
    required_skills = _extract_skills_from_text(job.required_skills)

    # Récupérer TOUS les candidats de cette offre
    applicants = env['hr.applicant'].search([('job_id', '=', job.id)])

    if not applicants:
        return []

    # Calculer les compétences manquantes pour chaque candidat
    all_missing_skills = []
    for app in applicants:
        extracted_skills = _extract_skills_from_text(app.extracted_skills or "")
        # Calculer les compétences requises absentes dans le CV
        missing = set(required_skills) - set(extracted_skills)
        all_missing_skills.extend(list(missing))

    # Compter la fréquence des compétences manquantes
    missing_counter = Counter(all_missing_skills)

    # Trier par fréquence décroissante (les + manquantes en premier)
    # On exclut les compétences vides ou très courtes
    critical_missing = [
        skill for skill, count in missing_counter.most_common()
        if len(skill) > 1
    ]

    # Retourner les 5 compétences les plus manquantes
    return critical_missing[:5]

def compute_diversity_score_for_job(job_id, env):
    """
    Calcule un score de diversité basé sur les candidats de l'offre.
    Plusieurs critères peuvent être pris en compte :
    - Diversité des compétences (variance des compétences)
    - Diversité des scores (écart-type des scores)
    - Pour l'instant, on se base sur la variance des compétences.
    
    :param job_id: ID de l'offre (hr.job)
    :param env: Environnement Odoo (self.env)
    :return: Score de diversité (0-100)
    """
    job = env['hr.job'].browse(job_id)
    if not job:
        return 0.0

    # Récupérer TOUS les candidats de cette offre
    applicants = env['hr.applicant'].search([('job_id', '=', job.id)])

    if not applicants:
        return 0.0

    # Extraire les compétences de chaque candidat
    all_skills_per_candidate = []
    for app in applicants:
        skills = _extract_skills_from_text(app.extracted_skills or "")
        all_skills_per_candidate.append(set(skills))  # Utiliser des sets pour éviter les doublons internes

    if not all_skills_per_candidate:
        return 0.0

    # Calculer la diversité : on mesure la variance des compétences entre candidats
    # On va compter combien de fois chaque compétence apparaît
    all_skills_flat = [skill for skills in all_skills_per_candidate for skill in skills]
    skill_counts = Counter(all_skills_flat)

    # Diversité = nb de compétences uniques / nb total de compétences
    unique_skills = len(skill_counts)
    total_skills = len(all_skills_flat)

    if total_skills == 0:
        return 0.0

    # On normalise sur 100
    diversity_ratio = unique_skills / total_skills
    diversity_score = round(diversity_ratio * 100, 2)

    # On borne le score entre 0 et 100
    return min(100.0, max(0.0, diversity_score))

def compute_diversity_stats(candidates):
    """
    Calcule des indicateurs avancés sur les candidats recommandés :
    - Répartition par priorité
    - Score moyen
    - Compétences les plus rares
    """
    total = len(candidates)
    if total == 0:
        return {
            'total_candidates': 0,
            'high_priority': 0,
            'medium_priority': 0,
            'low_priority': 0,
            'avg_score': 0.0,
            'rare_skills': []
        }

    # 1. Stats de priorité
    high = len([c for c in candidates if c.get('matching_priority') == 'high'])
    medium = len([c for c in candidates if c.get('matching_priority') == 'medium'])
    low = len([c for c in candidates if c.get('matching_priority') == 'low'])
    avg_score = round(sum(c.get('matching_score', 0) for c in candidates) / total, 2)

    # 2. Extraction de TOUTES les compétences
    all_skills = []
    for cand in candidates:
        skills_text = cand.get('extracted_skills', '')
        skills_list = _extract_skills_from_text(skills_text)
        all_skills.extend(skills_list)

    # 3. Compter la fréquence
    skill_freq = Counter(all_skills)

    # 4. Trier par fréquence ASC (les + rares en premier)
    # On exclut les compétences vides ou très courtes
    rare_skills = [
        skill for skill, count in skill_freq.most_common()[:-6:-1]  # les 5 dernières (moins fréquentes)
        if len(skill) > 1
    ]

    # Alternative plus lisible :
    sorted_by_freq = sorted(skill_freq.items(), key=lambda x: x[1])  # ASC
    rare_skills = [skill for skill, count in sorted_by_freq[:5] if count <= max(1, total // 3)]

    return {
        'total_candidates': total,
        'high_priority': high,
        'medium_priority': medium,
        'low_priority': low,
        'avg_score': avg_score,
        'rare_skills': rare_skills
    }