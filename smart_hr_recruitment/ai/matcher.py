"""
Module de matching entre CV et offres d'emploi
Fonction commune utilisée par Personne 1 et Personne 2
"""

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np


def compute_match_score(cv_skills, job_desc, job_skills):
    """
    Calcule un score de matching entre un CV et une offre d'emploi
    
    Args:
        cv_skills (list): Liste des compétences extraites du CV
        job_desc (str): Description complète de l'offre d'emploi
        job_skills (list): Liste des compétences requises pour le poste
        
    Returns:
        float: Score de matching normalisé entre 0 et 100
    """
    
    if not cv_skills:
        return 0.0
    
    # Normaliser les compétences (minuscules, sans espaces inutiles)
    cv_skills_clean = [skill.lower().strip() for skill in cv_skills]
    job_skills_clean = [skill.lower().strip() for skill in job_skills] if job_skills else []
    job_desc_clean = job_desc.lower() if job_desc else ""
    
    # 1. Score basé sur les compétences communes (60% du score)
    if job_skills_clean:
        common_skills = set(cv_skills_clean) & set(job_skills_clean)
        skills_score = (len(common_skills) / len(job_skills_clean)) * 60
    else:
        skills_score = 0
    
    # 2. Score basé sur la similarité textuelle avec la description (40% du score)
    if job_desc_clean:
        try:
            # Créer un corpus avec les compétences du CV et la description du job
            cv_text = " ".join(cv_skills_clean)
            corpus = [cv_text, job_desc_clean]
            
            # Calculer la similarité cosinus avec TF-IDF
            vectorizer = TfidfVectorizer()
            tfidf_matrix = vectorizer.fit_transform(corpus)
            similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
            
            text_score = similarity * 40
        except:
            text_score = 0
    else:
        text_score = 0
    
    # Score final (normalisé sur 100)
    final_score = min(skills_score + text_score, 100)
    
    return round(final_score, 2)


def get_priority_level(score):
    """
    Détermine le niveau de priorité basé sur le score
    
    Args:
        score (float): Score de matching (0-100)
        
    Returns:
        str: 'high', 'medium', ou 'low'
    """
    if score >= 70:
        return 'high'
    elif score >= 40:
        return 'medium'
    else:
        return 'low'


def get_missing_skills(cv_skills, job_skills):
    """
    Identifie les compétences manquantes dans le CV
    
    Args:
        cv_skills (list): Compétences du candidat
        job_skills (list): Compétences requises
        
    Returns:
        list: Liste des compétences manquantes
    """
    cv_skills_clean = set([s.lower().strip() for s in cv_skills])
    job_skills_clean = set([s.lower().strip() for s in job_skills]) if job_skills else set()
    
    return list(job_skills_clean - cv_skills_clean)